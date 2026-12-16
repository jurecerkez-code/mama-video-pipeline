"""Decision D20, Block 3.5: the server cleans and watches itself."""
import datetime as dt
import os
import sys
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "server"))

from pipeline import db, housekeeping  # noqa: E402

LAYERS = ("work/native.mkv", "work/zoomed.mkv", "work/voice.wav", "work/music.wav", "work/p2-0.log", "asm/src.mov")
KEEP = ("out.mp4", "src.mp4", "config.json", "decision.json", "work/tr.json", "work/first_frame.png",
        "versions/v1/out.mp4", "package/manifest.json")


def make_job(data: Path, con, jid: str, state: str, days_ago: float) -> Path:
    job = data / "jobs" / jid
    for rel in LAYERS + KEEP:
        p = job / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(b"x" * 1000)
    db.set_state(con, jid, state)
    when = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=days_ago)).isoformat(timespec="seconds")
    con.execute("UPDATE jobs SET updated_at=? WHERE id=?", (when, jid))
    con.commit()
    return job


@pytest.fixture
def store(tmp_path):
    data = tmp_path / "data"
    return data, db.connect(data)


def test_render_layers_go_after_seven_days_and_the_video_stays(store):
    data, con = store
    old = make_job(data, con, "OLD", "done", 8)
    fresh = make_job(data, con, "FRESH", "done", 2)
    busy = make_job(data, con, "BUSY", "hermes", 30)
    dry = housekeeping.clean_layers(data, con)
    assert [r["job"] for r in dry] == ["OLD"] and (old / "work/zoomed.mkv").exists(), "without apply nothing goes"
    rows = housekeeping.clean_layers(data, con, apply=True)
    assert rows[0]["bytes"] == 6000
    assert not any((old / rel).exists() for rel in LAYERS)
    assert all((old / rel).exists() for rel in KEEP), "finals, versions, source and decisions stay"
    assert (fresh / "work/zoomed.mkv").exists(), "inside the 7 day window for mom's changes"
    assert (busy / "work/zoomed.mkv").exists(), "a job still being worked on is never touched"


@pytest.mark.parametrize("state", ["failed", "held"])
def test_a_job_that_stops_gives_back_its_layers_at_once(store, monkeypatch, state):
    """Jure, 16 Dec: a failed run must not leave gigabytes behind."""
    from pipeline import notify
    monkeypatch.setattr(notify, "job_notice", lambda *a, **k: None)
    data, con = store
    job = make_job(data, con, "J", "render", 0)
    (job / "retry_1").mkdir()
    (job / "retry_1" / "src.mp4").write_bytes(b"x")
    notify.transition(con, "J", state, hold_reason="x")
    assert not any((job / rel).exists() for rel in LAYERS if not rel.startswith("asm/"))
    assert (job / "asm/src.mov").exists() and all((job / rel).exists() for rel in KEEP), "enough stays to go on"
    assert not (job / "retry_1" / "src.mp4").exists()


def test_the_disk_guard_cleans_every_finished_job_at_once(store):
    data, con = store
    job = make_job(data, con, "TODAY", "done", 0)
    g = housekeeping.guard(data, con, {"MAMA_GUARD_PCT": "100"}, apply=True)
    assert g["free_pct"] < 100 and [r["job"] for r in g["cleaned"]] == ["TODAY"]
    assert not (job / "work/zoomed.mkv").exists() and (job / "out.mp4").exists()
    assert housekeeping.guard(data, con, {"MAMA_GUARD_PCT": "0"})["cleaned"] == []


def test_old_logs_go(tmp_path):
    logs = tmp_path / "hermes" / "logs"
    logs.mkdir(parents=True)
    old, new = logs / "agent.log.3", logs / "agent.log"
    old.write_text("x"); new.write_text("y")
    t = time.time() - 40 * 86400
    os.utime(old, (t, t))
    assert housekeeping.clean_logs([logs, tmp_path / "missing"], apply=True) == [old]
    assert not old.exists() and new.exists()


def test_archive_only_onto_a_prepared_disk_and_only_what_is_new(store, tmp_path):
    data, con = store
    make_job(data, con, "A", "done", 1)
    disk = tmp_path / "archive"
    disk.mkdir()
    with pytest.raises(FileNotFoundError):
        housekeeping.archive(data, disk, apply=True)   # unplugged or not prepared: never fill the mount point
    (disk / ".mama-archive").touch()
    new = housekeeping.archive(data, disk, apply=True)
    assert sorted(new) == ["videi/A/out.mp4", "videi/A/versions/v1/out.mp4"]
    assert (disk / "videi/A/out.mp4").read_bytes() == b"x" * 1000
    assert housekeeping.archive(data, disk, apply=True) == [], "copies already there are not made again"


def test_the_inbox_refuses_uploads_when_the_disk_is_almost_full(tmp_path, monkeypatch):
    from fastapi.testclient import TestClient
    from inbox.app import create_app
    data = tmp_path / "data"
    token = db.add_device(db.connect(data), "mama-laptop")
    monkeypatch.setenv("MAMA_MIN_FREE_GB", "100000000")
    c = TestClient(create_app(data, "shadow"))
    r = c.post("/v1/packages", json={}, headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 507
    monkeypatch.setenv("MAMA_MIN_FREE_GB", "0")
    c2 = TestClient(create_app(data, "shadow"))
    assert c2.post("/v1/packages", json={}, headers={"Authorization": f"Bearer {token}"}).status_code == 400


def test_health_report_and_maintenance_summary(store, monkeypatch, capsys):
    data, con = store
    make_job(data, con, "OLD", "done", 9)
    text = housekeeping.health_text(data, con, ROOT)
    assert "disk:" in text and "poslovi: done 1" in text
    import mamactl
    monkeypatch.setenv("DATA_DIR", str(data))
    mamactl.main(["maintenance"])
    out = capsys.readouterr().out
    assert "slojevi rendera (1 poslova" in out and "obrisalo bi se" in out and "disk:" in out
    assert (data / "jobs/OLD/work/zoomed.mkv").exists()


def test_healthcheck_only_pings_an_https_url():
    from pipeline.notify import healthcheck
    assert healthcheck({}) is False and healthcheck({"HEALTHCHECK_URL": "http://insecure"}) is False
