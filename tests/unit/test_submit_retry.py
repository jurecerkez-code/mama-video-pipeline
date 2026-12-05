"""One gate failure allows one repair, a second failed submit holds the job."""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "server"))
from pipeline import db, gate, stages  # noqa: E402
import mamactl  # noqa: E402


@pytest.fixture
def finished_job(tmp_path, monkeypatch):
    monkeypatch.setenv("DATA_DIR", str(tmp_path))
    monkeypatch.setenv("MAMA_ENV", str(tmp_path / "no.env"))
    pkg = tmp_path / "jobs" / "JOB1" / "package"
    pkg.mkdir(parents=True)
    (pkg / "manifest.json").write_text(json.dumps({"kind": "single", "clips": [], "scripts": []}))
    (pkg.parent / "decision.json").write_text("{}")
    (pkg.parent / "config.json").write_text("{}")
    (pkg.parent / "work").mkdir()
    db.set_state(db.connect(tmp_path), "JOB1", "edited")
    return tmp_path / "jobs" / "JOB1"


def test_second_failed_submit_holds(finished_job, monkeypatch):
    monkeypatch.setattr(gate, "check", lambda *_a, **_kw: ["tekst prelazi preko lica"])
    for _ in range(2):
        with pytest.raises(SystemExit) as err:
            mamactl.main(["submit", "JOB1"])
        assert err.value.code == 1
    row = db.get_job(db.connect(finished_job.parents[1]), "JOB1")
    assert row["state"] == "held" and "lica" in row["hold_reason"]


def test_worker_gives_the_gate_reasons_to_the_repair_session(finished_job, monkeypatch):
    con = db.connect(finished_job.parents[1])
    db.set_state(con, "JOB1", "needs_fix", hold_reason="naslov nije valjan")
    (finished_job / "work" / "gate_reasons.json").write_text(json.dumps(["naslov nije valjan"]))
    called = []
    monkeypatch.setattr(stages, "hermes", lambda job, con: called.append(job))
    stages.advance(finished_job, con)
    assert called == [finished_job]
    assert "naslov nije valjan" in (finished_job / "task.md").read_text()


def test_a_passed_submit_keeps_the_video_as_a_version_before_mailing(finished_job, monkeypatch):
    """Decision D16: the version history is written on every gate pass, even when the mail then fails."""
    from pipeline import versions
    (finished_job / "out.mp4").write_bytes(b"rendered")
    monkeypatch.setattr(gate, "check", lambda *_a, **_kw: [])
    monkeypatch.setattr(gate, "mail", lambda *_a, **_kw: (_ for _ in ()).throw(RuntimeError("SMTP nije podešen")))
    with pytest.raises(SystemExit) as err:
        mamactl.main(["submit", "JOB1"])
    assert err.value.code == 2
    assert versions.numbers(finished_job) == [1]
    assert versions.meta(finished_job, 1)["note"] == "prva montaža"
    assert db.get_job(db.connect(finished_job.parents[1]), "JOB1")["state"] == "checked"


def test_review_link_is_a_one_time_code_for_the_inbox_address(finished_job, monkeypatch, capsys):
    monkeypatch.setenv("REVIEW_BASE_URL", "http://100.1.2.3:8787/")
    mamactl.main(["review-link"])
    out = capsys.readouterr().out
    assert out.startswith("http://100.1.2.3:8787/review/login?code=")
