"""Block 2.5, D26: one package becomes N videos, and nothing is guessed."""
import datetime as dt
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "server"))
sys.path.insert(0, str(ROOT / "client"))
from mama_uploader import finished  # noqa: E402
from pipeline import db, gate, llm, retention, series, stages  # noqa: E402

SAID = ["Crijeva imaju svoj živčani sustav i zato ih zovemo drugi mozak.",
        "Bakterije u debelom crijevu proizvode vitamine i masne kiseline kratkog lanca.",
        "Nadutost poslije ručka najčešće dolazi od prebrzog jedenja i gaziranih pića.",
        "Fermentirana hrana poput kiselog kupusa vraća ravnotežu mikrobiote."]


def package(tmp_path, clips=SAID, parts=4, **m):
    job = tmp_path / "jobs" / "PKG"
    (job / "package").mkdir(parents=True)
    (job / "work").mkdir()
    names, words, at = [], [], 0.0
    for i, text in enumerate(clips, 1):
        n = f"DJI_{i:04d}_D.MP4"
        (job / "package" / n).write_bytes(b"clip%d" % i)
        ws = text.split()
        words += [{"w": w, "s": at + 1 + k * .4, "e": at + 1.3 + k * .4, "p": .9} for k, w in enumerate(ws)]
        end = at + 3 + len(ws) * .4
        names.append({"n": i, "name": n, "s": at, "e": end})
        at = end
    man = {"package_id": "PKG", "device": "mama-laptop", "kind": "series", "name": "Probava", "parts": parts, "scripts": [""], "scripts_combined": True,
           "clips": [{"name": c["name"], "size": 5, "sha256": "0" * 64, "recorded_at": "2026-12-24T10:00:00"} for c in names], **m}
    (job / "package" / "manifest.json").write_text(json.dumps(man), encoding="utf-8")
    (job / "work" / "clips.json").write_text(json.dumps(names), encoding="utf-8")
    (job / "work" / "tr.json").write_text(json.dumps([{"text": "", "words": words}]), encoding="utf-8")
    con = db.connect(tmp_path)
    con.execute("INSERT INTO packages(id, device, manifest_json, received_at) VALUES('PKG','mama-laptop',?,?)", (json.dumps(man), db.now()))
    db.add_job(con, "PKG", "auto")
    return job, con


@pytest.fixture(autouse=True)
def no_model(monkeypatch, tmp_path):
    monkeypatch.setenv("MAMA_ENV", str(tmp_path / "no.env"))
    monkeypatch.setattr(llm, "ask", lambda *a, **k: (_ for _ in ()).throw(llm.ModelUnavailable("nije spojen")))


def ready(job):
    for f in ("src.mp4", "work/sheet_start.png"):
        (job / f).write_bytes(b"x")


def test_four_clips_about_four_things_are_four_parts(tmp_path):
    job, con = package(tmp_path)
    ready(job)
    assert stages.next_stage(job) == "split"
    stages.advance(job, con)
    assert db.get_job(con, "PKG")["state"] == "parts"
    kids = series.children(con, "PKG")
    assert [k["id"] for k in kids] == ["PKG-1", "PKG-2", "PKG-3", "PKG-4"] and {k["state"] for k in kids} == {"received"} and kids[0]["mode"] == "auto"
    m = json.loads((job.parent / "PKG-3" / "package" / "manifest.json").read_text(encoding="utf-8"))
    assert m["part"] == 3 and [c["name"] for c in m["clips"]] == ["DJI_0003_D.MP4"] and series.label(m) == "PROBAVA 3/4"
    assert (job.parent / "PKG-3" / "package" / "DJI_0003_D.MP4").read_bytes() == b"clip3"
    assert stages.next_stage(job.parent / "PKG-3") == "prepare", "a part goes the way of every video"


def test_each_clip_goes_to_the_text_it_says_also_in_another_order(tmp_path):
    texts = [SAID[2], SAID[0], SAID[3], SAID[1]]
    job, _ = package(tmp_path, scripts=texts, scripts_combined=False)
    plan = series.decide(job, {})
    assert plan["how"] == "texts" and plan["parts"] == [[3], [1], [4], [2]] and plan["texts"] == texts


def test_one_text_with_headings_is_cut_at_them(tmp_path):
    text = "Dio 1\n" + SAID[0] + "\n\nDio 2: " + SAID[1] + "\n\n3. dio\n" + SAID[2] + "\n\nČETVRTI DIO\n" + SAID[3]
    assert series.by_headings(text, 4) == SAID
    assert series.by_headings(text, 3) is None
    job, _ = package(tmp_path, scripts=[text])
    assert series.decide(job, {})["parts"] == [[1], [2], [3], [4]]


def test_two_takes_of_the_same_part_are_never_counted_as_two_parts(tmp_path):
    job, con = package(tmp_path, clips=[SAID[0], SAID[0] + " Zanimljivo.", SAID[2], SAID[3]])
    ready(job)
    stages.advance(job, con)
    row = db.get_job(con, "PKG")
    assert row["state"] == "held" and "snimka 2" in row["hold_reason"] and "mamactl split" in row["hold_reason"]
    assert not series.children(con, "PKG")


def test_the_model_decides_what_code_cannot_and_its_answer_is_checked(tmp_path, monkeypatch):
    job, _ = package(tmp_path, clips=SAID + ["Još nešto o kiselom kupusu i jogurtu za kraj."])
    asked = []

    def ask(prompt, env, valid=lambda d: True, **k):
        asked.append(prompt)
        for bad in ({"parts": [[1], [2], [3]]}, {"parts": [[1], [1], [3], [4]]}, {"parts": [[1], [2], [3], [4]], "left_out": []}):
            with pytest.raises(ValueError):
                valid(bad)
        d = {"parts": [[1], [2], [3], [4, 5]], "left_out": [], "problem": ""}
        valid(d)
        return d

    monkeypatch.setattr(llm, "ask", ask)
    plan = series.decide(job, {})
    assert plan["parts"][3] == [4, 5] and "1. Crijeva imaju" in asked[0]


def test_one_long_take_is_divided_by_sentences(tmp_path, monkeypatch):
    job, con = package(tmp_path, clips=[" ".join(SAID)], parts=2)
    monkeypatch.setattr(llm, "ask", lambda *a, **k: {"parts": [[1, 2], [3, 4]], "left_out": [], "problem": ""})
    cut = []
    monkeypatch.setattr(series, "_cut_take", lambda j, dest, sent, nums: (cut.append(nums), dest.write_bytes(b"v"), {"name": dest.name, "size": 1, "sha256": "", "recorded_at": ""})[2])
    plan = series.decide(job, {})
    assert plan["unit"] == "sentence"
    series.make_parts(job, con, plan)
    assert cut == [[1, 2], [3, 4]] and (tmp_path / "jobs" / "PKG-2" / "package" / "dio_2.mp4").exists()


def test_by_hand_and_twice(tmp_path):
    job, con = package(tmp_path, clips=SAID + ["Ma dobro."])
    with pytest.raises(series.CannotSplit):
        series.by_hand(job, "1 2 3")
    plan = series.by_hand(job, "1 2 3 4")
    assert series.make_parts(job, con, plan) == series.make_parts(job, con, plan)
    assert len(series.children(con, "PKG")) == 4
    last = json.loads((job.parent / "PKG-4" / "package" / "manifest.json").read_text(encoding="utf-8"))
    assert [c["name"] for c in last["clips"]] == ["DJI_0004_D.MP4", "DJI_0005_D.MP4"], "a clip without a topic stays with the one before it"


def test_the_label_is_written_by_code_once(tmp_path):
    job, con = package(tmp_path)
    series.make_parts(job, con, series.decide(job, {}))
    part = job.parent / "PKG-2"
    (part / "config.json").write_text(json.dumps({"title": "A", "intro": {"y": 1000, "tags": [{"text": "PROBAVA 2/4"}, {"text": "37 g"}]}}), encoding="utf-8")
    assert series.put_label(part) and not series.put_label(part)
    c = json.loads((part / "config.json").read_text(encoding="utf-8"))
    assert c["series"] == "PROBAVA 2/4" and [t["text"] for t in c["intro"]["tags"]] == ["37 g", "PROBAVA 2/4"] and c["intro"]["tags"][1]["y"] == 890
    assert gate.subject(part, {"title": "A"}) == "Serijal Probava: dio 2 od 4 je gotov"


def test_all_parts_land_in_one_folder_on_her_laptop(tmp_path):
    day = dt.date(2026, 12, 24)
    v = [{"id": f"PKG-{k}", "kind": "series", "name": "Probava", "part": [k, 4], "title": "DRUGI MOZAK"} for k in (1, 2)]
    a, b = (finished.folder_for(tmp_path / "v", tmp_path, x, day) for x in v)
    assert a == b and a.name == "2026-12-24 Serijal Probava" and finished.file_name(v[1], 1) == "2 od 4 Drugi mozak.mp4"


def test_the_clips_of_the_package_go_a_week_after_it_was_divided(tmp_path):
    """The parts hold their own copies; before 25 Dec one part that was held kept 1.4 GB of the package for ever."""
    job, con = package(tmp_path)
    ready(job)
    stages.advance(job, con)
    at = lambda days: dt.datetime.now(dt.timezone.utc) + dt.timedelta(days=days)
    db.set_state(con, "PKG-1", "held")
    assert not [r for r in retention.run(tmp_path, con, now=at(6)) if r["job"] == "PKG"]
    retention.run(tmp_path, con, apply=True, now=at(8))
    assert not list((job / "package").glob("*.MP4")) and not (job / "src.mp4").exists()
    assert list((tmp_path / "jobs" / "PKG-1" / "package").glob("*.MP4")), "the part still has its clip"
