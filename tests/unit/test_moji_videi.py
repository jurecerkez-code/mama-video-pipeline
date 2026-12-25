"""Block 7.2, decision D23: mom changes a finished video in "Moji videi" in her own app.

Each block is tested the way it is used: the map says what is on screen at a second, a change of each kind lands
where the editor reads it, the limits hold, the worker's fast path renders and mails, an old version comes back,
and the inbox routes only show a device its own videos."""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "server"))

from pipeline import changes, db, review, stages, timeline, versions  # noqa: E402

MANIFEST = {"package_id": "01MOJ", "created_at": "2026-12-21T10:00:00+00:00", "device": "mama-laptop",
            "client_version": "0.2.0", "kind": "single", "name": "", "parts": 1, "scripts": [], "clips": []}
PLAN = {"duration": 30.0, "cuts": 1, "card": 26.0, "intro_end": 3.0, "camera_noise": [],
        "segments": [{"src_s": 5.0, "src_e": 20.0, "out_s": 0.0, "out_e": 15.0},
                     {"src_s": 25.0, "src_e": 40.0, "out_s": 15.0, "out_e": 30.0}]}
WORDS = [{"w": "Zamislite", "s": 0.5, "e": 1.0}, {"w": "bebu.", "s": 1.0, "e": 1.6},
         {"w": "Čak", "s": 10.0, "e": 10.4}, {"w": "90", "s": 10.4, "e": 10.8}, {"w": "posto", "s": 10.8, "e": 11.2},
         {"w": "beba.", "s": 11.2, "e": 11.8}, {"w": "Naručite", "s": 26.5, "e": 27.0}, {"w": "se.", "s": 27.0, "e": 27.4}]
CFG = {"src": "src.mp4", "start": 5, "end": 40, "title": "ZAMISLITE BEBU", "intro": {"title": "ZAMISLITE BEBU"},
       "graphics": [{"kind": "number", "big": "90", "unit": "%", "text": "beba", "at_word": 3}],
       "overlays": [{"image": "proizvod.png", "t0": 16.0, "dur": 4.0}]}
DEC = {"title": "ZAMISLITE BEBU", "graphics": [{"kind": "number", "big": "90", "unit": "%", "text": "beba"}]}
GFX = {"drawn": [{"graphic": 1, "kind": "number", "t0": 10.2, "dur": 3.5}]}


@pytest.fixture()
def env(tmp_path: Path):
    data = tmp_path
    j = data / "jobs" / "01MOJ"
    (j / "package").mkdir(parents=True)
    (j / "work").mkdir()
    (j / "package" / "manifest.json").write_text(json.dumps(MANIFEST), encoding="utf-8")
    (j / "config.json").write_text(json.dumps(CFG, ensure_ascii=False), encoding="utf-8")
    (j / "decision.json").write_text(json.dumps(DEC), encoding="utf-8")
    for name, d in (("plan.json", PLAN), ("captions.json", WORDS), ("graphics.json", GFX)):
        (j / "work" / name).write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    for name in ("voice.wav", "zoomed.mkv"):
        (j / "work" / name).write_bytes(b"layer")
    (j / "out.mp4").write_bytes(b"video one")
    (j / "src.mp4").write_bytes(b"source")
    versions.save(j, "prva montaža")
    versions.release(j)   # Jure let her see it (D24); the tests of that rule are in test_video_ready.py
    con = db.connect(data)
    token = db.add_device(con, "mama-laptop")
    con.execute("INSERT INTO packages(id, device, manifest_json, received_at) VALUES('01MOJ','mama-laptop','{}',?)",
                (db.now(),))
    db.add_job(con, "01MOJ", "shadow")
    db.set_state(con, "01MOJ", "done")
    return {"data": data, "job": j, "con": con, "token": token}


def state(e) -> str:
    return db.get_job(e["con"], "01MOJ")["state"]


# ---------------------------------------------------------------- the map (timeline.py)

def test_the_map_knows_where_title_graphic_image_card_and_each_sentence_are(env):
    m = timeline.zones(env["job"])
    kinds = {z["kind"]: z for z in m["zones"] if z["kind"] != "sentence"}
    assert kinds["title"]["from"] == 0 and kinds["title"]["to"] == 3.0 and kinds["title"]["text"] == "ZAMISLITE BEBU"
    assert kinds["graphic"]["from"] == 10.2 and kinds["graphic"]["n"] == 1 and "90 %" in kinds["graphic"]["text"]
    assert kinds["image"]["from"] == 16.0 and kinds["image"]["to"] == 20.0
    assert kinds["card"]["from"] == 26.0 and kinds["card"]["to"] == 30.0
    sents = [z for z in m["zones"] if z["kind"] == "sentence"]
    assert [s["text"] for s in sents] == ["Zamislite bebu.", "Čak 90 posto beba.", "Naručite se."]
    assert sents[1]["words"] == [2, 5]


def test_at_a_second_the_most_specific_thing_comes_first_and_the_end_does_not_offer_the_title(env):
    m = timeline.zones(env["job"])
    assert [z["kind"] for z in timeline.here(m, 1.0)] == ["title", "sentence"]
    assert [z["kind"] for z in timeline.here(m, 11.0)] == ["graphic", "sentence"]
    at_end = [z["kind"] for z in timeline.here(m, 27.0)]
    assert at_end == ["card", "sentence"] and "title" not in at_end


def test_a_version_from_before_graphics_were_logged_simply_offers_no_graphic(env):
    (versions.root(env["job"]) / "v1" / "graphics.json").unlink()
    assert not [z for z in timeline.zones(env["job"])["zones"] if z["kind"] == "graphic"]


# ---------------------------------------------------------------- the changes (changes.py)

def test_title_and_music_are_made_by_code_and_take_the_fast_mix(env):
    r = changes.submit(env["job"], env["con"], 1, [{"kind": "title", "text": "beba koja spava", "t": 1},
                                                    {"kind": "sound", "choice": "music_loud", "t": 12}])
    assert r == {"next": 2, "how": "code", "lines": ['naslov: "beba koja spava"', "zvuk: glazba tiše"]}
    cfg = json.loads((env["job"] / "config.json").read_text(encoding="utf-8"))
    dec = json.loads((env["job"] / "decision.json").read_text(encoding="utf-8"))
    assert cfg["title"] == cfg["intro"]["title"] == dec["title"] == "BEBA KOJA SPAVA"
    assert cfg["music_lufs"] == changes.MUSIC_LUFS - changes.MUSIC_STEP_DB
    assert cfg["mix_only"] is True
    assert state(env) == "rerender"
    saved = review.comments(env["job"])
    assert all(c["by"] == "mama" and c["into"] == 2 and c["done_by"] == "code" for c in saved)


def test_noise_takes_the_strong_voice_chain_and_a_full_render(env):
    changes.submit(env["job"], env["con"], 1, [{"kind": "sound", "choice": "noise"}])
    cfg = json.loads((env["job"] / "config.json").read_text(encoding="utf-8"))
    assert cfg["voice_clean"] == "strong" and "mix_only" not in cfg, "the voice is cleaned before the mix"


def test_a_caption_fix_is_pinned_to_the_words_she_paused_on(env):
    changes.submit(env["job"], env["con"], 1, [{"kind": "captions", "words": [2, 5], "text": "Čak 90 % beba."}])
    fix = json.loads((env["job"] / "config.json").read_text(encoding="utf-8"))["fixes"][-1]
    assert fix["from"] == ["Čak", "90", "posto", "beba."] and fix["to"] == ["Čak", "90", "%", "beba."]
    assert fix["after"] == pytest.approx(15.0 - 0.2 + 0.01, abs=0.02), "output 10.0 s is source 15.0 s"


def test_removing_a_graphic_or_the_product_image_is_code_but_new_words_go_to_hermes(env):
    changes.submit(env["job"], env["con"], 1, [{"kind": "graphic", "n": 1, "choice": "remove"},
                                                {"kind": "image", "n": 1, "choice": "remove"}])
    cfg = json.loads((env["job"] / "config.json").read_text(encoding="utf-8"))
    assert cfg["graphics"] == [] and cfg["overlays"] == [] and state(env) == "rerender"


def test_a_cut_a_card_or_a_general_note_needs_hermes_and_code_changes_are_already_made(env):
    r = changes.submit(env["job"], env["con"], 1, [
        {"kind": "title", "text": "NOVI"}, {"kind": "cut", "words": [2, 5], "t": 10.5, "text": "ali ostavi stanku"},
        {"kind": "general", "text": "malo brže"}])
    assert r["how"] == "hermes" and state(env) == "revise"
    cfg = json.loads((env["job"] / "config.json").read_text(encoding="utf-8"))
    assert cfg["title"] == "NOVI" and "mix_only" not in cfg
    lines = review.task_lines(env["job"], 2)
    assert any("[cut]" in x and "Čak 90 posto beba." in x for x in lines)
    assert any("(already changed by code" in x for x in lines)
    assert any(x.endswith("whole video: [general] malo brže") for x in lines), "a general note has no second"


@pytest.mark.parametrize("item, says", [
    ({"kind": "title", "text": "  "}, "naslov"),
    ({"kind": "title", "text": "A" * 41}, "najviše 40"),
    ({"kind": "captions", "words": [40, 41], "text": "x"}, "riječi"),
    ({"kind": "sound", "choice": "louder"}, "zvukom"),
    ({"kind": "graphic", "n": 1, "choice": "text", "text": ""}, "grafici"),
    ({"kind": "card", "text": ""}, "promijeniti"),
    ({"kind": "colour"}, "vrsta"),
])
def test_a_bad_change_is_refused_in_her_words_and_nothing_moves(env, item, says):
    with pytest.raises(changes.ChangeError, match=says):
        changes.submit(env["job"], env["con"], 1, [item])
    assert state(env) == "done" and review.comments(env["job"]) == []


def test_only_the_latest_finished_version_and_at_most_three_rounds_a_day(env):
    with pytest.raises(changes.ChangeError, match="zadnja"):
        changes.submit(env["job"], env["con"], 2, [{"kind": "title", "text": "X"}])
    changes.submit(env["job"], env["con"], 1, [{"kind": "title", "text": "X"}, {"kind": "general", "text": "a"},
                                                {"kind": "sound", "choice": "music_loud"}])
    assert changes.rounds_today(env["job"]) == 1, "three items sent together are one round"
    with pytest.raises(changes.ChangeError, match="radi"):
        changes.submit(env["job"], env["con"], 1, [{"kind": "title", "text": "Y"}])
    items = review.comments(env["job"])
    import datetime as dt
    for k in (1, 2):   # two more rounds earlier today
        t = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=k)).isoformat(timespec="seconds")
        items.append({**items[0], "id": f"c9{k}", "created": t})
    review._write(env["job"], items)
    db.set_state(env["con"], "01MOJ", "done")
    with pytest.raises(changes.ChangeError, match="sutra"):
        changes.submit(env["job"], env["con"], 1, [{"kind": "title", "text": "Z"}])


def test_without_the_source_nothing_can_be_rebuilt(env):
    (env["job"] / "src.mp4").unlink()
    with pytest.raises(changes.ChangeError, match="Juri"):
        changes.submit(env["job"], env["con"], 1, [{"kind": "title", "text": "X"}])


def test_the_music_default_is_the_editors(env):
    sys.path.insert(0, str(ROOT / "server" / "editor"))
    import mama_video
    assert changes.MUSIC_LUFS == mama_video.MUSIC_LUFS


# ---------------------------------------------------------------- the worker's fast path and restore

def test_the_worker_renders_a_code_change_once_then_gates_saves_and_mails(env, monkeypatch):
    changes.submit(env["job"], env["con"], 1, [{"kind": "title", "text": "NOVI NASLOV"}])
    seen = []

    def render(name, job, con=None):
        seen.append((name, json.loads((job / "config.json").read_text(encoding="utf-8")).get("mix_only")))
        (job / "out.mp4").write_bytes(b"video two")
        db.set_state(con, job.name, name)

    sent = []
    import pipeline.send as send
    monkeypatch.setattr(stages, "run_stage", render)
    monkeypatch.setattr(send, "submit", lambda job, con: (sent.append(job.name), versions.save(job, "x"),
                                                          db.set_state(con, job.name, "done")))
    assert stages.advance(env["job"], env["con"]) == "done"
    assert seen == [("render", True)], "one render, the fast mix"
    assert "mix_only" not in json.loads((env["job"] / "config.json").read_text(encoding="utf-8")), \
        "the next full render must not reuse the layers"
    assert sent == ["01MOJ"] and versions.latest(env["job"]) == 2


def test_an_old_version_comes_back_as_the_newest_and_stale_layers_go(env, monkeypatch):
    j = env["job"]
    (j / "out.mp4").write_bytes(b"video two")
    plan2 = dict(PLAN, segments=PLAN["segments"][:1], duration=15.0)
    (j / "work" / "plan.json").write_text(json.dumps(plan2), encoding="utf-8")
    cfg2 = dict(CFG, title="DRUGI")
    (j / "config.json").write_text(json.dumps(cfg2), encoding="utf-8")
    versions.save(j, "druga")
    assert changes.restore(j, env["con"], 1) == 3
    assert (versions.root(j) / "v3" / "out.mp4").read_bytes() == b"video one"
    assert versions.meta(j, 3)["note"] == "vraćena verzija 1"
    assert not (j / "work" / "zoomed.mkv").exists(), "layers cut for v2 must not be mixed under v1's captions"
    with pytest.raises(changes.ChangeError, match="zadnja"):
        changes.restore(j, env["con"], 3)


# ---------------------------------------------------------------- the inbox routes

@pytest.fixture()
def client(env, monkeypatch):
    from fastapi.testclient import TestClient
    from inbox.app import create_app
    env["con"].close()
    c = TestClient(create_app(env["data"], "shadow"))
    other = db.add_device(db.connect(env["data"]), "drugi-laptop")
    return c, {"Authorization": f"Bearer {env['token']}"}, {"Authorization": f"Bearer {other}"}


def test_the_version_she_takes_back_is_there_before_its_mail_goes(client, env, monkeypatch):
    """A mail of 25 MB takes longer than her program waits: she read "Server se ne javlja" although it had worked."""
    import pipeline.gate as gate
    c, mine, _ = client
    j, order = env["job"], []
    (j / "out.mp4").write_bytes(b"video two")
    (j / "config.json").write_text(json.dumps(dict(CFG, title="DRUGI")), encoding="utf-8")
    versions.save(j, "druga")
    versions.release(j)
    monkeypatch.setattr(gate, "mail", lambda job, cfg, e, con=None: order.append((cfg["title"], versions.latest(job))) or "jure")
    r = c.post("/v1/videos/01MOJ/restore", json={"version": 1}, headers=mine)
    assert r.status_code == 200 and r.json() == {"version": 3} and order == [("ZAMISLITE BEBU", 3)]


def test_her_app_sees_only_her_videos_and_never_without_a_token(client):
    c, mine, other = client
    assert c.get("/v1/videos").status_code == 401
    r = c.get("/v1/videos", headers=mine).json()["videos"]
    assert [(v["id"], v["title"], v["version"], v["status"]) for v in r] == [("01MOJ", "ZAMISLITE BEBU", 1, "gotov")]
    assert c.get("/v1/videos", headers=other).json()["videos"] == []
    assert c.get("/v1/videos/01MOJ", headers=other).status_code == 404
    assert c.get("/v1/videos/01MOJ/v/1/video", headers=other).status_code == 404
    assert c.get("/v1/videos/..%2Fetc/v/1/video", headers=mine).status_code in (400, 404)


def test_one_video_carries_its_map_files_and_the_changes_round_trip(client):
    c, mine, _ = client
    d = c.get("/v1/videos/01MOJ", headers=mine).json()
    assert d["can_change"] and d["rounds_left"] == 3 and d["shown"] == 1
    assert {z["kind"] for z in d["map"]["zones"]} >= {"title", "graphic", "image", "card", "sentence"}
    assert c.get("/v1/videos/01MOJ/v/1/video", headers=mine).content == b"video one"
    bad = c.post("/v1/videos/01MOJ/changes", headers=mine, json={"version": 1, "items": [{"kind": "title"}]})
    assert bad.status_code == 409 and "naslov" in bad.json()["detail"]
    ok = c.post("/v1/videos/01MOJ/changes", headers=mine, json={"version": 1, "items": [{"kind": "title", "text": "B"}]})
    assert ok.json()["how"] == "code"
    after = c.get("/v1/videos/01MOJ", headers=mine).json()
    assert after["status"] == "radim" and not after["can_change"] and after["changes"][0]["text"] == "B"


def test_a_fault_of_ours_never_blocks_her_change_and_never_speaks_python_to_her(client, env, monkeypatch):
    """25 Dec 2026, on the virtual server: one odd line in the notebook, and under her new title she read
    'can only concatenate str (not "int") to str'. The change was not made."""
    from pipeline import corrections
    c, mine, _ = client
    (env["data"] / "corrections.jsonl").write_text('{"id": "K1", "text": "proba"}\n[1]\nnot json\n', encoding="utf-8")
    ask = {"version": 1, "items": [{"kind": "title", "text": "B"}]}
    assert c.post("/v1/videos/01MOJ/changes", headers=mine, json={**ask, "version": "prva"}).status_code == 400
    assert c.post("/v1/videos/01MOJ/changes", headers=mine, json=ask).json()["how"] == "code"
    assert [x["id"] for x in corrections.load(env["data"])] == ["K1", 1]
    con = db.connect(env["data"])
    db.set_state(con, "01MOJ", "done")
    monkeypatch.setattr(changes, "learn", lambda *a: 1 / 0)
    assert c.post("/v1/videos/01MOJ/changes", headers=mine, json=ask).status_code == 200 and db.get_job(con, "01MOJ")["state"] == "rerender"
    db.set_state(con, "01MOJ", "done")
    monkeypatch.setattr(changes, "submit", lambda *a: "" + 1)
    from fastapi.testclient import TestClient
    quiet = TestClient(c.app, raise_server_exceptions=False)
    r = quiet.post("/v1/videos/01MOJ/changes", headers=mine, json=ask)
    assert r.status_code == 500 and "concatenate" not in r.text, "her program says: Server je odgovorio greškom. Javi Juri."


def test_older_versions_are_named_by_her_own_changes(client, env):
    c, mine, _ = client
    c.post("/v1/videos/01MOJ/changes", headers=mine, json={"version": 1, "items": [
        {"kind": "title", "text": "B"}, {"kind": "sound", "choice": "music_quiet"}]})
    (env["job"] / "out.mp4").write_bytes(b"video two")
    versions.save(env["job"], "Ispravci: v1 0:00.0 B")
    vs = c.get("/v1/videos/01MOJ", headers=mine).json()["versions"]
    assert [v["note"] for v in vs] == ["prva montaža", 'naslov: "B"; zvuk: glazba glasnije"'.rstrip('"')]


def test_a_render_that_dies_is_made_again_and_only_then_failed(env, monkeypatch):
    """22 Dec: ffmpeg died without a word in the middle of a title change and the video stopped for good."""
    j, con = env["job"], env["con"]
    changes.submit(j, con, 1, [{"kind": "title", "text": "novi", "t": 1}])
    tries = []

    def dies(job, con=None):
        tries.append(job.name)
        raise RuntimeError("editor render failed (1)")
    monkeypatch.setattr(stages, "render", dies)
    for n in (1, 2):
        assert stages.advance(j, con) == "retry"
        row = db.get_job(con, "01MOJ")
        assert row["state"] == "rerender" and row["attempts"] == n and row["next_try_at"], "still her change, not Hermes'"
        assert (j / "work" / "voice.wav").exists(), "the kept layers stay for the next try"
    assert stages.advance(j, con) == "failed" and len(tries) == 3


# ---------------------------------------------------------------- a cut by code (E34)

def test_a_sentence_she_cuts_is_dropped_by_code_without_hermes(env):
    r = changes.submit(env["job"], env["con"], 1, [{"kind": "cut", "words": [2, 5], "t": 10.5}])
    cfg = json.loads((env["job"] / "config.json").read_text(encoding="utf-8"))
    assert r["how"] == "code" and state(env) == "rerender" and "mix_only" not in cfg, "other cuts need a full render"
    (a, b), = cfg["drop"]
    assert 14.8 < a < 15.0 and 16.8 < b < 17.0, "seconds of the source, with a little of the air around the sentence"


def test_almost_the_whole_video_is_not_cut_away(env):
    with pytest.raises(changes.ChangeError):
        changes.submit(env["job"], env["con"], 1, [{"kind": "cut", "words": [0, 6]}])
