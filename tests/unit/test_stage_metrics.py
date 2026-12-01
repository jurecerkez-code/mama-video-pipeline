"""Measuring a stage must work whether it succeeds or not, or every retry hides the slow first attempt."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "server"))
from pipeline import db  # noqa: E402


def test_successful_stage_is_recorded(tmp_path):
    con = db.connect(tmp_path)
    db.time_stage(con, "01JOB", "prepare", lambda job: f"done {job}")
    runs = db.stage_history(con)
    assert len(runs) == 1 and runs[0]["ok"] == 1
    assert runs[0]["stage"] == "prepare"
    assert runs[0]["duration_ms"] >= 0


def test_failure_keeps_its_duration_and_error(tmp_path):
    con = db.connect(tmp_path)
    with pytest.raises(RuntimeError):
        db.time_stage(con, "01JOB", "analyze", lambda job: (_ for _ in ()).throw(RuntimeError("novi model nedostupan")))
    runs = db.stage_history(con)
    assert len(runs) == 1 and runs[0]["ok"] == 0
    assert runs[0]["error"] == "novi model nedostupan"
