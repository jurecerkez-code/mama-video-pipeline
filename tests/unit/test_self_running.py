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


def test_a_new_model_key_reaches_hermes_when_the_worker_starts(tmp_path, monkeypatch):
    """KAD_ZAPNE says: write the new key into the settings, restart. Hermes had its own copy and went on with the old one."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("mama_profile", ROOT / "tools/profile.py")
    tool = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tool)
    settings, hermes = tmp_path / "etc" / ".env", tmp_path / "hermes"
    monkeypatch.setattr(tool, "profile_dir", lambda: hermes / "profiles" / "mama")
    monkeypatch.setattr(tool, "env_path", lambda: settings)
    monkeypatch.setattr(sys, "argv", ["profile.py", "--key"])
    (hermes / "profiles" / "mama").mkdir(parents=True), settings.parent.mkdir()
    settings.write_text("NEBIUS_API_KEY=novi\n", encoding="utf-8")
    assert tool.main() == 0 and not (hermes / "profiles" / "mama" / ".env").exists(), "nothing is installed by this"
    for f in (hermes / "profiles" / "mama" / ".env", hermes / ".env"):
        f.write_text("# moje\nNEBIUS_API_KEY=stari\nDRUGO=1\n", encoding="utf-8")
    tool.main()
    assert (hermes / "profiles" / "mama" / ".env").read_text(encoding="utf-8") == "# moje\nNEBIUS_API_KEY=novi\nDRUGO=1\n"
    assert "stari" in (hermes / ".env").read_text(encoding="utf-8"), "on Jure's own laptop his Hermes is not ours"
    settings.write_text("NEBIUS_API_KEY=\n", encoding="utf-8")
    tool.main()
    assert "novi" in (hermes / "profiles" / "mama" / ".env").read_text(encoding="utf-8"), "an empty line takes nothing away"


def test_the_first_mail_for_mom_has_its_words_from_the_book(monkeypatch, capsys):
    import mamactl
    from pipeline import config, gate
    ux = (ROOT / "docs/UX_COPY_HR.md").read_text(encoding="utf-8")
    assert mamactl.FIRST_MAIL[0] in ux and mamactl.FIRST_MAIL[1].strip() in ux
    sent = []
    monkeypatch.setattr(gate, "send_message", lambda e, subject, body, to, attachment=None: sent.append((subject, to)) or to)
    monkeypatch.setattr(config, "load", lambda path=None: {"MAIL_MOM": "mama@example.com", "MAIL_JURE": "jure@example.com"})
    mamactl.main(["test-mail", "--to", "mom"]), mamactl.main(["test-mail"])
    assert sent == [("Ovdje će ti stizati videi", "mama@example.com"), ("mama-pipeline: probni mail", "jure@example.com")]
    monkeypatch.setattr(config, "load", lambda path=None: {"MAIL_JURE": "jure@example.com"})
    with pytest.raises(SystemExit):
        mamactl.main(["test-mail", "--to", "mom"])
    assert len(sent) == 2 and "MAIL_MOM" in capsys.readouterr().out


def test_the_list_of_jobs_is_for_a_person_and_json_for_a_program(data, capsys, monkeypatch):
    con = db.connect(data)
    mamactl.main(["jobs"])
    assert capsys.readouterr().out == "još nema poslova\n"
    monkeypatch.setenv("TZ", "Europe/Zagreb")
    if hasattr(time, "tzset"):
        time.tzset()
    for jid, state, title, reason in (("01A", "done", "KOKOSOVO ULJE", None), ("01B", "held", "KRUH", "riječ koju nijedan rječnik ne zna"), ("01C", "render", None, None)):
        con.execute("INSERT INTO packages(id, manifest_json) VALUES(?, '{}')", (jid,))
        con.execute("INSERT INTO jobs(id, package_id, state, title, hold_reason, created_at) VALUES(?,?,?,?,?,?)",
                    (jid, jid, state, title, reason, f"2026-12-25T08:0{'ABC'.index(jid[2])}:00+00:00"))
    con.commit()
    mamactl.main(["jobs"])
    c, b, a = capsys.readouterr().out.splitlines()
    assert c.split("  ")[0] == ("25.12. 09:02" if hasattr(time, "tzset") else c.split("  ")[0]) and "01C" in c and c.endswith("slažem video")
    assert "zadržan" in b and b.endswith("riječ koju nijedan rječnik ne zna") and "gotov" in a and a.endswith("KOKOSOVO ULJE")
    mamactl.main(["jobs", "--json", "--last", "1"])
    assert json.loads(capsys.readouterr().out)["state"] == "render"
    monkeypatch.undo()
    if hasattr(time, "tzset"):
        time.tzset()


def test_check_says_when_the_server_has_only_a_number(monkeypatch):
    from pipeline import doctor
    monkeypatch.setattr(housekeeping, "key_expiry", lambda: "")
    env = {"INBOX_BIND": "100.101.102.103", "INBOX_PORT": "8787"}
    assert doctor.network({**env, "REVIEW_BASE_URL": "http://video-server.tail1.ts.net:8787"})[0] == doctor.OK
    mark, text = doctor.network({**env, "REVIEW_BASE_URL": "http://100.101.102.103:8787"})
    assert mark == doctor.NOTE and "MagicDNS" in text and doctor.network({"INBOX_BIND": "127.0.0.1"})[0] == doctor.BAD
    mark, text = doctor.network({**env, "REVIEW_BASE_URL": "http://video-server-1.tail1.ts.net:8787"})
    assert mark == doctor.NOTE and "video-server-1" in text and "Obriši onaj stari" in text, "Ubuntu was installed twice"


def test_a_step_is_done_only_when_its_files_are_on_the_disk(data, monkeypatch):
    con, seen = db.connect(data), []
    job = data / "jobs" / "01A"
    (job / "work").mkdir(parents=True)
    db.set_state(con, "01A", "prepared")
    monkeypatch.setattr(stages, "analyze", lambda job, con: seen.append("made"))
    monkeypatch.setattr(stages.os, "sync", lambda: seen.append(len(db.stage_history(con, "01A"))), raising=False)
    stages.run_stage("analyze", job, con)
    assert seen == ["made", 0] and len(db.stage_history(con, "01A")) == 1
