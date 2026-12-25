"""What goes and when (server/pipeline/retention.py, the table at its top): her clips and the layers after 7 days or the night after she
took the video, the source and the rest of the work after 30, a stopped video as a whole after a warning, and the finished one stays."""
import datetime as dt
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "server"))
from pipeline import db, retention, versions  # noqa: E402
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
    for keep in ("src.mp4", "asm/src.mov", "out.mp4", "versions/v1/out.mp4", "versions/v1/out_hd.mp4", "versions/v1/config.json", "decision.json",
                 "work/tr.json", "work/zoomed.mkv", "work/first_frame.png", "retry_20261201/out.mp4", "frames_hermes_saved/a.png"):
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


def left(job: Path) -> set[str]:
    return {p.relative_to(job).as_posix() for p in job.rglob("*") if p.is_file() and p.name != "RETENTION.json"}


WORK = {"src.mp4", "asm/src.mov"}
REST = {"out.mp4", "work/first_frame.png", "retry_20261201/out.mp4", "frames_hermes_saved/a.png"}
CLIPS = {"package/DJI_0001.MP4", "package/DJI_0002.MP4"}
GOOD = {"versions/v1/out.mp4", "versions/v1/config.json", "decision.json", "work/tr.json", "package/manifest.json", "package/skripta.txt",
        "package/prilozi/recept.docx"}


def test_only_jobs_done_for_more_than_7_days_are_due(data):
    con = db.connect(data)
    make_job(data, con, "OLD_DONE", "done", 8)
    make_job(data, con, "OLD_CHECKED", "checked", 7.5)
    make_job(data, con, "NEW_DONE", "done", 6)
    make_job(data, con, "OLD_HELD", "held", 90)
    make_job(data, con, "OLD_FAILED", "failed", 90)
    assert retention.due(con, now=NOW) == ["OLD_DONE", "OLD_CHECKED"]


def test_a_dry_run_deletes_nothing(data):
    con = db.connect(data)
    job = make_job(data, con, "OLD_DONE", "done", 20)
    before = left(job)
    report = retention.run(data, con, now=NOW)
    assert len(report) == 1 and report[0]["what"] == ["snimke", "slojevi"] and report[0]["bytes"] == 4001
    assert left(job) == before and (data / "inbox" / "OLD_DONE" / "DJI_0002.MP4").exists()
    assert not (job / "package" / "RETENTION.json").exists()


def test_after_a_week_her_clips_and_the_layers_go(data):
    con = db.connect(data)
    job, young = make_job(data, con, "OLD_DONE", "done", 20), make_job(data, con, "NEW_DONE", "done", 3)
    retention.run(data, con, apply=True, now=NOW)
    assert left(job) == GOOD | WORK | REST | {"versions/v1/out_hd.mp4"}
    assert not list((data / "inbox" / "OLD_DONE").glob("*.MP4"))
    assert CLIPS <= left(young), "a young job keeps its clips"
    note = json.loads((job / "package" / "RETENTION.json").read_text(encoding="utf-8"))
    assert note[0]["bytes"] == 4001 and note[0]["files"] == 5
    assert retention.run(data, con, apply=True, now=NOW) == [], "a second run finds nothing left"


def test_after_a_month_only_what_moji_videi_needs_stays(data):
    from pipeline import review
    assert retention.SRC_DAYS == review.MAIL_LINK_DAYS, "a link that lives longer than the source promises too much"
    con = db.connect(data)
    job = make_job(data, con, "MONTH", "done", 31)
    retention.run(data, con, apply=True, now=NOW)
    assert left(job) == GOOD | {"versions/v1/out_hd.mp4"}, "also a folder nobody thought of is gone"
    assert sorted(p.name for p in job.iterdir() if p.is_dir()) == ["package", "versions", "work"]
    retention.run(data, con, apply=True, now=NOW + dt.timedelta(days=60))
    assert left(job) == GOOD


def test_the_night_after_she_took_it_the_server_needs_much_less(data):
    con = db.connect(data)
    job, other = make_job(data, con, "TAKEN", "done", 0), make_job(data, con, "NOT_YET", "done", 0)
    versions.take(job, 1)
    (job / "versions" / "taken.json").write_text(json.dumps({"n": 1, "at": NOW.isoformat()}), encoding="utf-8")
    retention.run(data, con, apply=True, now=NOW + dt.timedelta(hours=8))
    assert not CLIPS & left(job) and "work/zoomed.mkv" not in left(job) and WORK <= left(job), "she can still ask for a change"
    assert CLIPS <= left(other)
    retention.run(data, con, apply=True, now=NOW + dt.timedelta(days=31))
    assert left(job) == GOOD | {"versions/taken.json"}, "and a month later the big file is only on her laptop"
    (job / "versions" / "v2").mkdir()
    assert versions.taken_at(job) is None, "a newer version she has not taken starts all over"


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
    con = db.connect(data)
    job = make_job(data, con, "OLD_DONE", "done", 400)
    mamactl.main(["maintenance"])
    assert "ništa nije obrisano" in capsys.readouterr().out
    assert (job / "package" / "DJI_0001.MP4").exists()
    mamactl.main(["maintenance", "--apply"])
    assert "obrisano" in capsys.readouterr().out
    assert left(job) == GOOD


def test_mamactl_maintenance_takes_the_days_from_the_env_and_can_look_ahead(data, monkeypatch, capsys):
    monkeypatch.setenv("DATA_DIR", str(data))
    monkeypatch.setenv("RAW_RETENTION_DAYS", "10")
    con = db.connect(data)
    job = make_job(data, con, "NOW", "done", 0)
    db.set_state(con, "NOW", "done")
    mamactl.main(["maintenance"])
    assert "NOW" not in capsys.readouterr().out
    mamactl.main(["maintenance", "--on", (dt.date.today() + dt.timedelta(days=9)).isoformat()])
    assert "NOW" not in capsys.readouterr().out
    mamactl.main(["maintenance", "--on", (dt.date.today() + dt.timedelta(days=12)).isoformat()])
    assert "NOW" in capsys.readouterr().out and CLIPS <= left(job)
    with pytest.raises(SystemExit):
        mamactl.main(["maintenance", "--on", "2099-01-01", "--apply"])


def test_a_done_job_without_its_video_keeps_everything(data):
    con = db.connect(data)
    job = make_job(data, con, "NO_VIDEO", "done", 60)
    (job / "versions" / "v1" / "out.mp4").unlink()
    before = left(job)
    report = retention.run(data, con, apply=True, now=NOW)
    assert report[0]["problems"] == ["nema gotovog videa"] and left(job) == before


def test_with_an_archive_disk_the_clips_wait_for_the_copy(data):
    con = db.connect(data)
    job, disk = make_job(data, con, "J", "done", 10), data / "disk"
    assert "arhivskom" in retention.run(data, con, apply=True, now=NOW, archive=disk)[0]["problems"][0]
    assert CLIPS <= left(job)
    (disk / "videi" / "J" / "versions" / "v1").mkdir(parents=True)
    (disk / "videi" / "J" / "versions" / "v1" / "out.mp4").write_bytes((job / "versions" / "v1" / "out.mp4").read_bytes())
    retention.run(data, con, apply=True, now=NOW, archive=disk)
    assert not CLIPS & left(job)


@pytest.mark.parametrize("state", ["held", "failed"])
def test_a_stopped_video_goes_as_a_whole_a_week_after_jure_was_told(data, state):
    con = db.connect(data)
    job = make_job(data, con, "STOPPED", state, 40)
    import shutil
    shutil.rmtree(job / "versions")
    assert retention.stuck_to_warn(data, con, NOW) == ["STOPPED"]
    assert retention.run(data, con, apply=True, now=NOW) == [], "nobody was told, so nothing goes"
    retention.mark_warned(data, ["STOPPED"], NOW)
    assert retention.stuck_to_warn(data, con, NOW) == [] and retention.run(data, con, apply=True, now=NOW) == []
    retention.run(data, con, apply=True, now=NOW + dt.timedelta(days=8))
    assert not job.exists() and not (data / "inbox" / "STOPPED").exists() and db.get_job(con, "STOPPED") is None
    assert retention.warnings(data) == {}


def test_a_change_that_failed_never_costs_her_the_version_she_has(data):
    con = db.connect(data)
    job = make_job(data, con, "HAS_V1", "failed", 200)
    assert retention.stuck_to_warn(data, con, NOW) == []
    retention.run(data, con, apply=True, now=NOW)
    assert left(job) == GOOD


def test_an_upload_that_never_ended_goes_after_two_weeks(data):
    import os
    con = db.connect(data)
    for pid, days in (("QUIET", 15), ("ALIVE", 2)):
        (data / "inbox" / pid).mkdir(parents=True)
        f = data / "inbox" / pid / "DJI_0001.MP4"
        f.write_bytes(b"half")
        when = NOW.timestamp() - days * 86400
        os.utime(f, (when, when)), os.utime(f.parent, (when, when))
        con.execute("INSERT INTO packages(id, device) VALUES(?, 'mama-laptop')", (pid,))
    con.commit()
    assert retention.clean_uploads(data, con, now=NOW) == ["QUIET"] and (data / "inbox" / "QUIET").exists()
    retention.clean_uploads(data, con, apply=True, now=NOW)
    assert not (data / "inbox" / "QUIET").exists() and (data / "inbox" / "ALIVE").exists()
    assert [r["id"] for r in con.execute("SELECT id FROM packages")] == ["ALIVE"], "her laptop starts it again from the first byte"


def test_the_first_good_video_leaves_a_sample_for_the_self_test(data):
    con = db.connect(data)
    for jid in ("FIRST", "SECOND"):
        job = make_job(data, con, jid, "done", 10)
        m = json.loads((job / "package" / "manifest.json").read_text())
        (job / "package" / "manifest.json").write_text(json.dumps({**m, "kind": "single", "device": "mama-laptop"}))
    retention.run(data, con, apply=True, now=NOW)
    assert sorted(p.name for p in (data / "selftest").iterdir()) == ["DJI_0001.MP4", "DJI_0002.MP4"]
    assert not list(data.glob("jobs/*/package/*.MP4"))


def test_mamactl_delete_asks_first_and_takes_the_parts_along(data, monkeypatch, capsys):
    monkeypatch.setenv("DATA_DIR", str(data))
    con = db.connect(data)
    job, part = make_job(data, con, "PKG", "parts", 1), make_job(data, con, "PKG-1", "done", 1)
    con.execute("INSERT INTO packages(id, device) VALUES('PKG', 'mama-laptop')")
    con.execute("UPDATE jobs SET package_id='PKG', video_index=1 WHERE id='PKG-1'")
    con.commit()
    with pytest.raises(SystemExit):
        mamactl.main(["delete", "PKG"])
    assert job.exists() and "--da" in capsys.readouterr().out
    mamactl.main(["delete", "PKG", "--da"])
    assert not job.exists() and not part.exists()
    assert not con.execute("SELECT * FROM jobs").fetchall() and not con.execute("SELECT * FROM packages").fetchall()


def test_mamactl_delete_leaves_a_video_alone_while_the_worker_makes_it(data, monkeypatch, capsys):
    """25 Dec 2026, on the virtual server: it was deleted in the middle of its render, and the worker went on for minutes into nothing."""
    from pipeline.lock import WorkerLock
    monkeypatch.setenv("DATA_DIR", str(data))
    con = db.connect(data)
    pkg, part = make_job(data, con, "PKG", "parts", 1), make_job(data, con, "PKG-1", "render", 1)
    con.execute("UPDATE jobs SET package_id='PKG', video_index=1 WHERE id='PKG-1'")
    con.commit()
    worker = WorkerLock(data)
    assert worker.take()
    for name in ("PKG-1", "PKG"):
        with pytest.raises(SystemExit) as e:
            mamactl.main(["delete", name, "--da"])
        assert e.value.code == 4 and "systemctl stop mama-worker" in capsys.readouterr().out
    assert pkg.exists() and part.exists()
    worker.release()
    mamactl.main(["delete", "PKG", "--da"])
    assert not pkg.exists() and not part.exists()
