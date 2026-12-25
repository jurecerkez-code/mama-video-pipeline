"""Step definitions for features/09_review.feature (decision D16)."""
import json
import subprocess as sp
import sys
from pathlib import Path

import pytest
from pytest_bdd import given, parsers, scenarios, then, when

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "server"))
from pipeline import db, review, stages, versions  # noqa: E402

scenarios("../../features/09_review.feature")

PLAN = {"duration": 20.0, "cuts": 2, "segments": [
    {"src_s": 2.0, "src_e": 12.0, "out_s": 0.0, "out_e": 10.0},
    {"src_s": 15.0, "src_e": 25.0, "out_s": 10.0, "out_e": 20.0}]}
WORDS = [{"w": "ulje", "s": 9.6, "e": 10.2}, {"w": "je", "s": 10.4, "e": 10.6}, {"w": "mast.", "s": 10.6, "e": 11.2}]


@pytest.fixture
def ctx(tmp_path):
    job = tmp_path / "jobs" / "01ACC"
    (job / "package").mkdir(parents=True)
    (job / "work").mkdir()
    (job / "package" / "manifest.json").write_text(json.dumps({"kind": "single", "clips": [], "scripts": []}))
    for name in ("config.json", "decision.json"):
        (job / name).write_text("{}")
    (job / "work" / "plan.json").write_text(json.dumps(PLAN))
    (job / "work" / "captions.json").write_text(json.dumps(WORDS))
    (job / "out.mp4").write_bytes(b"first render")
    (job / "src.mp4").write_bytes(b"source")
    con = db.connect(tmp_path)
    db.set_state(con, job.name, "done")
    return {"job": job, "con": con, "data": tmp_path}


@given("a job whose video passed the gate")
def passed(ctx):
    versions.save(ctx["job"], "prva montaža")


@when("the gate passes it again with a new render")
def passed_again(ctx):
    (ctx["job"] / "out.mp4").write_bytes(b"second render")
    versions.save(ctx["job"], "druga")


@then("the job has versions v1 and v2")
def two_versions(ctx):
    assert versions.numbers(ctx["job"]) == [1, 2]


@then("version v1 still holds its own video and the timeline that made it")
def v1_kept(ctx):
    v1 = ctx["job"] / "versions" / "v1"
    assert (v1 / "out.mp4").read_bytes() == b"first render"
    assert json.loads((v1 / "plan.json").read_text())["segments"][1]["src_s"] == 15.0


@given("version v1 of a job where second 10.5 of the video comes from second 15.5 of the source")
def v1_with_plan(ctx):
    versions.save(ctx["job"], "prva montaža")
    assert versions.to_source(ctx["job"], 1, 10.5)["src"] == 15.5


@when(parsers.parse('Jure pins the comment "{text}" to second {t:f} and asks for the next version'))
def pin_and_ask(ctx, text, t):
    review.add(ctx["job"], 1, t, text)
    ctx["next"] = review.request_revision(ctx["job"], ctx["con"])


@then("the job waits for a new Hermes session")
def waits(ctx, monkeypatch):
    assert db.get_job(ctx["con"], ctx["job"].name)["state"] == "revise" and ctx["next"] == 2
    seen = {}

    def fake_run(cmd, **kw):
        seen["task"] = (ctx["job"] / "task.md").read_text(encoding="utf-8")
        return sp.CompletedProcess(cmd, 0)

    monkeypatch.setattr(stages.subprocess, "run", fake_run)
    stages.advance(ctx["job"], ctx["con"])
    ctx["task"] = seen["task"]


@then("the task for that session lists the correction at source second 15.50 with the words spoken there")
def task_lists(ctx):
    assert "(source 15.50 s, words: \"ulje je mast.\"): makni ovaj dio" in ctx["task"]


@then("the task tells Hermes to change only what the corrections ask")
def only_that(ctx):
    assert "Change only what these corrections ask" in ctx["task"]


@given("the review page runs in the inbox")
def page(ctx):
    from fastapi.testclient import TestClient
    from inbox.app import create_app
    ctx["client"] = TestClient(create_app(ctx["data"], "shadow"))


@then("a request without a login is refused")
def no_login(ctx):
    assert ctx["client"].get("/review").status_code == 401


@then("a device token from the upload app is refused")
def device_token(ctx):
    token = db.add_device(ctx["con"], "mama-laptop")
    assert ctx["client"].get("/review", headers={"Authorization": f"Bearer {token}"}).status_code == 401


@then("the link in the mail works for thirty days and can be opened more than once, so mom can use it from her phone")
def mail_link(ctx):
    """Jure's own links are short and one time; the one mom gets in the mail lives as long as the mail."""
    env = {"MAIL_JURE": "jure@example.com", "PIPELINE_MODE": "shadow",
           "INBOX_BIND": "127.0.0.1", "INBOX_PORT": "8787"}
    link = review.link(ctx["con"], env, minutes=review.MAIL_LINK_DAYS * 24 * 60, one_time=False)
    code = link.split("code=")[1]
    for attempt in (1, 2):
        r = ctx["client"].get(f"/review/login?code={code}", follow_redirects=False)
        assert r.status_code == 200 and "set-cookie" in r.headers, f"open {attempt} of the mailed link was refused"


@then("a one time link from mamactl review-link works once")
def once(ctx):
    code = review.new_code(ctx["con"])
    c = ctx["client"]
    assert c.get(f"/review/login?code={code}", follow_redirects=False).status_code == 200
    assert type(c)(c.app).get(f"/review/login?code={code}").status_code == 401


@given("a job that is held with a finished video")
def held(ctx, monkeypatch):
    from pipeline import gate, notify
    ctx["told"], ctx["mailed"] = [], []
    monkeypatch.setattr(notify, "telegram", lambda env, text: ctx["told"].append(text) or True)
    monkeypatch.setattr(gate, "mail", lambda j, cfg, env, con=None, to="": ctx["mailed"].append(to) or to)
    for k, v in {"REVIEW_BASE_URL": "http://video-server:8787", "MAIL_MOM": "mama@example.com", "MAIL_JURE": "jure@example.com"}.items():
        monkeypatch.setenv(k, v)
    ctx["con"].execute("INSERT INTO packages(id, device, manifest_json) VALUES('01ACC', 'mama-laptop', '{}')")
    ctx["con"].execute("UPDATE jobs SET package_id='01ACC', mode='shadow' WHERE id='01ACC'")
    ctx["con"].commit()
    notify.transition(ctx["con"], "01ACC", "held", hold_reason="titl preko lica")


@when("Jure opens the link in the message about it")
def opens(ctx):
    page(ctx)
    link = ctx["told"][-1].split("http://video-server:8787")[1]
    assert ctx["client"].get(link).status_code == 200 and link.endswith("job=01ACC")


@then("he reads the reason and watches the video, and mom sees none of it")
def watches(ctx):
    c = ctx["client"]
    d = c.get("/review/01ACC/data").json()
    assert d["hold_reason"] == "titl preko lica" and c.get(f"/review/01ACC/v/{d['versions'][-1]['n']}/video").content == b"first render"
    ctx["hers"] = {"Authorization": f"Bearer {db.add_device(ctx['con'], 'mama-laptop')}"}
    assert c.get("/v1/videos", headers=ctx["hers"]).json()["videos"][0]["version"] == 0


@then('"Dobar je, pošalji mami" gives it to mom, in her program and by mail')
def approves(ctx):
    assert "Dobar je, pošalji mami" in (ROOT / "server/inbox/review.html").read_text(encoding="utf-8")
    c = ctx["client"]
    assert c.post("/review/01ACC/approve", json={}).status_code == 200 and ctx["mailed"] == ["mama@example.com"]
    v = c.get("/v1/videos", headers=ctx["hers"]).json()["videos"][0]
    assert v["version"] == 1 and v["status"] == "gotov"


@then('a comment with "Napravi novu verziju" sends it back to Hermes with that comment')
def corrects(ctx):
    c = ctx["client"]
    (ctx["job"] / "out.mp4").write_bytes(b"second render")          # the next one is stopped as well
    db.set_state(ctx["con"], "01ACC", "held")
    assert c.post("/review/01ACC/comments", json={"version": 0, "t": 10.5, "text": "titl spusti"}).status_code == 200
    assert c.post("/review/01ACC/revise", json={}).status_code == 200 and db.get_job(ctx["con"], "01ACC")["state"] == "revise"
    stages.write_task(ctx["job"])
    assert "titl spusti" in (ctx["job"] / "task.md").read_text(encoding="utf-8")
    assert c.get("/v1/videos", headers=ctx["hers"]).json()["videos"][0]["version"] == 1, "she still has the good one"
