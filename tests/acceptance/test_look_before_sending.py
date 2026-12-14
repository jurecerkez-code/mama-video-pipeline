"""Block 2.2 (D21): the gate looks at frames of the finished video, and a refusal goes back once with them."""
import json
import os
import sys
from pathlib import Path

import pytest
from pytest_bdd import given, parsers, scenario, then, when

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "server"))
from pipeline import db, gate, stages, vision  # noqa: E402
import mamactl  # noqa: E402

FEATURE = "../../features/10_quality.feature"


@scenario(FEATURE, "The finished video is judged on its own frames")
def test_judged_on_its_own_frames():
    pass


@scenario(FEATURE, "A failed look goes back once with the frames, then the job is held")
def test_failed_look_goes_back_once():
    pass


@pytest.fixture
def context():
    return {}


def _job(tmp_path, monkeypatch):
    from PIL import Image
    monkeypatch.setenv("DATA_DIR", str(tmp_path))
    monkeypatch.setenv("MAMA_ENV", str(tmp_path / "no.env"))
    job = tmp_path / "jobs" / "JOB1"
    (job / "package").mkdir(parents=True)
    (job / "package" / "manifest.json").write_text(json.dumps({"kind": "single", "clips": [], "scripts": []}))
    (job / "decision.json").write_text("{}")
    (job / "config.json").write_text("{}")
    (job / "out.mp4").write_bytes(b"video")
    (job / "work").mkdir()
    for name in ("first_frame.png", "preview.png", "sheet_start.png", "sheet_end.png"):
        Image.new("RGB", (60, 100), "blue").save(job / "work" / name)
    return job


@given(parsers.parse("a rendered video whose booking card starts at {start:f} s"))
def rendered_video(context, tmp_path, monkeypatch, start):
    job = _job(tmp_path, monkeypatch)
    (job / "work" / "plan.json").write_text(json.dumps({"card": start, "duration": 103.5}))
    cuts = []

    def fake_run(cmd, **_kw):
        cuts.append(cmd)
        target = Path(cmd[-1])
        if target.suffix == ".png":
            from PIL import Image
            Image.new("RGB", (60, 100), "green").save(target)
        return None

    monkeypatch.setattr(gate.subprocess, "run", fake_run)
    context.update(job=job, cuts=cuts, start=start)


@when("the gate looks at it")
def gate_looks(context, monkeypatch):
    seen = []

    def answer(path, question, _env):
        seen.append(Path(path).name)
        return {"answer": "yes" if "pleasant" in question else "no", "why": "ok"}

    monkeypatch.setattr(vision, "answer", answer)
    context["reasons"] = gate.visual_reasons(context["job"], {"NEBIUS_API_KEY": "test"})
    context["seen"] = seen


@then("the cover and the card are cut from out.mp4")
def cut_from_video(context):
    from_video = [c for c in context["cuts"] if str(context["job"] / "out.mp4") in c]
    targets = {Path(c[-1]).name for c in from_video}
    assert {"cover.png", "card.png"} <= targets
    card_cmd = next(c for c in from_video if c[-1].endswith("card.png"))
    assert float(card_cmd[card_cmd.index("-ss") + 1]) == pytest.approx(context["start"] + gate.CARD_AFTER_S)
    assert "card.png" in context["seen"] and "preview.png" not in context["seen"]
    assert context["reasons"] == []


@then("the questions go to the editing model, at most 6 images")
def at_most_six(context):
    assert len(set(context["seen"])) <= 6
    assert vision.MODEL == "deepseek-ai/DeepSeek-V4.1-Flash-1017"


@given("a finished video whose last seconds show her walking out of the frame")
def walking_out(context, tmp_path, monkeypatch):
    job = _job(tmp_path, monkeypatch)
    db.set_state(db.connect(tmp_path), "JOB1", "edited")
    monkeypatch.setattr(gate.subprocess, "run", lambda *_a, **_kw: None)
    os.utime(job / "out.mp4", (1, 1))  # sheets were made after the video

    def answer(_path, question, _env):
        if "walk" in question:
            return {"answer": "yes", "why": "she turns away and leaves the frame"}
        return {"answer": "yes" if "pleasant" in question else "no", "why": "ok"}

    monkeypatch.setattr(vision, "answer", answer)
    monkeypatch.setattr(gate, "check", lambda job, *_a, **_kw: gate.visual_reasons(job, {"NEBIUS_API_KEY": "t"}))
    context.update(job=job, data=tmp_path)


@when("the gate refuses it")
def gate_refuses(context, monkeypatch):
    with pytest.raises(SystemExit):
        mamactl.main(["submit", "JOB1"])
    con = db.connect(context["data"])
    assert db.get_job(con, "JOB1")["state"] == "needs_fix"
    monkeypatch.setattr(stages, "hermes", lambda job, con: None)  # the repair session changes nothing here
    stages.advance(context["job"], con)
    context["task"] = (context["job"] / "task.md").read_text(encoding="utf-8")


@then("the repair session's task names the reason and the frames it was judged on")
def task_has_frames(context):
    assert "odlazi iz kadra" in context["task"]
    assert "work/sheet_end.png" in context["task"] and "work/cover.png" in context["task"]


@then("when the second video fails too, the job is held with a Croatian reason")
def held_second_time(context):
    con = db.connect(context["data"])
    db.set_state(con, "JOB1", "needs_fix")
    with pytest.raises(SystemExit):
        mamactl.main(["submit", "JOB1"])
    row = db.get_job(con, "JOB1")
    assert row["state"] == "held" and "odlazi iz kadra" in row["hold_reason"]
