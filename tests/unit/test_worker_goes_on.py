"""One broken video, a sleeping model, a full mailbox or a full disk never stops the rest, and Jure always hears about it
(decision D28; found on 24 Dec 2026 by breaking the server on purpose)."""
import datetime as dt
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "server"))
from pipeline import db, gate, llm, notify, retention, send, stages, versions  # noqa: E402

CFG = {"start": 0, "end": 100, "title": "NASLOV", "subtitle": "podnaslov"}


TOLD: list[str] = []


@pytest.fixture
def data(tmp_path, monkeypatch):
    TOLD.clear()
    monkeypatch.setattr(notify, "deliver", lambda env, text: TOLD.append(text) or "telegram")
    monkeypatch.setattr(notify, "telegram", lambda env, text: True)
    monkeypatch.setattr(stages.llm, "awake", lambda env: None)
    return tmp_path


def make(data: Path, con, jid: str, state: str = "received", **files) -> Path:
    job = data / "jobs" / jid
    (job / "package").mkdir(parents=True)
    (job / "work").mkdir()
    (job / "package" / "manifest.json").write_text(json.dumps({"package_id": jid, "kind": "single", "scripts": [""], "clips": [{"name": "a.mp4"}]}), encoding="utf-8")
    (job / "package" / "a.mp4").write_bytes(b"clip")
    for name in ("src.mp4", "work/tr.json", "work/sheet_start.png", "work/candidates.png"):
        (job / name).write_text("[]", encoding="utf-8")
    for name, text in files.items():
        (job / f"{name}.json").write_text(text, encoding="utf-8")
    db.add_job(con, jid, "shadow")
    db.set_state(con, jid, state)
    return job


def state(con, jid):
    return db.get_job(con, jid)["state"]


def test_a_decision_nobody_can_read_goes_back_to_hermes_and_then_stops_only_its_own_video(data, monkeypatch):
    con = db.connect(data)
    make(data, con, "A", decision="{this is not json", config=json.dumps(CFG))
    make(data, con, "B")
    asked = []

    def hermes(job, c=None, **kw):
        asked.append((job.name, (job / "task.md").read_text(encoding="utf-8") if job.name == "A" else ""))
        if job.name == "A":
            (job / "decision.json").write_text("[]", encoding="utf-8")      # still no decision, now a list
        else:
            db.set_state(con, "B", "done")
    monkeypatch.setattr(stages, "hermes", hermes)
    monkeypatch.setattr(gate, "doubts", lambda job, env: [])
    stages.worker(data, con, once=True)
    assert [a[0] for a in asked] == ["A", "B"] and "nije ispravan" in asked[0][1], "Hermes hears what is wrong, once"
    assert state(con, "A") == "held" and state(con, "B") == "done"
    assert any("mamactl show A" in t and "zadržan" in t for t in TOLD)


def test_an_error_nobody_thought_of_ends_one_job_and_the_next_one_goes_on(data, monkeypatch):
    con = db.connect(data)
    make(data, con, "A"), make(data, con, "B")

    def advance(job, c):
        if job.name == "A":
            raise ZeroDivisionError("nobody thought of this")
        db.set_state(c, job.name, "done")
    monkeypatch.setattr(stages, "advance", advance)
    stages.worker(data, con, once=True)
    assert state(con, "A") == "failed" and "nobody thought" in db.get_job(con, "A")["hold_reason"]
    assert state(con, "B") == "done" and any("mamactl show A" in t and "nije uspio" in t for t in TOLD)


def test_a_sleeping_model_costs_nothing_and_the_video_waits(data, monkeypatch):
    con = db.connect(data)
    make(data, con, "A")
    monkeypatch.setattr(stages.llm, "awake", lambda env: (_ for _ in ()).throw(llm.Silent("model na Nebiusu ne odgovara (HTTP 503)")))
    monkeypatch.setattr(stages.subprocess, "run", lambda *a, **k: pytest.fail("no session may start"))
    for n in range(1, 7):
        db.set_state(con, "A", state(con, "A"), next_try_at=None)
        stages.worker(data, con, once=True)
        row = db.get_job(con, "A")
        assert row["state"] == "hermes" and row["next_try_at"] > db.now() and row["attempts"] == 0
        assert len(TOLD) == (1 if n >= 6 else 0), "an hour of silence is worth one word to Jure"
    assert "ide dalje sam" in TOLD[0]


def test_a_refused_key_is_told_at_once(data, monkeypatch):
    con = db.connect(data)
    make(data, con, "A", state="hermes")
    monkeypatch.setattr(stages.llm, "awake", lambda env: (_ for _ in ()).throw(llm.Refused("Nebius odbija ključ ili račun (HTTP 402)")))
    stages.worker(data, con, once=True)
    assert state(con, "A") == "hermes" and "HTTP 402" in TOLD[0]


def test_a_step_that_takes_the_worker_down_with_it_is_not_started_for_ever(data, monkeypatch):
    """Linux kills a transcription for memory and the worker with it: nobody is left to count, so the try counts before it starts."""
    con = db.connect(data)
    job = make(data, con, "A")
    (job / "work" / "tr.json").unlink()
    monkeypatch.setattr(stages, "analyze", lambda j, c=None: (_ for _ in ()).throw(SystemExit("killed")))
    for n in (1, 2, 3):
        with pytest.raises(SystemExit):
            stages.advance(job, con)
        assert db.get_job(con, "A")["attempts"] == n
    stages.worker(data, con, once=True)
    assert state(con, "A") == "failed" and "3 puta počeo" in db.get_job(con, "A")["hold_reason"]


def test_what_hermes_wrote_counts_more_than_how_it_ended(data, monkeypatch):
    con = db.connect(data)
    job = make(data, con, "A", state="hermes")

    def run(cmd, **kw):
        for n in ("decision.json", "config.json"):
            (job / n).write_text(json.dumps(CFG), encoding="utf-8")
        return stages.subprocess.CompletedProcess(cmd, 1)        # Hermes says 1 when it used up its turns
    monkeypatch.setattr(stages.subprocess, "run", run)
    stages.hermes(job, con)
    assert state(con, "A") == "hermes" and stages.next_stage(job) == "render"


def test_a_session_that_broke_off_is_made_again(data, monkeypatch):
    con = db.connect(data)
    job = make(data, con, "A", state="revise")
    monkeypatch.setattr(stages.subprocess, "run", lambda cmd, **kw: stages.subprocess.CompletedProcess(cmd, 1))
    stages.work_on(job, con)
    row = db.get_job(con, "A")
    assert row["state"] == "revise" and row["next_try_at"], "her change is not lost because a session broke off"


def test_her_small_change_goes_before_everything_that_waits(data):
    con = db.connect(data)
    for i, s in enumerate(("received", "received", "rerender", "gate")):
        make(data, con, f"J{i}", state=s)
        con.execute("UPDATE jobs SET created_at=? WHERE id=?", (f"2026-12-2{i}T10:00:00+00:00", f"J{i}"))
    order, skip = [], set()
    while job := stages.next_job(data, con, skip):
        order.append(job.name), skip.add(job.name)
    assert order == ["J2", "J3", "J0", "J1"]


def test_a_mail_that_did_not_go_is_sent_again_and_jure_hears_it_once(data, monkeypatch):
    con = db.connect(data)
    job = make(data, con, "A", state="gate", decision="{}", config=json.dumps(CFG))
    (job / "out.mp4").write_bytes(b"video")
    monkeypatch.setattr(gate, "check", lambda *a: [])
    monkeypatch.setattr(gate, "mail", lambda *a, **k: (_ for _ in ()).throw(OSError("mailbox full")))
    send.submit(job, con)
    assert state(con, "A") == "checked" and versions.latest(job) == 1 and len(TOLD) == 1
    db.set_state(con, "A", "checked", next_try_at="2026-01-01T00:00:00+00:00")
    stages.worker(data, con, once=True)
    assert state(con, "A") == "checked" and db.get_job(con, "A")["next_try_at"] > db.now() and len(TOLD) == 1
    (job / "work" / "mail_since.txt").write_text((dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=60)).isoformat(), encoding="utf-8")
    db.set_state(con, "A", "checked", next_try_at="2026-01-01T00:00:00+00:00")
    stages.worker(data, con, once=True)
    assert db.get_job(con, "A")["next_try_at"] is None, "after two days only by hand"
    db.set_state(con, "A", "checked", next_try_at="2026-01-01T00:00:00+00:00")
    monkeypatch.setattr(gate, "mail", lambda *a, **k: "jure@example.com")
    stages.worker(data, con, once=True)
    assert state(con, "A") == "done" and versions.latest(job) == 1


def test_a_message_that_cannot_go_waits_and_is_not_lost(tmp_path, monkeypatch):
    env, up = {"MAIL_JURE": "jure@example.com"}, []
    monkeypatch.setattr(gate, "send_message", lambda *a, **k: (_ for _ in ()).throw(OSError("no network")))
    assert not notify.tell(tmp_path, env, "prva") and not notify.tell(tmp_path, env, "druga")
    assert notify.flush(tmp_path, env) == 0
    monkeypatch.setattr(gate, "send_message", lambda env, subject, body, to, attachment=None: up.append((subject, to)) or to)
    assert notify.flush(tmp_path, env) == 2 and [u[0] for u in up] == ["prva", "druga"]
    assert notify.flush(tmp_path, env) == 0 and not (tmp_path / notify.UNSENT).exists()


def test_a_clip_nobody_can_open_is_left_out_and_named(data, monkeypatch):
    con = db.connect(data)
    job = make(data, con, "A")
    (job / "package" / "manifest.json").write_text(json.dumps({"kind": "single", "clips": [{"name": "a.mp4"}, {"name": "b.mp4"}]}), encoding="utf-8")
    (job / "package" / "b.mp4").write_bytes(b"cut off")
    monkeypatch.setattr(stages, "clip_seconds", lambda c: 30.0 if c.name == "a.mp4" else 0.0)
    monkeypatch.setattr(stages, "mirrored_clips", lambda j, clips: [])
    joined = []

    def editor(j, *args, **kw):
        joined.extend(Path(a).name for a in args[2:])
        (j / "src.part.mp4").write_bytes(b"joined")
        return ""
    monkeypatch.setattr(stages, "run_editor", editor)
    stages.prepare(job, con)
    assert joined == ["a.mp4"] and "b.mp4" in (job / "task.md").read_text(encoding="utf-8")
    monkeypatch.setattr(stages, "clip_seconds", lambda c: 0.0)
    with pytest.raises(RuntimeError, match="a.mp4, b.mp4"):
        stages.prepare(job)


def test_without_room_the_video_waits_and_jure_hears_it_once(data, monkeypatch):
    con = db.connect(data)
    job = make(data, con, "A")
    (job / "src.mp4").unlink()
    monkeypatch.setattr(stages, "clip_seconds", lambda c: 30.0)
    monkeypatch.setattr("pipeline.housekeeping.disk", lambda p: {"free_gb": 3.0, "free_pct": 1.0})
    for _ in range(2):
        db.set_state(con, "A", "received", hold_reason=db.get_job(con, "A")["hold_reason"], next_try_at=None)
        stages.worker(data, con, once=True)
        assert state(con, "A") == "received" and db.get_job(con, "A")["next_try_at"] > db.now()
    assert len(TOLD) == 1 and "Oslobodi mjesto" in TOLD[0]


def test_hours_of_recordings_are_held_with_a_clear_sentence(data, monkeypatch):
    con = db.connect(data)
    job = make(data, con, "A")
    (job / "src.mp4").unlink()
    monkeypatch.setattr(stages, "clip_seconds", lambda c: 90 * 60.0)
    stages.worker(data, con, once=True)
    assert state(con, "A") == "held" and "90 minuta" in db.get_job(con, "A")["hold_reason"]


def test_mom_hears_once_that_her_video_is_late_and_only_when_videos_go_straight_to_her(data, monkeypatch):
    from pipeline import config
    ux = (ROOT / "docs/UX_COPY_HR.md").read_text(encoding="utf-8")
    assert notify.LATE[0] in ux and notify.LATE[1].strip() in ux
    env = {"MAIL_MOM": "mama@example.com", "MAIL_JURE": "jure@example.com", "PIPELINE_MODE": "auto"}
    monkeypatch.setattr(config, "load", lambda path=None: dict(env))
    mails = []
    monkeypatch.setattr(gate, "send_message", lambda e, subject, body, to, attachment=None: mails.append((subject, to)) or to)
    con = db.connect(data)
    make(data, con, "A"), make(data, con, "B")
    con.execute("UPDATE jobs SET mode='auto' WHERE id='A'")
    con.commit()
    notify.transition(con, "A", "held", hold_reason="nema osmijeha")
    notify.transition(con, "A", "failed", hold_reason="opet")
    notify.transition(con, "B", "held", hold_reason="posao iz shadow načina")
    assert mails == [("Video malo kasni", "mama@example.com")] and len(TOLD) == 3
    env["PIPELINE_MODE"] = "shadow"
    make(data, con, "C")
    con.execute("UPDATE jobs SET mode='auto' WHERE id='C'")
    con.commit()
    notify.transition(con, "C", "held", hold_reason="x")
    assert len(mails) == 1


def test_a_package_nobody_can_open_is_held_at_once(data, monkeypatch):
    """Found by tests/e2e on 25 Dec 2026: it was tried three times over ten minutes, as if it could heal."""
    con = db.connect(data)
    job = make(data, con, "A")
    (job / "src.mp4").unlink()
    monkeypatch.setattr(stages, "clip_seconds", lambda p: 0.0)
    stages.worker(data, con, once=True)
    row = db.get_job(con, "A")
    assert row["state"] == "held" and "ne može otvoriti: a.mp4" in row["hold_reason"] and len(TOLD) == 1


def test_a_video_deleted_in_the_middle_of_its_render_does_not_come_back(data, monkeypatch):
    """25 Dec 2026, on the virtual server: the worker put its row back, and that night's update waited for a video that was gone."""
    con = db.connect(data)
    job = make(data, con, "A")

    def deleted_meanwhile(j, c):
        retention.remove(data, con, "A")
        db.set_state(con, "A", "render")        # the step ends and says where it is
    monkeypatch.setattr(stages, "advance", deleted_meanwhile)
    stages.work_on(job, con)
    assert db.get_job(con, "A")
    assert stages.next_job(data, con) is None and db.get_job(con, "A") is None


def test_the_room_a_video_needs_is_counted_in_minutes_not_in_the_size_of_her_clips(tmp_path, monkeypatch):
    """Fourteen minutes of 4K from her camera are about 10 GB. Ten times that would have waited for ever on a small disk."""
    free = {}
    monkeypatch.setattr("pipeline.housekeeping.disk", lambda p: {"free_gb": free["gb"], "free_pct": 50.0})
    free["gb"] = 30.0
    stages.room_for(tmp_path, 14, {})
    free["gb"] = 25.0
    with pytest.raises(stages.NoRoom, match="oko 29 GB"):
        stages.room_for(tmp_path, 14, {})
    free["gb"] = 9.0
    stages.room_for(tmp_path, 1, {})
