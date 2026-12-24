"""D26: a word that is not Croatian does not go out; a right word is asked about once and never again."""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "server"))
from pipeline import changes, corrections, gate, llm, words  # noqa: E402

needs_dictionary = pytest.mark.skipif(not words.available(), reason="hunspell hr_HR is not on this machine; the server has it")
# what Whisper really wrote in the fruit cake of 22 Dec 2026, and what she said
CAKE = "Svitno nasjeckamo oraš, dodamo šljve i groždjice, razliđih vrsta. Znaći, izmutimo jaja. Kolač se izpekao na horovu."
RIGHT = "Sitno nasjeckamo orahe, dodamo šljive i grožđice, različitih vrsta. Znači, izmutimo jaja. Kolač se ispekao."


@needs_dictionary
def test_the_dictionary_finds_what_whisper_misspelled_in_the_cake():
    bad = {w.lower() for w in words.unknown([CAKE], set())}
    assert {"svitno", "oraš", "šljve", "groždjice", "razliđih", "znaći", "izpekao", "horovu"} <= bad


@needs_dictionary
def test_right_words_names_and_words_of_her_trade_pass():
    assert words.unknown([RIGHT.replace("izmutimo", "umutimo"), "Ružica Čerkez, NutricentarZg", "PROBIOTICI, psilijuma, 200 kcal"], set()) == []
    assert words.unknown(["Edi jede"], {"edi"}) == []


@needs_dictionary
def test_the_gate_names_the_word_until_it_is_fixed_or_confirmed(tmp_path):
    job = tmp_path / "jobs" / "J"
    (job / "work").mkdir(parents=True)
    ws = [("Crjeva", 1.0, 1.5), ("vole", 1.5, 2.0), ("kiseli", 2.0, 2.5), ("kupus", 2.5, 3.0), ("svaki", 3.0, 3.5), ("dan.", 3.5, 7.0)]
    (job / "work" / "tr.json").write_text(json.dumps([{"words": [{"w": w, "s": s, "e": e, "p": .9} for w, s, e in ws]}]), encoding="utf-8")
    (job / "work" / "regions.json").write_text(json.dumps({"regions": [[1.0, 7.0]]}), encoding="utf-8")
    cfg = {"start": 0.5, "end": 8, "title": "PROBAVA", "subtitle": "Kiseli kupus"}
    dec = {"title": "PROBAVA", "subtitle": "Kiseli kupus"}

    def said(c, d):
        return [r for r in gate.check_decision(job, c, d, {}) if "rječniku" in r or "već jednom" in r]
    assert "Crjeva" in said(cfg, dec)[0]
    assert said({**cfg, "fixes": [{"from": ["Crjeva"], "to": ["Crijeva"]}]}, dec) == []
    assert said(cfg, {**dec, "checked_words": ["Crjeva"]}) == []
    assert said({**cfg, "drop": [[0.9, 1.55]]}, dec) == [], "a dropped word is not on the screen"
    words.learn(tmp_path, ["Crjeva"])
    assert said(cfg, dec) == [], "confirmed in a video she took home: never asked again"
    assert "PROBAAVA" in said({**cfg, "title": "PROBAAVA"}, dec)[0], "the title is read too"


def test_the_model_only_names_words_that_are_there_and_unconfirmed(monkeypatch):
    answer = {"words": [{"word": "lišće", "should_be": "sjemenke", "why": "u posudi su sjemenke"}, {"word": "nema", "should_be": "ima"},
                        {"word": "tamo", "should_be": "tamo"}, {"word": "zdjela", "should_be": "posuda"}]}
    monkeypatch.setattr(llm, "ask", lambda *a, **k: answer)
    assert [w["word"] for w in words.misheard("Vratimo lišće u zdjela tamo", {"zdjela"}, {})] == ["lišće"]


def test_a_caption_mom_corrected_is_known_in_the_next_video(tmp_path):
    job = tmp_path / "jobs" / "J"
    (job / "work").mkdir(parents=True)
    changes.learn(job, 1, [{"kind": "captions", "said": "Obseg crjeva je", "text": "Opseg crijeva je", "t": 3.0},
                           {"kind": "general", "text": "sporije molim"}, {"kind": "captions", "said": "crvena jabuka", "text": "zelena jabuka", "t": 4.0}])
    book = corrections.load(tmp_path)
    assert corrections.glossary(tmp_path) == {"obseg": "opseg", "crjeva": "crijeva"}
    assert len(book) == 4 and {c["from"] for c in book} == {"mama"}, "every change is in the notebook, a changed mind is no misheard word"
    corrections.close(tmp_path, book[0]["id"], "dropped", "krivo")
    assert "obseg" not in corrections.glossary(tmp_path)


def test_spellings_that_are_always_wrong_are_seen_without_a_dictionary():
    wrong = "potkožno podkožno izpekao obtužilo nadpisom razpada bezkrajno odkad"
    assert words.misspelt([wrong], set()) == ["podkožno", "izpekao", "obtužilo", "nadpisom", "razpada", "bezkrajno"]
    assert words.misspelt(["podtekst podkast odšteta predstava podsjetnik izuzetno obitelj natpis ispekao"], set()) == []
    assert words.misspelt(["predplanetni"], {"predplanetni"}) == [], "Hermes confirmed it"


FAT = {"title": "ZAŠTO SE BOJIMO MASTI", "subtitle": "Mozak se sastoji od 60 % masnoća", "series": "PROBAVA 1/4",
       "intro": {"tags": [{"text": "PROBAVA 1/4"}]}, "notes": [{"t": 1, "text": "150 g\\Npirovog brašna"}],
       "graphics": [{"kind": "number", "t": 3, "big": "60", "unit": "%", "text": "masnoća u mozgu"},
                    {"kind": "list", "items": [{"t": 4, "text": "spolne hormone", "icon": "dot"}]},
                    {"kind": "compare", "sign": "=", "left": {"t": 5, "big": "37 g", "text": "čipsa"}, "right": {"t": 6, "big": "230 g", "text": "krumpira"}}]}


def test_the_model_reads_title_boxes_and_cards_beside_what_she_says(monkeypatch):
    lines = gate.lone_texts(FAT)
    assert lines == ["ZAŠTO SE BOJIMO MASTI", "Mozak se sastoji od 60 % masnoća", "150 g pirovog brašna", "60 % masnoća u mozgu",
                     "spolne hormone", "37 g čipsa", "230 g krumpira"], "the series label is written by code"
    asked = []
    answer = {"texts": [{"text": "mozak se sastoji od 60 % masnoća", "should_be": "60 % suhe tvari mozga je mast", "why": "kad maknemo vodu"},
                        {"text": "spolne hormone", "should_be": "spolni hormoni"}, {"text": "nije na slici", "should_be": "x"},
                        {"text": "37 g čipsa", "should_be": "37 g čipsa"}]}
    monkeypatch.setattr(llm, "ask", lambda p, *a, **k: asked.append(p) or answer)
    got = words.screen("Naš mozak, kad maknemo vodu, sastoji se od 60 % masnoća.", lines, {})
    assert [(g["text"], g["should_be"]) for g in got] == [("Mozak se sastoji od 60 % masnoća", "60 % suhe tvari mozga je mast"),
                                                          ("spolne hormone", "spolni hormoni")]
    assert "kad maknemo vodu, sastoji" in asked[0] and "150 g pirovog brašna" in asked[0]


def test_her_words_are_only_a_hint_for_a_second_hearing(tmp_path, monkeypatch):
    from pipeline import stages
    monkeypatch.setenv("MAMA_ENV", str(tmp_path / "no.env"))
    job = tmp_path / "jobs" / "J"
    (job / "package").mkdir(parents=True)
    (job / "work").mkdir()
    (job / "package" / "manifest.json").write_text(json.dumps({"kind": "single", "scripts": ["150 g pirovog brašna"], "clips": []}), encoding="utf-8")
    first, second = stages.glossary(job).read_text(encoding="utf-8").splitlines()
    assert first.startswith("Inzulinska rezistencija") and "pirovog" not in first and second == "pirovog, brašna"
