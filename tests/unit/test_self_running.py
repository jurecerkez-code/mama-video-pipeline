"""D22: the self test never reaches mom and never fights the worker, updates load the new code, and
corrections are kept until somebody decides."""
import json
import re
import sys
import threading
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "server"))
from pipeline import corrections, db, gate, housekeeping, review, stages  # noqa: E402
from pipeline.lock import WorkerLock  # noqa: E402
import mamactl  # noqa: E402

AUTO = {"PIPELINE_MODE": "auto", "MAIL_MOM": "mama@example.com", "MAIL_JURE": "jure@example.com"}


@pytest.fixture
def data(tmp_path, monkeypatch):
    monkeypatch.setenv("DATA_DIR", str(tmp_path))
    monkeypatch.setenv("MAMA_ENV", str(tmp_path / "none.env"))
    return tmp_path


@pytest.fixture
def clips(tmp_path):
    folder = tmp_path / "golden"
    folder.mkdir()
    (folder / "a.mp4").write_bytes(b"clip")
    return folder


@pytest.mark.parametrize("mode, to", [("shadow", "jure@example.com"), ("auto", "mama@example.com")])
def test_only_a_job_that_came_in_on_auto_reaches_mom(data, monkeypatch, mode, to):
    con = db.connect(data)
    db.add_job(con, "J", mode)
    monkeypatch.setattr(gate, "send_message", lambda env, subject, body, to, attachment=None: to)
    assert gate.mail(data / "jobs" / "J", {"title": "T"}, AUTO, con) == to


def test_a_self_test_is_a_shadow_job(data, clips):
    con = db.connect(data)
    pid = stages.enqueue(data, con, clips, device=stages.SELFTEST)
    assert db.get_job(con, pid)["mode"] == "shadow" and housekeeping.is_selftest(data / "jobs" / pid)


def test_a_self_test_goes_through_the_repair_like_a_real_job(data, clips, monkeypatch):
    con, steps = db.connect(data), iter(["needs_fix", "done"])
    monkeypatch.setattr(stages, "advance", lambda job, c: db.set_state(c, job.name, next(steps)))
    assert stages.e2e(data, con, clips)["state"] == "done"


def test_with_a_running_worker_the_self_test_only_waits(data, clips, monkeypatch):
    con, other = db.connect(data), WorkerLock(data)
    assert other.take()
    monkeypatch.setattr(stages, "advance", lambda *a: pytest.fail("two processes on one job"))

    def service():
        c = db.connect(data)
        for _ in range(200):
            row = c.execute("SELECT id FROM jobs").fetchone()
            if row:
                return db.set_state(c, row["id"], "done")
            time.sleep(0.02)
    t = threading.Thread(target=service)
    t.start()
    report = stages.e2e(data, con, clips, every=0.05)
    t.join()
    other.release()
    assert report["state"] == "done"


def test_a_second_worker_does_not_start(data, capsys):
    first = WorkerLock(data)
    assert first.take()
    stages.worker(data, db.connect(data), once=True)
    assert "drugi radnik" in capsys.readouterr().out
    first.release()
    assert WorkerLock(data).take()


def test_selftest_without_a_recording_says_so_and_uses_the_one_retention_keeps(data, capsys, monkeypatch):
    monkeypatch.setattr(mamactl, "tell", lambda *a: pytest.fail("a new server has no recording yet: nothing to alarm Jure with"))
    with pytest.raises(SystemExit) as e:
        mamactl.main(["selftest", "--send"])
    assert e.value.code == 3 and "još nema snimke" in capsys.readouterr().out
    (data / "selftest").mkdir(parents=True)
    ran = []
    monkeypatch.setattr(stages, "e2e", lambda d, con, folder: ran.append(folder) or {"state": "done", "seconds": 60, "hold_reason": ""})
    with pytest.raises(SystemExit) as e:
        mamactl.main(["selftest"])
    assert e.value.code == 0 and ran == [data / "selftest"]


def test_the_check_goes_through_every_part_and_one_that_breaks_hides_none(data, capsys, monkeypatch):
    from pipeline import doctor
    monkeypatch.setattr(doctor, "machine", lambda d: (doctor.OK, "Ubuntu"))
    monkeypatch.setattr(doctor, "extras", lambda env: (doctor.OK, "grafike rade"))
    monkeypatch.setattr(doctor, "hearing", lambda env: (doctor.NOTE, "opći model"))
    monkeypatch.setattr(doctor, "hermes", lambda env: 1 / 0)
    with pytest.raises(SystemExit) as e:
        mamactl.main(["check"])
    said = capsys.readouterr().out
    assert e.value.code == 1 and "[!!] Hermes: ZeroDivisionError" in said and "[OK] grafike rade" in said
    assert "[!!] Tailscale nije u postavkama" in said and "MAIL_JURE nije upisan" in said and "Glazbe nema" in said
    assert "mamactl device add mama-laptop" in said, "the next step is on the screen"


def test_old_self_tests_go_and_real_jobs_stay(data, clips):
    con = db.connect(data)
    real = stages.enqueue(data, con, clips)
    for i in range(3):
        pid = f"SELF{i}"
        job = data / "jobs" / pid / "package"
        job.mkdir(parents=True)
        (job / "manifest.json").write_text(json.dumps({"device": stages.SELFTEST}))
        con.execute("INSERT INTO packages(id, device) VALUES(?,?)", (pid, stages.SELFTEST))
        con.execute("INSERT INTO jobs(id, package_id, state, mode, created_at) VALUES(?,?,'done','shadow',?)", (pid, pid, f"2026-12-0{i + 1}"))
    con.commit()
    assert housekeeping.clean_selftests(data, con) == ["SELF1", "SELF0"] and (data / "jobs" / "SELF0").exists()
    housekeeping.clean_selftests(data, con, apply=True)
    assert sorted(p.name for p in (data / "jobs").iterdir()) == sorted(["SELF2", real])


def test_an_update_loads_the_new_code():
    install = (ROOT / "server/deploy/install.sh").read_text(encoding="utf-8")
    assert "systemctl restart mama-inbox mama-worker" in install and "Restart=always" in install
    update = (ROOT / "server/deploy/update.sh").read_text(encoding="utf-8")
    assert "as_owner mamactl selftest" in update and not re.search(r"mamactl e2e\s*$", update, re.M)


def test_a_review_correction_lands_in_the_notebook(data):
    con, job = db.connect(data), data / "jobs" / "J"
    (job / "versions" / "v1").mkdir(parents=True)
    (job / "versions" / "v1" / "out.mp4").write_bytes(b"v")
    (job / "src.mp4").write_bytes(b"s")
    db.set_state(con, "J", "done")
    review.add(job, 1, 12.0, "previše zuma")
    review.request_revision(job, con)
    (c,) = corrections.load(data, "open")
    assert (c["text"], c["job"], c["from"]) == ("previše zuma", "J", "review")


def test_no_new_version_without_the_source(data):
    con, job = db.connect(data), data / "jobs" / "J"
    (job / "versions" / "v1").mkdir(parents=True)
    (job / "versions" / "v1" / "out.mp4").write_bytes(b"v")
    db.set_state(con, "J", "done")
    review.add(job, 1, 1.0, "x")
    with pytest.raises(ValueError, match="pošalji snimku ponovno"):
        review.request_revision(job, con)
    assert review.open_items(job), "the comment is still open"


def test_the_notebook_by_hand(data, capsys):
    mamactl.main(["correction", "add", "prebrzo reže"])
    mamactl.main(["correction", "rule", "1", "--note", "PR 13"])
    capsys.readouterr()
    mamactl.main(["correction", "list"])
    assert "nema otvorenih" in capsys.readouterr().out
    mamactl.main(["correction", "list", "--all"])
    assert "PR 13" in capsys.readouterr().out


def test_health_says_when_the_installed_skill_drifted(tmp_path):
    home = tmp_path / "hermes"
    p = home / "profiles/mama/skills/mama-video-auto/SKILL.md"
    p.parent.mkdir(parents=True)
    text = (ROOT / "skills/mama-video-auto/SKILL.md").read_text(encoding="utf-8")
    p.write_text(text, encoding="utf-8")
    assert housekeeping.skill_state(ROOT, [home]) == "isti kao u repou"
    p.write_text(text + "\nextra", encoding="utf-8")
    assert "RAZLIKUJE" in housekeeping.skill_state(ROOT, [home])
