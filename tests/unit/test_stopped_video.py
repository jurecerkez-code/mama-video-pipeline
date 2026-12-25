"""A good version, then one the gate stopped: who sees what, who gets what, and what happens to her changes meanwhile.
Every case here went wrong once in the hands of a reviewer (25 Dec 2026)."""
import datetime as dt
import json
import os
import sys
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "server"))

from pipeline import changes, config, db, gate, notify, retention, review, send, versions  # noqa: E402

CFG = {"title": "PRVI", "intro": {"title": "PRVI"}, "graphics": [{"kind": "list", "text": x} for x in "ABC"]}
WORDS = [{"w": "Pijte", "s": 0.5, "e": 1.0}, {"w": "vodu.", "s": 1.0, "e": 1.6}]
PLAN = {"duration": 20.0, "segments": [{"src_s": 0.0, "src_e": 20.0, "out_s": 0.0, "out_e": 20.0}]}
ENV = {"MAIL_MOM": "mama@example.com", "MAIL_JURE": "jure@example.com", "PIPELINE_MODE": "shadow"}


@pytest.fixture
def e(tmp_path, monkeypatch):
    """v1 is good and hers, the video after it is held."""
    from fastapi.testclient import TestClient
    from inbox.app import create_app
    job = tmp_path / "jobs" / "01A"
    (job / "package").mkdir(parents=True), (job / "work").mkdir()
    (job / "package" / "manifest.json").write_text(json.dumps({"package_id": "01A", "device": "mama-laptop", "kind": "single", "clips": [], "scripts": []}))
    (job / "src.mp4").write_bytes(b"source")
    con = db.connect(tmp_path)
    con.execute("INSERT INTO packages(id, device, manifest_json) VALUES('01A', 'mama-laptop', '{}')")
    con.execute("INSERT INTO jobs(id, package_id, state, mode, created_at, updated_at) VALUES('01A', '01A', 'done', 'shadow', ?, ?)", (db.now(), db.now()))
    con.commit()
    make(job, b"video one", CFG)
    versions.save(job, "prva montaža"), versions.release(job)
    mails, told = [], []
    monkeypatch.setattr(gate, "send_message", lambda env, subject, body, to, attachment=None: mails.append((to, Path(attachment).read_bytes() if attachment else None)) or to)
    monkeypatch.setattr(notify, "telegram", lambda env, text: told.append(text) or True)
    for k, v in {**ENV, "REVIEW_BASE_URL": "http://video-server:8787"}.items():
        monkeypatch.setenv(k, v)
    c = TestClient(create_app(tmp_path, "shadow"))
    c.get(f"/review/login?code={review.new_code(con)}")
    c.headers["Authorization"] = f"Bearer {db.add_device(con, 'mama-laptop')}"

    class E:
        pass
    x = E()
    x.data, x.job, x.con, x.c, x.mails, x.told = tmp_path, job, con, c, mails, told
    x.state = lambda: db.get_job(con, "01A")["state"]
    x.page = lambda: c.get("/review/01A/data").json()
    x.hers = lambda: c.get("/v1/videos/01A").json()
    x.post = lambda what, **b: c.post(f"/review/01A/{what}", json=b)
    return x


def make(job, video: bytes, cfg: dict):
    (job / "out.mp4").write_bytes(video)
    (job / "config.json").write_text(json.dumps(cfg), encoding="utf-8")
    (job / "decision.json").write_text(json.dumps({"title": cfg["title"], "graphics": list(cfg.get("graphics", []))}), encoding="utf-8")
    (job / "work" / "plan.json").write_text(json.dumps(PLAN)), (job / "work" / "captions.json").write_text(json.dumps(WORDS))


def stop(e, video=b"video two", title="DRUGI"):
    make(e.job, video, {**CFG, "title": title})
    db.set_state(e.con, "01A", "held", hold_reason="titl preko lica")


def test_the_button_sends_the_video_he_watched_and_no_other(e):
    stop(e)
    d = e.page()
    assert d["good"] == 1 and d["stopped"]["n"] == 0 and [v["n"] for v in d["versions"]] == [1, 0]
    time.sleep(0.01)
    (e.job / "out.mp4").write_bytes(b"video three")         # he left the page open, and the next one was stopped as well
    os.utime(e.job / "out.mp4", (time.time() + 5, time.time() + 5))
    r = e.post("approve", stamp=d["stopped"]["stamp"])
    assert r.status_code == 409 and "Osvježi" in r.json()["detail"] and not e.mails and e.state() == "held"
    assert e.c.get("/review/01A/v/0/video").headers["cache-control"] == "no-store", "every stopped one has the same address"
    assert e.post("approve", stamp=e.page()["stopped"]["stamp"]).json() == {"ok": True, "to": "mama@example.com"}
    assert e.mails == [("mama@example.com", b"video three")] and e.state() == "done" and e.hers()["shown"] == 2


def test_he_may_also_stay_with_the_last_good_one(e):
    changes.submit(e.job, e.con, 1, [{"kind": "comment", "t": 2, "text": "ovo malo drugačije"}])
    stop(e)
    r = e.post("release")
    assert r.json() == {"ok": True, "n": 1} and e.state() == "done" and not e.mails, "she has had it all along"
    assert json.loads((e.job / "config.json").read_text())["title"] == "PRVI" and (e.job / "out.mp4").read_bytes() == b"video one"
    d = e.page()
    assert d["stopped"] is None and [v["n"] for v in d["versions"]] == [1] and d["next"] == 3, "a number is used once"
    changes.submit(e.job, e.con, 1, [{"kind": "comment", "t": 5, "text": "samo ovo"}])
    assert [c["text"] for c in review.sent_for(e.job, 3)] == ["samo ovo"], "what he has let go is not asked again"


def test_a_pinned_comment_of_his_does_not_lock_her_out(e):
    stop(e)
    assert e.post("comments", version=0, t=1, text="titl spusti").json()["version"] == 2
    h = e.hers()
    assert h["shown"] == 1 and h["can_change"] and [v["n"] for v in h["versions"]] == [1]
    assert e.c.post("/v1/videos/01A/keep", json={"version": 1}).json() == {"deleted": []} and versions.taken_at(e.job), "her download counts"
    assert versions.numbers(e.job) == [1, 2], "the stopped one waits for Jure"
    assert e.c.post("/v1/videos/01A/changes", json={"version": 1, "items": [{"kind": "title", "text": "novi"}]}).status_code == 200


def test_what_she_asked_before_is_made_together_with_the_new(e):
    """The gate stopped what came of her first wish. She sees the old video, asks for one more thing, and waits for both."""
    changes.submit(e.job, e.con, 1, [{"kind": "title", "text": "bolji naslov"}])
    stop(e, title="BOLJI NASLOV")
    r = changes.submit(e.job, e.con, 1, [{"kind": "sound", "choice": "music_loud"}])
    cfg = json.loads((e.job / "config.json").read_text(encoding="utf-8"))
    assert r["how"] == "code" and cfg["title"] == "BOLJI NASLOV" and cfg["music_lufs"] == changes.MUSIC_LUFS - 3
    assert len(review.sent_for(e.job, r["next"])) == 2
    db.set_state(e.con, "01A", "held")
    review._write(e.job, [*review.comments(e.job), {"id": "c9", "version": 1, "t": 1, "text": "Jure: kraće", "status": "sent", "into": r["next"]}])
    assert changes.submit(e.job, e.con, 1, [{"kind": "sound", "choice": "music_quiet"}])["how"] == "hermes", "his wish needs Hermes, so it goes there"


def test_two_graphics_removed_at_once_are_the_two_she_meant(e):
    changes.submit(e.job, e.con, 1, [{"kind": "graphic", "n": 1, "choice": "remove"}, {"kind": "graphic", "n": 2, "choice": "remove"}])
    assert [g["text"] for g in json.loads((e.job / "config.json").read_text())["graphics"]] == ["C"]


def test_the_older_version_she_takes_back_settles_it(e):
    make(e.job, b"video two", {**CFG, "title": "DRUGI"})
    versions.save(e.job, "druga")
    stop(e, b"video three", "TRECI")
    assert changes.restore(e.job, e.con, 1) == 4 and e.state() == "done" and versions.meta(e.job, 4)["note"] == "vraćena verzija 1"
    assert versions.finished(e.job).read_bytes() == b"video one"


def test_while_the_mail_is_on_its_way_nothing_is_sent_twice_and_no_change_is_lost(e, monkeypatch):
    stop(e)
    said = []

    def slow(env, subject, body, to, attachment=None):
        said.append(e.state())
        with pytest.raises(ValueError):
            send.approve(e.job, e.con, dict(ENV))           # he reloads the page and clicks again
        changes.submit(e.job, e.con, 2, [{"kind": "title", "text": "jos jedan"}])       # she is quick
        return to
    monkeypatch.setattr(gate, "send_message", slow)
    send.approve(e.job, e.con, dict(ENV))
    assert said == ["checked"] and e.state() == "rerender"


def test_a_mail_that_google_refused_goes_to_her_later_not_to_him(e, monkeypatch):
    stop(e)
    fine = gate.send_message
    monkeypatch.setattr(gate, "send_message", lambda *a, **k: (_ for _ in ()).throw(OSError("puno")))
    assert e.post("approve").json() == {"ok": True, "to": ""} and e.state() == "checked" and e.hers()["shown"] == 2
    monkeypatch.setattr(gate, "send_message", fine)
    assert send.mail_again(e.job, e.con, dict(ENV))[0] == 0 and e.mails == [("mama@example.com", b"video two")] and e.state() == "done"


def test_the_sunday_trial_never_reaches_her(e):
    m = json.loads((e.job / "package" / "manifest.json").read_text())
    (e.job / "package" / "manifest.json").write_text(json.dumps({**m, "device": "selftest"}))
    stop(e)
    notify.transition(e.con, "01A", "held", hold_reason="usne")
    assert "nedjeljna proba" in e.told[-1] and "review/login" not in e.told[-1]
    assert e.post("approve").status_code == 409 and not e.mails


def test_an_old_mail_carries_the_good_video(e):
    import mamactl
    e.con.execute("UPDATE jobs SET title='x'"), e.con.commit()
    stop(e)
    os.environ["DATA_DIR"], was = str(e.data), os.environ["DATA_DIR"]
    try:
        mamactl.main(["resend", "01A", "--to", "mom"])
    finally:
        os.environ["DATA_DIR"] = was
    assert e.mails == [("mama@example.com", b"video one")]


def test_a_power_cut_right_after_a_version_was_saved_closes_nothing(e, monkeypatch):
    """Linux writes files up to half a minute later: the folder was there with its name, and every file in it had 0 bytes."""
    synced = []
    real = os.fsync
    monkeypatch.setattr(os, "fsync", lambda fd: synced.append(os.readlink(f"/proc/self/fd/{fd}") if os.path.exists("/proc/self/fd") else "?") or real(fd))
    make(e.job, b"video two", {**CFG, "title": "DRUGI"})
    versions.save(e.job, "druga")
    if synced and synced[0] != "?":
        assert {Path(p).name for p in synced if ".v2.part" in p} >= {"out.mp4", "config.json", "meta.json", "captions.json"}, "on the disk before it has its name"
    (e.job / "versions" / "v2" / "meta.json").write_bytes(b"")          # and one from before that
    assert e.c.get("/v1/videos").status_code == 200 and e.hers()["shown"] == 2 and versions.good(e.job) == 2
    assert retention.stuck_to_warn(e.data, e.con, dt.datetime.now(dt.timezone.utc) + dt.timedelta(days=25)) == []


def test_the_page_says_who_gets_the_next_one(e, monkeypatch):
    assert e.page()["straight"] is False
    e.con.execute("UPDATE jobs SET mode='auto'"), e.con.commit()
    (e.data / "mode").write_text("auto\n")
    monkeypatch.setenv("DATA_DIR", str(e.data))
    assert config.mode(config.load()) == "auto" and e.page()["straight"] is True
