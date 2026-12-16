"""E21: a mirrored recording is turned back once, and a doubtful one is left alone."""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
for p in ("server", "server/editor"):
    sys.path.insert(0, str(ROOT / p))
import mirror  # noqa: E402
from pipeline import stages  # noqa: E402


@pytest.mark.parametrize("normal, flipped, says", [(0, 55, "mirrored"), (48, 6, "normal"), (0, 0, "unknown"),
                                                   (20, 25, "unknown"), (0, 8, "unknown")])
def test_only_a_clear_reading_decides(normal, flipped, says):
    assert mirror.verdict(normal, flipped) == says


def test_without_the_reader_the_answer_is_unknown(monkeypatch):
    monkeypatch.setitem(sys.modules, "rapidocr_onnxruntime", None)
    assert mirror.check("missing.mp4")["verdict"] == "unknown"


@pytest.fixture
def job(tmp_path):
    j = tmp_path / "JOB"
    (j / "package").mkdir(parents=True)
    (j / "package" / "a.mp4").write_bytes(b"x")
    (j / "package" / "manifest.json").write_text(json.dumps({"clips": [{"name": "a.mp4"}], "scripts": [], "kind": "single"}), encoding="utf-8")
    return j


@pytest.mark.parametrize("verdict, joins, line", [("mirrored", 2, "turned back"), ("normal", 1, "right way round"), ("unknown", 1, "not checked")])
def test_prepare_turns_only_a_mirrored_recording(job, monkeypatch, verdict, joins, line):
    calls = []

    def editor(j, *args, **kw):
        calls.append(args)
        (j / "src.part.mp4").write_bytes(b"v")
        return ""

    def look(j, video):
        (j / "work" / "mirror.json").write_text(json.dumps({"verdict": verdict}), encoding="utf-8")
        return {"verdict": verdict}

    monkeypatch.setattr(stages, "run_editor", editor)
    monkeypatch.setattr(stages, "mirror", look)
    stages.prepare(job)
    assert len(calls) == joins and ("--hflip" in calls[-1]) == (verdict == "mirrored")
    assert (job / "src.mp4").exists() and line in (job / "task.md").read_text(encoding="utf-8")


def test_a_failed_check_never_stops_a_job(job, monkeypatch):
    (job / "work").mkdir()
    monkeypatch.setattr(stages, "editor_python", lambda: "/does/not/exist")
    monkeypatch.setattr(stages.config, "load", lambda: {})
    assert stages.mirror(job, job / "src.mp4")["verdict"] == "unknown"
