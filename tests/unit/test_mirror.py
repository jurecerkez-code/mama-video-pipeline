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


def prepare_with(job, monkeypatch, verdicts, cams=None):
    """Run prepare with a stand in editor; verdicts and cameras by clip name. Returns the one join call."""
    (job / "package" / "manifest.json").write_text(json.dumps({"clips": [{"name": n} for n in verdicts], "scripts": [], "kind": "single"}), encoding="utf-8")
    calls = []

    def editor(j, *args, **kw):
        calls.append(args)
        (j / "src.part.mp4").write_bytes(b"v")
        return ""

    for n in verdicts:
        (job / "package" / n).write_bytes(b"x")
    monkeypatch.setattr(stages, "run_editor", editor)
    monkeypatch.setattr(stages, "mirror", lambda j, clip: {"verdict": verdicts[clip.name]})
    monkeypatch.setattr(stages, "clip_seconds", lambda clip: 10.0)
    monkeypatch.setattr(stages, "camera", lambda clip: (cams or {}).get(clip.name, ""))
    stages.prepare(job)
    assert len(calls) == 1 and (job / "src.mp4").exists()
    return calls[0]


@pytest.mark.parametrize("verdict, line", [("mirrored", "turned back"), ("normal", "right way round"), ("unknown", "not checked")])
def test_prepare_turns_only_a_mirrored_recording(job, monkeypatch, verdict, line):
    call = prepare_with(job, monkeypatch, {"a.mp4": verdict})
    assert ("--hflip=1" in call) == (verdict == "mirrored")
    assert line in (job / "task.md").read_text(encoding="utf-8")


def test_each_clip_is_judged_by_its_own_camera(job, monkeypatch):
    """The fruit cake of 22 Dec 2026: she films herself with the front camera and the food with the back one (E32)."""
    front, back = "1920,1080 90", "1920,1080 -90"
    call = prepare_with(job, monkeypatch, {"a.mp4": "mirrored", "b.mp4": "unknown", "c.mp4": "unknown", "d.mp4": "unknown"},
                        {"a.mp4": front, "b.mp4": back, "c.mp4": front, "d.mp4": ""})
    assert "--hflip=1,3" in call, "c has no readable text but comes from the camera that mirrors; b and d stay"
    assert "only the clips her front camera" in (job / "task.md").read_text(encoding="utf-8")
    assert json.loads((job / "work" / "mirror.json").read_text(encoding="utf-8"))["verdict"] == "mixed"


def test_a_failed_check_never_stops_a_job(job, monkeypatch):
    (job / "work").mkdir()
    monkeypatch.setattr(stages, "editor_python", lambda: "/does/not/exist")
    monkeypatch.setattr(stages.config, "load", lambda: {})
    assert stages.mirror(job, job / "src.mp4")["verdict"] == "unknown"
