"""Jure hears about every job that ends or stops (ARCHITECTURE section 5, Job states)."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "server"))
from pipeline import db, notify  # noqa: E402


def test_held_failed_checked_and_done_reach_telegram(tmp_path, monkeypatch):
    sent = []
    monkeypatch.setattr(notify, "telegram", lambda env, text: sent.append(text) or True)
    con = db.connect(tmp_path)
    notify.transition(con, "JOB1", "prepared")
    assert sent == [], "a normal step is not news"
    notify.transition(con, "JOB1", "held", hold_reason="tekst preko lica")
    notify.transition(con, "JOB1", "failed", hold_reason="analyze: disk pun")
    notify.transition(con, "JOB1", "checked", hold_reason="mail nije poslan: login")
    notify.transition(con, "JOB1", "done", title="NISU SVE KALORIJE ISTE")
    assert len(sent) == 4
    assert "zadržan" in sent[0] and "tekst preko lica" in sent[0] and "mamactl show JOB1" in sent[0]
    assert "NISU SVE KALORIJE ISTE" in sent[3] and "mamactl show" not in sent[3]
    assert db.get_job(con, "JOB1")["state"] == "done"


def test_a_stopped_video_comes_with_the_link_to_watch_it(tmp_path, monkeypatch):
    sent = []
    monkeypatch.setattr(notify, "telegram", lambda env, text: sent.append(text) or True)
    monkeypatch.setenv("REVIEW_BASE_URL", "http://video-server:8787")
    con = db.connect(tmp_path)
    notify.transition(con, "JOB1", "held", hold_reason="serijal se ne može podijeliti")
    (tmp_path / "jobs" / "JOB1").mkdir(parents=True)
    (tmp_path / "jobs" / "JOB1" / "out.mp4").write_bytes(b"video")
    notify.transition(con, "JOB1", "held", hold_reason="tekst preko lica")
    assert "mamactl show JOB1" in sent[0], "nothing to watch"
    code = sent[1].split("http://video-server:8787/review/login?code=")[1].split("&job=JOB1")[0]
    from pipeline import review
    assert review.redeem(con, code) and review.redeem(con, code), "it opens on his phone and on his laptop"


def test_every_state_has_a_word(tmp_path):
    from pipeline import stages
    assert set(stages.ACTIVE) | {"done", "checked", "held", "failed", "parts"} == set(notify.WORDS)


def test_a_broken_telegram_never_breaks_the_job(tmp_path, monkeypatch):
    def down(env, text):
        raise OSError("no network")
    monkeypatch.setattr(notify, "telegram", down)
    con = db.connect(tmp_path)
    notify.transition(con, "JOB1", "held", hold_reason="x")
    assert db.get_job(con, "JOB1")["state"] == "held"


def test_an_old_queue_file_gets_the_new_columns(tmp_path):
    import sqlite3
    old = sqlite3.connect(tmp_path / "queue.sqlite")
    old.execute("CREATE TABLE jobs (id TEXT PRIMARY KEY, package_id TEXT, video_index INTEGER DEFAULT 0, state TEXT, "
                "mode TEXT, title TEXT, hold_reason TEXT, created_at TEXT, updated_at TEXT)")
    old.execute("INSERT INTO jobs(id, state) VALUES('OLD', 'received')")
    old.commit(); old.close()
    con = db.connect(tmp_path)
    db.set_state(con, "OLD", "prepare", attempts=1, next_try_at="2026-12-04T20:00:00+00:00")
    assert db.get_job(con, "OLD")["attempts"] == 1
