"""Executable checks for the decisions the pipeline makes between providers."""
import json
import sys
from pathlib import Path

import pytest
from pytest_bdd import given, parsers, scenarios, then, when

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "server"))
from inbox.app import signature_of  # noqa:E402
from pipeline import db, gate  # noqa: E402

scenarios("../../features/08_self_check.feature")


@pytest.fixture
def context():
    return {}


@given("an empty stage history")
def empty_history(context, tmp_path):
    context["db"] = db.connect(tmp_path)


@when(parsers.parse("the analyze stage throws \"{error}\""))
def stage_fails(context, error):
    with pytest.raises(RuntimeError):
        db.time_stage(context["db"], "JOB1", "analyze", lambda job: (_ for _ in ()).throw(RuntimeError(error)))


@then(parsers.parse("the stage history records a failure named \"{error}\""))
def history_records(context, error):
    rows = db.stage_history(context["db"])
    assert len(rows) == 1 and rows[0]["ok"] == 0 and rows[0]["error"] == error


@given("one uploaded package")
def one_package(context):
    context["manifest"] = {"kind": "single", "scripts": ["Kokosovo ulje."],
                           "clips": [{"name": "A.MP4", "sha256": "abc", "size": 20}]}


@when("the same content arrives under another package id")
def same_content(context):
    dup = dict(context["manifest"], package_id="NEW_ID")
    context["duplicate"] = signature_of(context["manifest"]) == signature_of(dup)


@then("it is marked as a duplicate of the first package")
def duplicate_is_recorded(context):
    assert context["duplicate"] is True


@given("a video transcript with an invented closing thank you")
def transcript(context, tmp_path):
    work = tmp_path / "work"
    work.mkdir()
    words = [{"w": "Kokosovo", "s": 1.0, "e": 1.4, "p": 0.99},
             {"w": "ulje.", "s": 1.4, "e": 1.7, "p": 0.99},
             {"w": "Hvala", "s": 5.3, "e": 5.4, "p": 0.9},
             {"w": "što", "s": 5.4, "e": 5.5, "p": 0.9},
             {"w": "pratite", "s": 5.5, "e": 5.6, "p": 0.9},
             {"w": "kanal.", "s": 5.6, "e": 5.7, "p": 0.9}]
    (work / "tr.json").write_text(json.dumps([{"text": "", "words": words}], ensure_ascii=False))
    (work / "regions.json").write_text(json.dumps({"duration": 5.7, "regions": [[0.5, 5.0]]}))
    context["job"] = tmp_path
    context["fix"] = [{"from": ["Hvala", "što", "pratite", "kanal."], "to": []}]


@given("a fix that deletes that closing thank you")
def no_other_action(context):
    return True


@when("the gate reads the captions")
def read_captions(context):
    cfg = {"start": 0.2, "end": 5.8, "title": "Kokosovo", "subtitle": "ulje", "fixes": context["fix"]}
    reasons = gate.check(context["job"], cfg, {"hold": False, "title": "Kokosovo", "subtitle": "ulje"}, {"scripts": []})
    context["reasons"] = reasons


@then("it does not call the invented sentence a reason to hold")
def no_invented_reason(context):
    assert not any("poslije zadnjeg govora" in r for r in context["reasons"])
