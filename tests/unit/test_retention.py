"""Retention (ARCHITECTURE section 10, D21, D22): raw clips go 7 days after done, the joined source after 30,
clips of stopped jobs only after a warning, and the finished video stays."""
import datetime as dt
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "server"))
from pipeline import db, retention  # noqa: E402
import mamactl  # noqa: E402

NOW = dt.datetime(2026, 12, 7, 12, 0, tzinfo=dt.timezone.utc)


def make_job(data: Path, con, job_id: str, state: str, days_ago: float, clips=("DJI_0001.MP4", "DJI_0002.MP4")) -> Path:
    job = data / "jobs" / job_id
    pkg = job / "package"
    (pkg / "prilozi").mkdir(parents=True)
    inbox = data / "inbox" / job_id
    inbox.mkdir(parents=True)
    for name in clips:
        (pkg / name).write_bytes(b"v" * 1000)
        (inbox / name).write_bytes(b"v" * 1000)
    (pkg / "prilozi" / "recept.docx").write_bytes(b"PK")
    (inbox / "recept.docx").write_bytes(b"PK")
    (inbox / "receipt.json").write_text("{}")
    (pkg / "manifest.json").write_text(json.dumps({"clips": [{"name": n} for n in clips],
                                                   "attachments": [{"name": "recept.docx"}]}))
    (pkg / "skripta.txt").write_text("Kokosovo ulje.", encoding="utf-8")
    for keep in ("src.mp4", "out.mp4", "versions/v1/out.mp4", "work/tr.json"):
        (job / keep).parent.mkdir(parents=True, exist_ok=True)
        (job / keep).write_bytes(b"k")
    db.set_state(con, job_id, state)
    when = (NOW - dt.timedelta(days=days_ago)).isoformat(timespec="seconds")
    con.execute("UPDATE jobs SET updated_at=? WHERE id=?", (when, job_id))
    con.commit()
    return job


@pytest.fixture
def data(tmp_path):
    return tmp_path


def test_only_jobs_done_for_more_than_7_days_are_due(data):
    con = db.connect(data)
    make_job(data, con, "OLD_DONE", "done", 8)
    make_job(data, con, "NEW_DONE", "done", 6)
    make_job(data, con, "OLD_HELD", "held", 90)
    make_job(data, con, "OLD_FAILED", "failed", 90)
    assert retention.due(con, now=NOW) == ["OLD_DONE"]


def test_a_dry_run_deletes_nothing(data):
    con = db.connect(data)
    job = make_job(data, con, "OLD_DONE", "done", 20)
    report = retention.run(data, con, now=NOW)
    assert len(report) == 1 and len(report[0]["files"]) == 4 and report[0]["bytes"] == 4000
    assert (job / "package" / "DJI_0001.MP4").exists() and (data / "inbox" / "OLD_DONE" / "DJI_0002.MP4").exists()
    assert not (job / "package" / "RETENTION.json").exists()


def test_apply_deletes_only_the_raw_clips_and_keeps_everything_else(data):
    con = db.connect(data)
    job = make_job(data, con, "OLD_DONE", "done", 20)
    young = make_job(data, con, "NEW_DONE", "done", 3)
    retention.run(data, con, apply=True, now=NOW)
    for name in ("DJI_0001.MP4", "DJI_0002.MP4"):
        assert not (job / "package" / name).exists() and not (data / "inbox" / "OLD_DONE" / name).exists()
    for keep in ("out.mp4", "versions/v1/out.mp4", "src.mp4", "work/tr.json", "package/manifest.json",
                 "package/skripta.txt", "package/prilozi/recept.docx"):
        assert (job / keep).exists(), keep
    assert (data / "inbox" / "OLD_DONE" / "recept.docx").exists() and (data / "inbox" / "OLD_DONE" / "receipt.json").exists()
    assert (young / "package" / "DJI_0001.MP4").exists(), "a young job keeps its clips"
    note = json.loads((job / "package" / "RETENTION.json").read_text(encoding="utf-8"))
    assert note[0]["bytes"] == 4000 and len(note[0]["files"]) == 4
    assert retention.run(data, con, apply=True, now=NOW) == [], "a second run finds nothing left"


def test_a_manifest_name_never_reaches_outside_its_folder(data):
    con = db.connect(data)
    outside = data / "precious.MP4"
    outside.write_bytes(b"x")
    job = make_job(data, con, "OLD_DONE", "done", 40, clips=("DJI_0001.MP4",))
    m = json.loads((job / "package" / "manifest.json").read_text())
    m["clips"].append({"name": "../../precious.MP4"})
    (job / "package" / "manifest.json").write_text(json.dumps(m))
    retention.run(data, con, apply=True, now=NOW)
    assert outside.exists()


def test_a_job_without_manifest_is_left_alone(data):
    con = db.connect(data)
    job = make_job(data, con, "OLD_DONE", "done", 40)
    (job / "package" / "manifest.json").unlink()
    assert retention.run(data, con, apply=True, now=NOW) == []
    assert (job / "package" / "DJI_0001.MP4").exists()


def test_mamactl_maintenance_is_a_dry_run_unless_apply(data, monkeypatch, capsys):
    monkeypatch.setenv("DATA_DIR", str(data))
    monkeypatch.setenv("MAMA_ENV", str(data / "none.env"))
    con = db.connect(data)
    job = make_job(data, con, "OLD_DONE", "done", 400)
    mamactl.main(["maintenance"])
    assert "ništa nije obrisano" in capsys.readouterr().out
    assert (job / "package" / "DJI_0001.MP4").exists()
    mamactl.main(["maintenance", "--apply"])
    assert "obrisano" in capsys.readouterr().out
    assert not (job / "package" / "DJI_0001.MP4").exists() and (job / "out.mp4").exists()


def test_mamactl_maintenance_takes_the_days_from_the_env(data, monkeypatch, capsys):
    env = data / "mama.env"
    env.write_text("RAW_RETENTION_DAYS=7\n", encoding="utf-8")
    monkeypatch.setenv("DATA_DIR", str(data))
    monkeypatch.setenv("MAMA_ENV", str(env))
    con = db.connect(data)
    job = make_job(data, con, "WEEK_OLD", "done", 0)
    con.execute("UPDATE jobs SET updated_at=? WHERE id='WEEK_OLD'",
                ((dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=8)).isoformat(timespec="seconds"),))
    con.commit()
    mamactl.main(["maintenance"])
    assert "WEEK_OLD" in capsys.readouterr().out, "8 days is past the 7 days the .env sets"
    assert (job / "package" / "DJI_0001.MP4").exists()


def test_the_joined_source_stays_as_long_as_the_correction_link_in_the_mail(data):
    from pipeline import review
    assert retention.SRC_DAYS == review.MAIL_LINK_DAYS, "a link that lives longer than the source promises too much"
    con = db.connect(data)
    month, week = make_job(data, con, "MONTH", "done", 31), make_job(data, con, "WEEK", "done", 10)
    retention.run(data, con, apply=True, now=NOW)
    assert not (month / "src.mp4").exists() and (month / "out.mp4").exists() and (week / "src.mp4").exists()


def test_a_done_job_without_its_video_keeps_everything(data):
    con = db.connect(data)
    job = make_job(data, con, "NO_VIDEO", "done", 60)
    (job / "out.mp4").unlink()
    report = retention.run(data, con, apply=True, now=NOW)
    assert report[0]["problems"] == ["nema gotovog videa"]
    assert (job / "package" / "DJI_0001.MP4").exists() and (job / "src.mp4").exists()


def test_with_an_archive_disk_the_clips_wait_for_the_copy(data):
    con = db.connect(data)
    job, disk = make_job(data, con, "J", "done", 10), data / "disk"
    assert "arhivskom" in retention.run(data, con, apply=True, now=NOW, archive=disk)[0]["problems"][0]
    assert (job / "package" / "DJI_0001.MP4").exists()
    (disk / "videi" / "J").mkdir(parents=True)
    (disk / "videi" / "J" / "out.mp4").write_bytes((job / "out.mp4").read_bytes())
    retention.run(data, con, apply=True, now=NOW, archive=disk)
    assert not (job / "package" / "DJI_0001.MP4").exists()


def test_a_stopped_job_loses_its_clips_only_a_week_after_jure_was_told(data):
    con = db.connect(data)
    job = make_job(data, con, "HELD", "held", 40)
    assert retention.stuck_to_warn(data, con, NOW) == ["HELD"]
    assert retention.run(data, con, apply=True, now=NOW) == [], "nobody was told, so nothing goes"
    retention.mark_warned(data, ["HELD"], NOW)
    assert retention.stuck_to_warn(data, con, NOW) == [] and retention.run(data, con, apply=True, now=NOW) == []
    later = NOW + dt.timedelta(days=8)
    retention.run(data, con, apply=True, now=later)
    assert not (job / "package" / "DJI_0001.MP4").exists() and not (job / "src.mp4").exists()
