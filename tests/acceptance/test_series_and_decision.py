"""features/02_script.feature (a series, Block 2.5 and 3.3), 04_edit.feature (the decision before the render, the silent
model, Block 3.2) and 13_moji_videi.feature (raw clips, a cut). The recordings are stand ins; the pipeline is the real one."""
import datetime as dt
import json
import sys
from pathlib import Path

import pytest
from pytest_bdd import given, parsers, scenario, then, when

ROOT = Path(__file__).resolve().parents[2]
for p in ("server", "client", "tests/unit"):
    sys.path.insert(0, str(ROOT / p))
import test_decision_first as decision  # noqa: E402
import test_raw_clips as laptop  # noqa: E402
import test_series as clips  # noqa: E402
from mama_uploader import raw  # noqa: E402
from pipeline import changes, corrections, db, gate, llm, send, series, stages, versions, vision  # noqa: E402

F2, F4, F13 = ("../../features/" + n for n in ("02_script.feature", "04_edit.feature", "13_moji_videi.feature"))
job = decision.job          # the fixture of the decision tests


@pytest.fixture
def c(tmp_path, monkeypatch):
    monkeypatch.setenv("MAMA_ENV", str(tmp_path / "no.env"))
    return {"tmp": tmp_path, "mp": monkeypatch}


# ---------------------------------------------------------------- series
@scenario(F2, "A series without scripts")
def test_series_without_scripts():
    pass


@scenario(F2, "A series with scripts")
def test_series_with_scripts():
    pass


@scenario(F2, "A series with all texts in one")
def test_series_with_one_text():
    pass


@scenario(F2, "A finished series arrives as one mail per part")
def test_series_mails():
    pass


@given("the camera is connected in file transfer mode")
@given('she sees "Jedan video", "Serijal" and "Recept"')
@given("the server confirmed a package with clips and a script")
def confirmed():
    pass


@given("a series package with 4 parts and no scripts")
def no_scripts(c):
    c["job"], c["con"] = clips.package(c["tmp"])


@given("a series package with a script for every part")
def scripts(c):
    c["texts"] = [clips.SAID[1], clips.SAID[0], clips.SAID[2], clips.SAID[3]]
    c["job"], c["con"] = clips.package(c["tmp"], scripts=c["texts"], scripts_combined=False)


@given("a series package with 4 parts and one combined text for all of them")
def one_text(c):
    c["text"] = "\n\n".join(f"{i}. dio\n{t}" for i, t in enumerate(clips.SAID, 1))
    c["job"], c["con"] = clips.package(c["tmp"], scripts=[c["text"]])


@when("Hermes edits it")
def edited(c):
    clips.ready(c["job"])
    stages.advance(c["job"], c["con"])


def parts(c):
    return [json.loads((c["tmp"] / "jobs" / k["id"] / "package" / "manifest.json").read_text(encoding="utf-8"))
            for k in series.children(c["con"], "PKG")]


@then("Hermes assigns the clips to 4 parts by what she says in each")
def assigned(c):
    assert [[x["name"] for x in m["clips"]] for m in parts(c)] == [[f"DJI_{i:04d}_D.MP4"] for i in range(1, 5)]


@then('every part is its own video labelled with the series name and "1/4" to "4/4"')
def labelled(c):
    assert [series.label(m) for m in parts(c)] == [f"PROBAVA {i}/4" for i in range(1, 5)]


@then("every part follows its own script, in the order of the scripts")
def follows(c):
    assert [m["scripts"][0] for m in parts(c)] == c["texts"]
    assert [m["clips"][0]["name"] for m in parts(c)] == ["DJI_0002_D.MP4", "DJI_0001_D.MP4", "DJI_0003_D.MP4", "DJI_0004_D.MP4"]


@then("Hermes splits the text into 4 parts and matches each to its clips by the transcript")
def split(c):
    assert [m["scripts"][0] for m in parts(c)] == clips.SAID


@then("when the texts and the recording do not line up into 4 parts, the job is held with what Hermes found")
def does_not_line_up(c, tmp_path_factory):
    c["mp"].setattr(llm, "ask", lambda *a, **k: {"parts": [], "problem": "u snimci su samo tri teme"})
    other, con = clips.package(tmp_path_factory.mktemp("b"), clips=clips.SAID[:3] + ["Ma dobro."], scripts=[c["text"]])
    clips.ready(other)
    stages.advance(other, con)
    row = db.get_job(con, "PKG")
    assert row["state"] == "held" and "samo tri teme" in row["hold_reason"] and "snimka 3" in row["hold_reason"]


@given('the series "Probava" with 4 parts passed the gate')
def passed(c):
    no_scripts(c)
    edited(c)
    c["mails"] = []
    c["mp"].setenv("MAIL_JURE", "jure@example.com")
    c["mp"].setattr(gate, "send_message", lambda env, s, b, to, attachment=None: (c["mails"].append((s, attachment)), to)[1])
    c["mp"].setattr(gate, "check", lambda *a: [])
    for k in series.children(c["con"], "PKG"):
        j = c["tmp"] / "jobs" / k["id"]
        (j / "work").mkdir(exist_ok=True)
        for n in ("decision.json", "config.json"):
            (j / n).write_text(json.dumps({"title": k["id"]}), encoding="utf-8")
        (j / "out.mp4").write_bytes(k["id"].encode())
        send.submit(j, c["con"])


@then("4 emails are sent, each with one part attached")
def four(c):
    assert [a.read_bytes().decode() for _, a in c["mails"]] == [f"PKG-{i}" for i in range(1, 5)]


@then('the subject of the mail is "Serijal {ime serijala}: dio {n} od {N} je gotov" with the name and the part filled in')
def subjects(c):
    assert [s for s, _ in c["mails"]] == [f"Serijal Probava: dio {i} od 4 je gotov" for i in range(1, 5)]


# ---------------------------------------------------------------- the decision and the silent model
@scenario(F4, "A wrong decision does not cost a render")
def test_wrong_decision():
    pass


@scenario(F4, "The vision model does not answer")
def test_silent_model():
    pass


@given("Hermes left an uncertain caption word unconfirmed")
def uncertain(c, job):
    c["job"] = job


@when("the worker checks the decision before the render")
def checks(c):
    c["log"], _ = decision.run(c["job"], c["mp"], [["nema u hrvatskom rječniku: crjeva"], []])


@then("the job goes back to Hermes without rendering")
def back(c):
    assert c["log"][0].startswith("hermes") and c["log"].index("render") == 1


@given("the vision model returns no valid answer three times")
def silent(c, job):
    c["job"], c["con"] = job, db.connect(c["tmp"])
    db.set_state(c["con"], "J1", "render")
    (job / "out.mp4").write_bytes(b"v")
    c["mp"].setattr(gate, "check", lambda *a: (_ for _ in ()).throw(vision.NoAnswer("HTTP 503")))
    send.submit(job, c["con"])


@then("the job waits and the gate asks again 10 minutes later")
def waits(c):
    row = db.get_job(c["con"], "J1")
    wait = dt.datetime.fromisoformat(row["next_try_at"]) - dt.datetime.now(dt.timezone.utc)
    assert row["state"] == "gate" and dt.timedelta(minutes=9) < wait <= dt.timedelta(minutes=10)


@then("Hermes' second chance is not used up")
def second_chance(c):
    c["mp"].setattr(gate, "check", lambda *a: ["tekst preko lica"])
    stages.advance(c["job"], c["con"])
    assert db.get_job(c["con"], "J1")["state"] == "needs_fix"


# ---------------------------------------------------------------- her laptop and a cut
@scenario(F13, "Old raw clips leave her laptop by themselves")
def test_raw_clips():
    pass


@scenario(F13, "A sentence she cuts goes without Hermes")
def test_cut():
    pass


@given("the server confirmed her clips and she took the finished video 30 days ago")
def took(c):
    (c["tmp"] / "app").mkdir()
    c["old"], c["new"] = laptop.sent(c["tmp"], "P1"), laptop.sent(c["tmp"], "P2")
    raw.taken(c["tmp"] / "app", "P1", dt.date.today() - dt.timedelta(days=30))
    raw.clean(c["tmp"] / "videos", c["tmp"] / "app")


@then(parsers.parse("the raw clips in {folder} are deleted"))
def deleted(c, folder):
    assert laptop.left(c["old"]) == ["tekst.docx", "vlastiti.MP4"]


@then("clips of a video she has not taken yet stay, and so do her texts and finished videos")
def stay(c):
    assert len(laptop.left(c["new"])) == 4


@given('a finished video in "Moji videi"')
def finished_video(c, job):
    words = [{"w": w, "s": i * .5, "e": i * .5 + .4} for i, w in enumerate("Ovo je dobro. Ovo nije dobro. Hvala vam puno na pažnji.".split())]
    (job / "config.json").write_text(json.dumps({"title": "A", "start": 0, "end": 9}))
    (job / "work" / "captions.json").write_text(json.dumps(words))
    (job / "work" / "plan.json").write_text(json.dumps({"duration": 9, "segments": [{"src_s": 0, "src_e": 9, "out_s": 0, "out_e": 9}]}))
    (job / "out.mp4").write_bytes(b"v")
    versions.save(job, "prva montaža")
    c["job"], c["con"] = job, db.connect(c["tmp"])
    db.set_state(c["con"], "J1", "done")


@when('she pauses on a sentence and presses "Izreži ovu rečenicu"')
def cuts(c):
    c["r"] = changes.submit(c["job"], c["con"], 1, [{"kind": "cut", "words": [3, 5]}])


@then("code takes that sentence out of the picture, the sound and the captions")
def by_code(c):
    cfg = json.loads((c["job"] / "config.json").read_text())
    (a, b), = cfg["drop"]
    assert c["r"]["how"] == "code" and 1.4 <= a <= 1.5 and 2.9 <= b <= 3.0     # the editor side: test_drop_and_pieces.py


@then("the change is in the notebook of corrections")
def in_notebook(c):
    assert [x["text"] for x in corrections.load(c["tmp"])] == ['izreži: "Ovo nije dobro."']
