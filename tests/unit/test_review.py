"""Review page and versions (decision D16): every gate pass is a version, Jure pins corrections to a
version's timeline, and the next Hermes session gets them translated into source seconds."""
import json
import subprocess as sp
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "server"))

from pipeline import db, review, stages, versions  # noqa: E402

MANIFEST = {
    "package_id": "01REV", "created_at": "2026-12-05T10:00:00+00:00", "device": "mama-laptop",
    "client_version": "0.1.0", "kind": "single", "name": "", "parts": 1,
    "scripts": ["Kokosovo ulje je mast."],
    "clips": [{"name": "DJI_20261205100000_0001_D.MP4", "size": 10, "sha256": "0" * 64,
               "recorded_at": "2026-12-05T10:00:00"}],
}
PLAN = {"duration": 20.0, "cuts": 2, "card": 16.0, "intro_end": 1.5, "camera_noise": [],
        "segments": [{"src_s": 2.0, "src_e": 12.0, "out_s": 0.0, "out_e": 10.0},
                     {"src_s": 15.0, "src_e": 25.0, "out_s": 10.0, "out_e": 20.0}]}
WORDS = [{"w": "Kokosovo", "s": 9.0, "e": 9.6}, {"w": "ulje", "s": 9.6, "e": 10.2},
         {"w": "je", "s": 10.4, "e": 10.6}, {"w": "mast.", "s": 10.6, "e": 11.2}]


@pytest.fixture()
def job(tmp_path: Path) -> Path:
    j = tmp_path / "jobs" / "01REV"
    (j / "package").mkdir(parents=True)
    (j / "work").mkdir()
    (j / "package" / "manifest.json").write_text(json.dumps(MANIFEST), encoding="utf-8")
    (j / "config.json").write_text(json.dumps({"src": "src.mp4", "start": 2, "end": 25, "title": "ULJE"}), encoding="utf-8")
    (j / "decision.json").write_text("{}", encoding="utf-8")
    (j / "work" / "plan.json").write_text(json.dumps(PLAN), encoding="utf-8")
    (j / "work" / "captions.json").write_text(json.dumps(WORDS), encoding="utf-8")
    (j / "out.mp4").write_bytes(b"video one")
    (j / "src.mp4").write_bytes(b"source")
    return j


def test_a_passed_video_becomes_a_version_with_what_made_it(job: Path):
    assert versions.save(job, "prva montaža") == 1
    v1 = job / "versions" / "v1"
    assert {p.name for p in v1.iterdir()} >= {"config.json", "decision.json", "plan.json", "captions.json", "out.mp4", "meta.json"}
    meta = versions.meta(job, 1)
    assert meta["note"] == "prva montaža" and meta["duration"] == 20.0 and meta["cuts"] == 2
    assert versions.save(job, "isti video") == 1, "a repeated submit of the same file is not a new version"
    (job / "out.mp4").write_bytes(b"video two!")
    assert versions.save(job, "druga") == 2
    assert (v1 / "out.mp4").read_bytes() == b"video one", "an older version never changes"


def test_a_second_of_the_output_is_traced_to_the_source_and_its_words(job: Path):
    versions.save(job, "prva")
    where = versions.to_source(job, 1, 10.5)
    assert where["src"] == 15.5, "second 10.5 of the output is in the second kept interval"
    assert "je" in where["words"] and "Kokosovo" in where["words"]
    assert versions.to_source(job, 1, 3.0)["src"] == 5.0


def test_comments_are_kept_per_version_and_only_open_ones_can_be_taken_back(job: Path):
    versions.save(job, "prva")
    with pytest.raises(ValueError):
        review.add(job, 1, 3.0, "   ")
    with pytest.raises(ValueError):
        review.add(job, 7, 3.0, "nema te verzije")
    c = review.add(job, 1, 10.5, "makni ovaj dio")
    assert c["id"] == "c1" and c["status"] == "open" and c["t"] == 10.5
    assert review.remove(job, "c1") and review.comments(job) == []


def test_asking_for_a_new_version_sends_the_open_comments_and_starts_the_worker(job: Path, tmp_path: Path):
    con = db.connect(tmp_path)
    versions.save(job, "prva")
    review.add(job, 1, 10.5, "makni ovaj dio")
    db.set_state(con, job.name, "hermes")
    with pytest.raises(ValueError):
        review.request_revision(job, con)  # still being worked on
    db.set_state(con, job.name, "done")
    assert review.request_revision(job, con) == 2
    assert db.get_job(con, job.name)["state"] == "revise"
    assert review.open_items(job) == [] and review.comments(job)[0]["into"] == 2
    with pytest.raises(ValueError):
        review.request_revision(job, con)  # nothing open any more


def test_the_next_hermes_session_gets_the_corrections_in_source_seconds(job: Path, tmp_path: Path, monkeypatch):
    con = db.connect(tmp_path)
    versions.save(job, "prva")
    review.add(job, 1, 10.5, "makni ovaj dio, ponavlja se")
    db.set_state(con, job.name, "done")
    review.request_revision(job, con)
    seen = {}

    def fake_run(cmd, **kw):
        seen["task"] = (job / "task.md").read_text(encoding="utf-8")
        return sp.CompletedProcess(cmd, 0)

    monkeypatch.setattr(stages.subprocess, "run", fake_run)
    assert "revise" in stages.ACTIVE
    stages.advance(job, con)
    task = seen["task"]
    assert "Jure's corrections for version v2" in task
    assert "v1 at 0:10.5 (source 15.50 s" in task and "makni ovaj dio, ponavlja se" in task
    assert "versions/v1/" in task
    # Hermes ended without submit or hold: the job is held, never left waiting in `revise`
    assert db.get_job(con, job.name)["state"] == "held"


def test_a_revision_that_decided_is_rendered_gated_and_mailed_once(job: Path, tmp_path: Path, monkeypatch):
    """Decision D3 with D16: the revise session only writes decision.json and config.json. The worker must then
    leave `revise`, render that newer config and hand it to the gate, not start one session after another."""
    import os
    import time
    from pipeline import gate, send
    con = db.connect(tmp_path)
    versions.save(job, "prva")
    review.add(job, 1, 10.5, "makni ovaj dio")
    db.set_state(con, job.name, "done")
    review.request_revision(job, con)
    old = time.time() - 600
    for name in ("decision.json", "config.json", "out.mp4"):
        os.utime(job / name, (old, old))
    (job / "src.mp4").write_bytes(b"src")
    (job / "work" / "tr.json").write_text("[]", encoding="utf-8")
    (job / "work" / "sheet_start.png").write_bytes(b"png")
    (job / "work" / "candidates.png").write_bytes(b"png")
    calls = {"hermes": 0, "render": 0, "submit": 0}

    def fake_run(cmd, **kw):  # the Hermes session: a new decision and a real config
        calls["hermes"] += 1
        (job / "decision.json").write_text('{"v": 2}', encoding="utf-8")
        (job / "config.json").write_text(json.dumps({"src": "src.mp4", "start": 2, "end": 22, "title": "ULJE"}),
                                         encoding="utf-8")
        return sp.CompletedProcess(cmd, 0)

    def fake_render(j, c=None):
        calls["render"] += 1
        (j / "out.mp4").write_bytes(b"video two")

    def fake_submit(j, c, env=None):
        calls["submit"] += 1
        db.set_state(c, j.name, "done")
        return 0, []

    monkeypatch.setattr(stages.subprocess, "run", fake_run)
    monkeypatch.setattr(stages, "render", fake_render)
    monkeypatch.setattr(send, "submit", fake_submit)
    monkeypatch.setattr(gate, "check_decision", lambda *_a: [])   # the words are judged in test_decision_first.py
    stages.advance(job, con)
    assert calls == {"hermes": 1, "render": 1, "submit": 1}
    assert db.get_job(con, job.name)["state"] == "done"
    stages.advance(job, con)
    assert calls["hermes"] == 1, "a finished revision never starts another session"


def test_task_md_names_the_skill_folder_so_the_session_can_read_its_references(job: Path):
    """The installed profile carries SKILL.md alone; golden-set.md and the style files live next to it in the repo."""
    stages.write_task(job)
    task = (job / "task.md").read_text(encoding="utf-8")
    line = next(x for x in task.splitlines() if x.startswith("skill_dir: "))
    folder = Path(line.split(": ", 1)[1])
    assert (folder / "SKILL.md").is_file() and (folder / "references" / "golden-set.md").is_file()


def test_without_a_correction_task_md_has_no_correction_section(job: Path):
    stages.write_task(job)
    assert "corrections" not in (job / "task.md").read_text(encoding="utf-8")


# ---------------------------------------------------------------- the page, through the real inbox app
@pytest.fixture()
def client(job: Path, tmp_path: Path):
    from fastapi.testclient import TestClient
    from inbox.app import create_app
    con = db.connect(tmp_path)
    db.set_state(con, job.name, "done", title="ULJE")
    versions.save(job, "prva")
    return TestClient(create_app(tmp_path, "shadow")), con


def test_the_page_needs_a_login_and_a_code_works_once(client):
    c, con = client
    assert c.get("/review").status_code == 401
    assert c.get("/review/01REV/data").status_code == 401
    token = db.add_device(con, "mama-laptop")
    assert c.get("/review/01REV/data", headers={"Authorization": f"Bearer {token}"}).status_code == 401, \
        "a device token is for uploads, it does not open the review page"
    code = review.new_code(con)
    r = c.get(f"/review/login?code={code}&job=01REV", follow_redirects=False)
    assert r.status_code == 200 and "url=/review/01REV" in r.text, "a page that goes on by itself: a redirect loses the cookie when he comes from Gmail"
    assert "httponly" in r.headers["set-cookie"].lower()
    assert "samesite=strict" in r.headers["set-cookie"].lower()
    assert c.get("/review/01REV/data").status_code == 200
    other = type(c)(c.app)
    assert other.get(f"/review/login?code={code}").status_code == 401, "a code works only once"
    r = c.get("/review/login", params={"code": review.new_code(con), "job": '"><script>x</script>'})
    assert r.status_code == 200 and "script" not in r.text and "url=/review" in r.text


def test_comment_seek_and_revise_through_the_page(client):
    c, con = client
    c.get(f"/review/login?code={review.new_code(con)}")
    d = c.get("/review/01REV/data").json()
    assert d["versions"][0]["n"] == 1 and d["versions"][0]["plan"]["duration"] == 20.0
    assert d["versions"][0]["words"][0]["w"] == "Kokosovo" and d["can_revise"] is True
    page = c.get("/review/01REV")
    assert page.status_code == 200 and "Vremenska crta" in page.text
    v = c.get("/review/01REV/v/1/video", headers={"Range": "bytes=0-3"})
    assert v.status_code == 206 and v.content == b"vide", "the player can seek"
    assert c.post("/review/01REV/comments", content="version=1&t=3&text=x",
                  headers={"content-type": "application/x-www-form-urlencoded"}).status_code == 415
    r = c.post("/review/01REV/comments", json={"version": 1, "t": 10.5, "text": "makni ovaj dio"})
    assert r.status_code == 200 and r.json()["id"] == "c1"
    r = c.post("/review/01REV/revise", json={})
    assert r.status_code == 200 and r.json()["next_version"] == 2
    assert db.get_job(con, "01REV")["state"] == "revise"
    assert c.post("/review/01REV/revise", json={}).status_code == 409
    assert c.get("/review/..%2Fsecret/data").status_code in (400, 404)


@pytest.fixture()
def held(job: Path, tmp_path: Path, monkeypatch):
    """The first video of the first day: the gate stopped it."""
    from fastapi.testclient import TestClient
    from inbox.app import create_app
    con = db.connect(tmp_path)
    con.execute("INSERT INTO packages(id, device, manifest_json, received_at) VALUES('01REV', 'mama-laptop', '{}', '2026-12-05')")
    con.execute("INSERT INTO jobs(id, package_id, state, mode, created_at) VALUES('01REV', '01REV', 'received', 'auto', '2026-12-05')")
    con.commit()
    db.set_state(con, job.name, "held", title="ULJE", hold_reason="riječ koju nijedan rječnik ne zna")
    c = TestClient(create_app(tmp_path, "auto"))
    c.get(f"/review/login?code={review.new_code(con)}")
    c.headers["Authorization"] = f"Bearer {db.add_device(con, 'mama-laptop')}"
    return c, con


def test_jure_watches_a_stopped_video_and_mom_does_not(held, job: Path):
    c, _con = held
    d = c.get("/review/01REV/data").json()
    assert [v["n"] for v in d["versions"]] == [0] and d["versions"][0]["words"][0]["w"] == "Kokosovo" and "rječnik" in d["hold_reason"]
    assert c.get("/review/01REV/v/0/video").content == b"video one"
    assert not versions.numbers(job), "looking at it keeps nothing"
    mine = c.get("/v1/videos").json()["videos"][0]
    assert mine["version"] == 0 and mine["status"] == "zadrzan"


def test_he_sends_a_stopped_video_with_one_click(held, job: Path, monkeypatch):
    from pipeline import gate
    c, con = held
    sent = []
    monkeypatch.setattr(gate, "mail", lambda j, cfg, env, con=None, to="": sent.append(to) or "mama@example.com")
    monkeypatch.setenv("MAIL_MOM", "mama@example.com")
    assert c.post("/review/01REV/approve", json={}).json() == {"ok": True, "to": "mama@example.com"} and sent == ["mama@example.com"]
    assert db.get_job(con, "01REV")["state"] == "done" and versions.good(job) == 1
    assert c.get("/v1/videos").json()["videos"][0]["version"] == 1
    assert c.post("/review/01REV/approve", json={}).status_code == 409
    assert c.get("/review/01REV/v/0/video").status_code == 404


def test_his_correction_on_a_stopped_video_makes_the_next_one(held, job: Path):
    c, con = held
    assert c.post("/review/01REV/comments", json={"version": 0, "t": 3, "text": " "}).status_code == 400 and not versions.numbers(job)
    assert c.post("/review/01REV/comments", json={"version": 0, "t": 10.5, "text": "piše se ulje"}).json()["version"] == 1
    assert [v["n"] for v in c.get("/review/01REV/data").json()["versions"]] == [1], "the same video is not shown twice"
    assert versions.good(job) == 0 and c.get("/v1/videos").json()["videos"][0]["version"] == 0, "it still is no video for mom"
    from pipeline import retention
    import datetime as dt
    assert retention.stuck_to_warn(job.parents[1], con, dt.datetime.now(dt.timezone.utc) + dt.timedelta(days=25)) == ["01REV"], "nor one that stays for ever"
    assert c.post("/review/01REV/revise", json={}).json()["next_version"] == 2
    stages.write_task(job)
    assert "piše se ulje" in (job / "task.md").read_text(encoding="utf-8") and "version v2" in (job / "task.md").read_text(encoding="utf-8")
    db.set_state(con, "01REV", "held")
    assert versions.save(job, "Jure je odobrio zadržan video", by="jure") == 1 and versions.good(job) == 1, "he may change his mind"
    assert versions.meta(job, 1)["note"].startswith("Jure je odobrio")


def test_the_mailed_link_lasts_a_month_and_opens_more_than_once(tmp_path: Path):
    """Mom reads the mail hours later and often on her phone: a ten minute one time code is a dead link."""
    con = db.connect(tmp_path)
    env = {"MAIL_JURE": "jure@example.com", "PIPELINE_MODE": "shadow",
           "INBOX_BIND": "10.0.0.5", "INBOX_PORT": "8787"}
    link = review.link(con, env, minutes=review.MAIL_LINK_DAYS * 24 * 60, one_time=False)
    assert "/review/login?code=" in link and "10.0.0.5" in link
    code = link.split("code=")[1]
    assert review.redeem(con, code), "first open works"
    assert review.redeem(con, code), "and the same link still works later, from another device"


def test_jures_own_links_stay_one_time_and_short(tmp_path: Path):
    con = db.connect(tmp_path)
    code = review.new_code(con)
    assert review.redeem(con, code)
    assert review.redeem(con, code) is None, "a link in a chat is used up"
