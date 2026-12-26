"""E46 to E49: what stands on the screen is what she says, her sentences are neither cut nor sped up, and the video ends when she has
finished. On 26 Dec 2026 Jure watched the fruit cake and saw all three go wrong: "suhe sastojke pomiješamo" for "pomiješamo suhe sastojke",
a sentence played five times too fast, and a tasting that was recorded and not shown. Every check had passed: they had measured when the
words come, not whether they are hers. Numbers from her recordings, no picture and no sound of them."""
import importlib.util
import json
import os
import subprocess
import sys
import time
from pathlib import Path

import pytest

np = pytest.importorskip("numpy")
ROOT = Path(__file__).resolve().parents[2]
EDITOR = ROOT / "server" / "editor"
sys.path.insert(0, str(EDITOR))
sys.path.insert(0, str(ROOT / "server"))
import word_times as wt  # noqa: E402

LETTERS = {" ": 0, "[PAD]": 1, "[UNK]": 2, **{c: 3 + i for i, c in enumerate("abcdefghijklmnopqrstuvwxyzćčđšž0123456789")}}


@pytest.fixture
def mv(tmp_path, monkeypatch):
    spec = importlib.util.spec_from_file_location("mama_video_e46", EDITOR / "mama_video.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    monkeypatch.chdir(tmp_path)
    (tmp_path / "work").mkdir()
    monkeypatch.setitem(wt._loaded, "m", None), monkeypatch.setitem(wt._loaded, "v", LETTERS)
    return mod


@pytest.fixture(autouse=True)
def letters(monkeypatch):
    monkeypatch.setitem(wt._loaded, "v", LETTERS)


def sound(said, seconds):
    """What the model hears when these words are said: (word, second), 60 ms for a letter. Everything else is silence."""
    p = np.full((int(seconds / wt.STEP), len(LETTERS)), -9.0, np.float32)
    p[:, 1] = -0.01
    for word, at in said:
        for i, c in enumerate(word):
            k = int(round((at + 0.06 * i) / wt.STEP))
            p[k:k + 2] = -9.0
            p[k:k + 2, LETTERS[c]] = -0.02
    return p


def at(words):
    """[(word, second), ...] as captions on her voice: [[word, start, end], ...]."""
    return [[w, s - wt.LATE, s + 0.06 * len(w) + 0.03] for w, s in words]


CAKE = [("pomiješamo", 1.9), ("suhe", 2.6), ("sastojke", 2.95), ("pirovo", 3.75), ("brašno", 4.2)]


# ---------------------------------------------------------------- how well words fit her voice
def test_the_right_words_fit_better_than_the_same_words_in_another_order():
    L = sound(CAKE, 7)
    right, wrong = wt.fit_words(L, "Pomiješamo suhe sastojke. Pirovo brašno,".split()), wt.fit_words(L, "Suhe sastojke pomiješamo, pirovo brašno,".split())
    assert right > wrong + 100
    assert wt.fit_words(L, "suhe sastojke pirovo brašno".split()) < right - 50, "a word that is missing costs too"


def test_numbers_and_units_fit_as_she_says_them():
    for heard in ("na 200 stupnjeva celzijusa", "na dvjesto stupnjeva celzijusa", "na dvjesto stupnjeva"):
        words, t = [], 1.0
        for w in heard.split():
            words.append((w, t)); t += 0.06 * len(w) + 0.1
        L = sound(words, 5)
        assert wt.fit_words(L, ["na", "200", "°C"]) > wt.fit(L, heard) - 90, heard
    L = sound([("šezdeset", 1.0), ("posto", 1.7), ("masnoća", 2.2)], 4)
    assert wt.fit_words(L, ["60", "%", "masnoća."]) > wt.fit_words(L, ["60", "masnoća."]) + 20


def test_a_caption_that_is_not_what_is_heard_is_found_and_good_ones_are_left_alone():
    L = sound(CAKE + [("šećer", 9.0), ("od", 9.5), ("datulja", 9.7)], 14)
    good = at(CAKE + [("šećer", 9.0), ("od", 9.5), ("datulja", 9.7)])
    assert wt.differs(L, good) == []
    wrong = at([("suhe", 2.6), ("sastojke", 2.95), ("pomiješamo", 3.5), ("pirovo", 3.75), ("brašno", 4.2), ("šećer", 9.0), ("od", 9.5), ("datulja", 9.7)])
    assert any(i <= 2 < j for i, j, _, _ in wt.differs(L, wrong))
    i, j, a, b = wt.differs(L, good[3:])[0]                             # Whisper left out the first three words, and she is heard there
    assert i == j == 0 and 1.8 < a < 2.0 and 3.3 < b < 3.7


def test_one_wrong_word_does_not_drown_in_a_long_sentence():
    said = [(w, 1.0 + 0.55 * k) for k, w in enumerate("ovo je jedan jako dugi govor bez ikakve pauze u kojem ona nabraja sve što ide".split())]
    shown = at(said)
    shown[12][0] = "makadamija"
    (i, j, _, _), = wt.differs(sound(said, 12), shown)
    assert i <= 12 < j and j - i <= 4


def test_words_that_run_together_in_what_it_hears_are_the_same_words():
    L = sound([("pirovobrašno", 1.0), ("idemo", 3.0), ("na", 3.4)], 6)
    assert wt.fit_words(L, ["Pirovo", "brašno.", "Idemo", "na"]) > wt.fit(L, "pirovobrašno idemo na") - 1
    assert wt.fit_words(L, ["Pirovo", "brašno.", "Idemo"]) < wt.fit_words(L, ["Pirovo", "brašno.", "Idemo", "na"]) - 10


def test_a_mixer_is_no_speech():
    L = sound([("a", 1.0), ("o", 2.0), ("a", 3.1)], 5)
    assert wt.spoken(L) == [] and len(wt.spoken(sound([("dako", 2.0)], 5))) == 1


# ---------------------------------------------------------------- E46: heard once more
LOUD = [[0.0, 99.0]]            # work/regions.json: something is heard the whole time


def transcript(words, p=0.9):
    return [{"text": "", "words": [{"w": w, "s": s, "e": e, "p": p} for w, s, e in words]}]


def test_a_place_the_transcript_has_wrong_is_heard_again_with_what_is_said_around_it(mv, monkeypatch, capsys):
    """Whisper wrote "suhe sastojke" and "Pogledajte na naš kanal" there, and Hermes had to guess the rest."""
    L = sound(CAKE + [("pirova", 7.0), ("krupica", 7.4), ("šećer", 13.0), ("od", 13.4), ("datulja", 13.6)], 20)
    monkeypatch.setattr(mv, "heard", lambda src: L)
    first = transcript([("suhe", 2.6, 2.85), ("sastojke", 2.95, 3.5), ("pratite", 7.0, 7.4), ("kanal", 7.4, 7.9), ("šećer", 12.95, 13.3), ("od", 13.35, 13.5), ("datulja.", 13.55, 14.1)])
    asked = []

    def hear(a, b, hint="her words"):
        asked.append((a, b, hint))
        if hint: return []
        words = [("Pomiješamo", 1.7), ("suhe", 2.4), ("sastojke.", 2.8), ("Pirovo", 3.6), ("brašno,", 4.0), ("pirova", 6.9), ("krupica.", 7.3), ("Šećer", 12.8), ("od", 13.3), ("datulja.", 13.5)]
        return [{"w": w, "s": s, "e": s + 0.4, "p": 0.8} for w, s in words if a <= s < b]
    out = [w["w"] for seg in mv.listen_again("src.mp4", first, hear, LOUD) for w in seg["words"]]
    assert " ".join(out) == "Pomiješamo suhe sastojke. Pirovo brašno, pirova krupica. šećer od datulja."
    assert all(b - a >= 11 for a, b, _ in asked), "a short window makes Whisper invent"
    assert "pratite" in capsys.readouterr().out, "the log says what was put right"


def test_what_fits_worse_changes_nothing_and_a_broken_hearing_loses_no_word(mv, monkeypatch):
    L = sound([("probamo", 2.0), ("malo", 2.6), ("dako", 9.0)], 14)
    monkeypatch.setattr(mv, "heard", lambda src: L)
    first = transcript([("Probamo", 1.95, 2.4), ("malo.", 2.55, 2.9)])
    worse = lambda a, b, hint="x": [{"w": w, "s": 8.9 + k, "e": 9.4 + k, "p": 0.3} for k, w in enumerate(["Zaukatite", "stvarno", "svi."])]
    invents = lambda a, b, hint="x": [{"w": w, "s": 8.8 + k * 0.2, "e": 9.0 + k * 0.2, "p": 0.9} for k, w in enumerate("Hvala što pratite kanal.".split())]

    def breaks(a, b, hint="x"): raise RuntimeError("no memory")
    for hear in (worse, invents, breaks):
        assert [w["w"] for seg in mv.listen_again("src.mp4", first, hear, LOUD) for w in seg["words"]] == ["Probamo", "malo."]
    monkeypatch.setattr(mv, "heard", lambda src: None)                    # without the second model everything is as it was
    assert mv.listen_again("src.mp4", first, breaks, LOUD) is first


def test_the_same_words_twice_are_sure_and_of_the_rest_hermes_reads_all_that_was_heard(mv, monkeypatch, tmp_path):
    """"Izmutimo ponovno" over the noise of a bowl: two hearings agree, the second model has only the first word."""
    from pipeline import stages
    monkeypatch.setattr(mv, "heard", lambda src: sound([("izmutimo", 2.0), ("dodajemo", 10.0), ("suho", 10.6), ("voće", 11.0), ("narezati", 20.0), ("i", 21.5)], 30))
    first = transcript([("Izmutimo", 1.95, 2.5), ("ponovno.", 2.55, 3.1), ("Dodajemo", 9.95, 10.5), ("suho", 10.55, 10.8), ("voće.", 10.95, 11.3), ("narezati", 19.95, 20.5),
                        ("i", 21.45, 21.55), ("oraškovi.", 21.7, 22.3)])
    calls = []

    def hear(a, b, hint="her text"):
        calls.append((round(a), hint))
        words = [("Izmutimo", 2.0), ("ponovno.", 2.6)] if a < 10 else [("narezati", 20.0), ("i", 21.5), ("oraške." if hint else "oraš.", 21.8)]
        return [{"w": w, "s": s, "e": s + 0.5, "p": 0.7} for w, s in words if a <= s < b]
    out = mv.timed("src.mp4", mv.listen_again("src.mp4", first, hear, LOUD))
    p = {w["w"]: w["p"] for seg in out for w in seg["words"]}
    assert p["ponovno."] == 0.9 and p["oraškovi."] < 0.1, "nothing is replaced by what is just as unclear"
    row, = json.loads(Path("work/second.json").read_text(encoding="utf-8"))
    assert row["whisper"].endswith("oraškovi.") and {"i oraš.", "i oraške."} <= {t.split("narezati ")[-1] for t in row["again"]}
    assert 'heard again as "' in "\n".join(stages._second_opinion(tmp_path))
    assert [h for a, h in calls if a < 10] == [None], "it was clear at once: not heard three times"


def test_a_quiet_word_the_second_model_does_not_hear_is_not_thrown_away(mv, monkeypatch, tmp_path):
    """"njih ćemo još malo narezati, i oraščiće": the last word is said away from the camera. A hearing without it fits the second model
    better, and in the first version of E46 it was gone, without a word to Hermes. Where nothing is heard at all it may go."""
    from pipeline import stages
    monkeypatch.setattr(mv, "heard", lambda src: sound([("još", 1.0), ("malo", 1.4), ("narezati", 2.0)], 9))
    first = [("još", 0.95, 1.3), ("malo", 1.35, 1.7), ("narezati", 1.95, 2.6), ("i", 3.0, 3.1), ("oraškovi.", 3.3, 4.2)]
    hear = lambda a, b, hint="x": [{"w": w, "s": s, "e": s + 0.4, "p": 0.8} for w, s in (("Još", 1.0), ("malo", 1.4), ("narezati.", 2.0))]
    words = lambda reg: [w["w"].lower() for seg in mv.timed("src.mp4", mv.listen_again("src.mp4", transcript(first), hear, reg)) for w in seg["words"]]
    assert words([[0.9, 4.3]]) == ["još", "malo", "narezati", "i", "oraškovi."]
    row, = json.loads(Path("work/second.json").read_text(encoding="utf-8"))
    assert "oraškovi." in row["whisper"] and row["again"] == [""]
    assert 'heard again as "(nothing)"' in "\n".join(stages._second_opinion(tmp_path))
    assert words([[0.9, 2.7]]) == ["još", "malo", "narezati"]


def test_a_place_no_hearing_explains_is_shown_too(mv, monkeypatch):
    """"ovako" over "evo ovako": every word is found there, but something more is heard, and three hearings bring something else."""
    monkeypatch.setattr(mv, "heard", lambda src: sound([("probamo", 2.0), ("nešto", 2.7), ("drugo", 3.2), ("malo", 3.8)], 9))
    hear = lambda a, b, hint="x": [{"w": w, "s": s, "e": s + 0.4, "p": 0.4} for w, s in (("Prodajemo", 2.0), ("nove", 2.7), ("krušne", 3.2), ("mrvice.", 3.8))]
    mv.timed("src.mp4", mv.listen_again("src.mp4", transcript([("Probamo", 1.95, 2.4), ("malo.", 3.75, 4.1)]), hear, LOUD))
    rows = json.loads(Path("work/second.json").read_text(encoding="utf-8"))
    assert any("nešto" in x["second"] and "Prodajemo nove krušne mrvice." in " ".join(x["again"]) for x in rows)


def test_speech_nobody_understood_is_shown_to_hermes(mv, monkeypatch, tmp_path):
    from pipeline import stages
    monkeypatch.setattr(mv, "heard", lambda src: sound([("probamo", 2.0), ("malo", 2.6), ("dako", 9.0)], 14))
    mv.timed("src.mp4", transcript([("Probamo", 1.9, 2.4), ("malo.", 2.5, 2.9)]))
    assert [(x["whisper"], x["second"]) for x in json.loads(Path("work/second.json").read_text(encoding="utf-8"))] == [("", "dako")]
    assert 'transcript "(no words)", second model "dako"' in "\n".join(stages._second_opinion(tmp_path))


# ---------------------------------------------------------------- E47: the captions
SAID = [("Pomiješamo", 1.9), ("suhe", 2.6), ("sastojke.", 2.95), ("Pirovo", 3.75), ("brašno,", 4.2), ("u", 6.0), ("modu", 6.2), ("za", 6.6), ("pečenje.", 6.8)]


def misquoted(mv, shown):
    L = sound([(wt.letters_of(w), s) for w, s in SAID], 9)
    return [(x, y) for _, _, x, y in mv.misquoted(L, at(SAID), at(shown))]


def test_a_word_in_the_wrong_place_is_not_what_she_says(mv):
    moved = [("Suhe", 2.6), ("sastojke", 2.95), ("pomiješamo,", 3.5), *SAID[3:]]
    (shown, said), = misquoted(mv, moved)
    assert shown.startswith("Suhe sastojke pomiješamo,") and said.startswith("Pomiješamo suhe sastojke.")


def test_a_missing_word_and_an_added_one_are_found(mv):
    assert misquoted(mv, SAID[1:]) == [("suhe", "Pomiješamo suhe")]
    (shown, said), = misquoted(mv, SAID[:5] + [("dobro", 5.2)] + SAID[5:])
    assert "dobro" in shown and "dobro" not in said


def test_her_word_in_good_croatian_is_still_her_word(mv):
    assert misquoted(mv, [*SAID[:6], ("modlu", 6.2), *SAID[7:]]) == []
    assert misquoted(mv, [(w.replace(".", ","), s) for w, s in SAID]) == []


def job(tmp_path, words, regions, duration=30.0, name="tr"):
    (tmp_path / "work" / f"{name}.json").write_text(json.dumps(transcript(words)), encoding="utf-8")
    (tmp_path / "work" / "regions.json").write_text(json.dumps({"threshold": -48, "noise_floor": -59, "regions": regions, "duration": duration}))


def test_words_the_transcript_divides_wrongly_may_be_written_right(mv):
    """Whisper wrote "nijemamo ruk", Hermes put it right, and the check called his "nije mamurluk" wrong (a talk of hers, 26 Dec 2026)."""
    L = sound([("možda", 1.0), ("nijemamoruk", 1.5), ("nego", 2.6)], 5)
    said = at([("Možda", 1.0), ("nijemamo", 1.5), ("ruk,", 2.0), ("nego", 2.6)])
    assert mv.misquoted(L, said, at([("Možda", 1.0), ("nije", 1.5), ("mamurluk,", 1.8), ("nego", 2.6)])) == []
    assert mv.misquoted(L, said, at([("Možda", 1.0), ("nije", 1.5), ("histamin,", 1.8), ("nego", 2.6)]))


def test_a_place_is_judged_on_its_own_and_not_across_a_pause(mv):
    """The quiet "i oraščiće" and ten seconds later "U modlu": the first has to be confirmed, the second is only better spelling."""
    L = sound([("narezati", 1.0), ("i", 1.8), ("u", 9.0), ("modu", 9.2), ("za", 9.6)], 12)
    said, end = at([("narezati,", 1.0), ("i", 1.8)]), at([("U", 9.0), ("modu", 9.2), ("za", 9.6)])
    shown = said + at([("oraščiće.", 2.0)]) + at([("U", 9.0), ("modlu", 9.2), ("za", 9.6)])
    (a, b, x, y), = mv.misquoted(L, said + end, shown)
    assert (x, y) == ("i oraščiće.", "i") and b < 4
    (_, _, x, y), = mv.misquoted(L, end, at([("Dobro", 4.0)]) + end)
    assert (x, y) == ("Dobro", "")


def test_plan_says_what_is_wrong_and_the_gate_asks_for_it(mv, monkeypatch, tmp_path, capsys):
    from pipeline import gate
    L = sound([(wt.letters_of(w), s) for w, s in SAID], 9)
    monkeypatch.setattr(mv, "heard", lambda src: L)
    job(tmp_path, at(SAID), [[1.8, 4.7], [5.9, 7.3]], 9.0)
    cfg = {"src": "src.mp4", "start": 0.5, "end": 8.5, "clean_regions": False,
           "fixes": [{"from": ["Pomiješamo", "suhe", "sastojke."], "to": ["Suhe", "sastojke", "pomiješamo,"]}, {"from": ["modu"], "to": ["modlu"]}]}
    found = mv.compare(mv.Edit(cfg))
    assert "NOT WHAT SHE SAYS at 0:0" in capsys.readouterr().out and len(found["text"]) == 1 and found["left_out"] == [] and found["end"] is None
    why, = gate.not_said(tmp_path, {})
    assert "piše \"Suhe sastojke pomiješamo," in why and "čuje se \"Pomiješamo suhe sastojke." in why
    assert gate.not_said(tmp_path, {"checked_words": ["pomiješamo", "suhe", "sastojke", "pirovo"]}) == [], "Hermes is sure: it is his word against the sound"
    assert mv.compare(mv.Edit({**cfg, "fixes": cfg["fixes"][1:]}))["text"] == []


def test_a_new_version_is_not_refused_for_what_was_in_the_first_one(tmp_path, monkeypatch):
    from pipeline import gate, versions
    (tmp_path / "work").mkdir()
    (tmp_path / "work" / "said.json").write_text(json.dumps({"text": [{"at": "0:19.8", "src": 19.5, "shown": "a b", "said": "b a"}], "left_out": [{"s": 1, "e": 2, "text": "x"}],
                                                             "end": {"now": 292.1, "should": 300.2}}))
    assert len(gate.not_said(tmp_path, {})) == 2 and len(gate.lost_sentences(tmp_path)) == 1
    monkeypatch.setattr(versions, "latest", lambda j: 1)
    assert gate.not_said(tmp_path, {}) == gate.lost_sentences(tmp_path) == []


def test_a_caption_nobody_says_is_found_in_the_finished_video(mv, monkeypatch, tmp_path):
    """"Dodajemo naše suho voće" stood there for half a second over an orange that was squeezed five times too fast."""
    from pipeline import gate
    said = [(w, 1.0 + k * 0.7) for k, w in enumerate("umutimo jaja dodamo kokosovog ulja promiješamo iscijedimo naranču brusnice marelice grožđice šljive".split())]
    L = sound(said, 14)
    monkeypatch.setattr(mv, "heard", lambda src: L)
    shown = at(said[:8]) + [["Dodajemo", 6.45, 6.5], ["naše", 6.5, 6.55], ["suho", 6.55, 6.6], ["voće:", 6.6, 6.65]] + at(said[8:])
    (tmp_path / "work" / "captions.json").write_text(json.dumps([{"w": w, "s": s, "e": e} for w, s, e in shown]))
    got = mv.captions_off({"out": "out.mp4"})
    assert len(got["silent"]) == 1 and "Dodajemo naše suho voće:" in got["silent"][0] and got["shown"] == 16 and 11 <= got["words"] <= 12
    (tmp_path / "work" / "sync.json").write_text(json.dumps({"offsets_ms": [0, 0, 0], "median_ms": 0, "captions": got}))
    why, = gate.sync_reasons(tmp_path)
    assert "Dodajemo naše suho voće:" in why


# ---------------------------------------------------------------- her sentences are all there
def test_a_sentence_that_is_in_no_piece_is_reported_and_one_of_two_takes_is_not(mv, tmp_path, capsys):
    from pipeline import gate
    first = [("Dobar", 1.0, 1.4), ("dan", 1.4, 1.8), ("svima.", 1.8, 2.3)]
    lost = [("Ovo", 5.0, 5.3), ("je", 5.3, 5.5), ("jako", 5.5, 5.9), ("važno.", 5.9, 6.5)]
    again = [("Dobar", 9.0, 9.4), ("dan", 9.4, 9.8), ("svima.", 9.8, 10.3), ("Kuhamo", 11.0, 11.5), ("kolač.", 11.5, 12.0)]
    job(tmp_path, first + lost + again, [[1.0, 2.3], [5.0, 6.5], [9.0, 12.0]], 14.0, "tr_src")
    job(tmp_path, [(w, s - 8.5, e - 8.5) for w, s, e in again], [[0.5, 3.5]], 5.0)
    (tmp_path / "work" / "assemble.json").write_text(json.dumps({"src": "asm/src.mov", "whole": [], "pieces": [{"s": 8.5, "e": 13.5, "speed": 1.0, "at": 0.0, "dur": 5.0}]}))
    cfg = {"src": "asm/src.mov", "start": 0.0, "end": 5.0, "clean_regions": False}
    assert [x["text"] for x in mv.compare(mv.Edit(cfg))["left_out"]] == ["Ovo je jako važno."]
    why, = gate.lost_sentences(tmp_path)
    assert "5.0 do 6.5" in why and "Ovo je jako važno." in why and "Ovo je jako važno." in gate.for_jure(tmp_path)
    # in one take: what is dropped on purpose is not lost, and a word nobody says never was
    (tmp_path / "work" / "assemble.json").unlink()
    words = transcript(first + lost + again[3:]) + transcript([("Zaukatite", 7.0, 7.4), ("svi.", 7.4, 7.8)], p=0.01)
    job(tmp_path, [], [[1.0, 2.3], [5.0, 6.5], [7.0, 7.8], [11.0, 12.0]], 14.0)
    (tmp_path / "work" / "tr.json").write_text(json.dumps(words), encoding="utf-8")
    plain = {"src": "src.mp4", "start": 0.5, "end": 13.0, "clean_regions": False}
    assert mv.compare(mv.Edit({**plain, "drop": [[4.8, 6.7]]}))["left_out"] == []
    assert [x["text"] for x in mv.compare(mv.Edit({**plain, "start": 4.8}))["left_out"]] == ["Dobar dan svima."]


def test_hermes_is_asked_once_about_a_lost_sentence_and_the_video_goes_on(tmp_path, monkeypatch):
    from pipeline import db, gate, send, stages
    monkeypatch.setenv("MAMA_ENV", str(tmp_path / "no.env")), monkeypatch.setenv("DATA_DIR", str(tmp_path))
    j = tmp_path / "jobs" / "J1"
    (j / "package").mkdir(parents=True), (j / "work").mkdir()
    (j / "package" / "manifest.json").write_text(json.dumps({"kind": "single", "clips": [], "scripts": []}))
    for f in ("src.mp4", "work/tr.json", "work/sheet_start.png", "work/candidates.png"): (j / f).write_bytes(b"[]")
    decide = lambda t: [(j / n).write_text(json.dumps({"title": t, "start": 0, "end": 9})) for n in ("decision.json", "config.json")]
    decide("a")
    con, log = db.connect(tmp_path), []
    db.set_state(con, "J1", "hermes")
    monkeypatch.setattr(gate, "check_decision", lambda *a: []), monkeypatch.setattr(gate, "doubts", lambda *a: [])
    looks = {"text": [], "left_out": [{"s": 5, "e": 6.5, "text": "Ovo je jako važno."}], "end": None}
    monkeypatch.setattr(stages, "run_editor", lambda job, cmd, *a, **k: log.append(cmd) or (job / "work" / "said.json").write_text(json.dumps(looks)) and "")
    monkeypatch.setattr(stages, "hermes", lambda job, c=None, **k: log.append("hermes " + str("važno" in (job / "task.md").read_text(encoding="utf-8"))) or decide("b"))
    monkeypatch.setattr(stages, "render", lambda job, c=None: log.append("render") or (job / "out.mp4").write_bytes(b"v") and os.utime(job / "out.mp4", (time.time() + 5,) * 2))
    monkeypatch.setattr(send, "submit", lambda *a, **k: log.append("gate"))
    stages.advance(j, con)
    assert log == ["compare", "hermes True", "compare", "render", "gate"], "compared again after he wrote a new config, and asked only once"


def test_the_comparison_belongs_to_the_config_as_it_is_now(tmp_path, monkeypatch):
    from pipeline import stages
    (tmp_path / "work").mkdir()
    (tmp_path / "config.json").write_text("{}"), (tmp_path / "work" / "said.json").write_text("{}")
    asked = []
    monkeypatch.setattr(stages, "run_editor", lambda job, *a, **k: asked.append(a[0]))
    os.utime(tmp_path / "config.json", (time.time() - 60,) * 2)
    stages.compared(tmp_path)
    assert asked == [], "`plan` wrote it for this config"
    os.utime(tmp_path / "config.json", (time.time() + 60,) * 2)
    stages.compared(tmp_path)
    assert asked == ["compare"] and not (tmp_path / "work" / "said.json").exists(), "what was found in another cut is not kept"

    def broken(*a, **k): raise RuntimeError("config")
    monkeypatch.setattr(stages, "run_editor", broken)
    stages.compared(tmp_path)


# ---------------------------------------------------------------- E49: her pace
def piece(s, e, speed=1.0, **k):
    return {"talk": [s, e], "insert": None, "speed": speed, "whole": speed != 1.0, "mute": False, **k}


def test_where_she_speaks_nothing_is_sped_up(mv, capsys):
    said = [{"w": w, "s": s, "e": s + 0.4, "p": 0.9} for w, s in [("Dodajemo", 126.55), ("naše", 127.0), ("suho", 127.35), ("voće.", 127.7)]]
    got = mv.spare_speech([piece(108.4, 111.6), piece(113.3, 128.3, 5.0), piece(128.3, 155.0)], said)
    assert [(p["talk"], p["speed"], p["whole"]) for p in got] == [([108.4, 111.6], 1.0, False), ([113.3, pytest.approx(126.25)], 5.0, True), ([pytest.approx(126.25), 128.3], 1.0, True),
                                                                  ([128.3, 155.0], 1.0, False)]
    assert "126.2" in capsys.readouterr().out
    assert mv.spare_speech([piece(113.3, 125.0, 5.0)], said) == [piece(113.3, 125.0, 5.0)]
    muted = piece(113.3, 128.3, 5.0, mute=True)
    assert mv.spare_speech([muted], said) == [muted], "somebody else talks there and Hermes took the sound away"


def test_no_scrap_of_a_second_is_left_beside_her_sentence(mv):
    said = [{"w": "Polako", "s": 11.0, "e": 11.5, "p": 0.9}, {"w": "miješamo.", "s": 14.0, "e": 14.6, "p": 0.9}]
    assert [p["talk"] for p in mv.spare_speech([piece(10.0, 16.0, 4.0)], said)] == [[10.0, 16.0]]


def test_assemble_plays_her_sentence_at_her_own_pace(mv, tmp_path):
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc=s=108x192:r=30:d=20", "-f", "lavfi", "-i", "sine=f=300:r=48000:d=20", "-shortest",
                    "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", "-c:a", "aac", "src.mp4"], check=True)
    job(tmp_path, [("Miješamo", 1.0, 1.5), ("dugo.", 1.5, 2.0), ("Dodajemo", 14.0, 14.5), ("voće.", 14.5, 15.0)], [[1.0, 2.0], [14.0, 15.0]], 20.0)
    mv.W, mv.H = 108, 192
    mv.assemble(".", "asm", [[0.5, 3.0], {"talk": [3.0, 19.0], "speed": 4}])
    d = json.loads(Path("work/assemble.json").read_text(encoding="utf-8"))
    assert [p["speed"] for p in d["pieces"]] == [1.0, 4.0, 1.0, 4.0]
    w = {x["w"]: x for x in json.loads(Path("work/tr.json").read_text(encoding="utf-8"))[0]["words"]}
    assert w["voće."]["e"] - w["Dodajemo"]["s"] == pytest.approx(1.0, abs=0.02)
    mv.assemble(".", "asm", [[0.5, 3.0], {"talk": [3.0, 19.0], "speed": 4}])
    assert json.loads(Path("work/assemble.json").read_text(encoding="utf-8")) == d, "again from the transcript of src.mp4, not from the one it wrote"


# ---------------------------------------------------------------- E48: she finishes
def test_the_reach_for_the_camera_is_the_last_big_movement(mv):
    """The movement in the last seconds of four of her recordings: the bite, an intro with a plate in her hands, two talks."""
    bite = [1.4, 1.1, 1.3, 1.2, 2.1, 2.4, 3.8, 7.9, 8.9, 7.2, 4.4, 2.6, 1.7, 1.7, 1.4, 1.5, 2.1, 3.0, 4.2, 4.0, 3.5, 2.3, 2.3, 2.7, 2.7, 2.2, 1.9, 3.2, 3.1, 3.0, 3.3, 3.3, 3.4, 3.9, 3.6,
            2.4, 2.3, 2.5, 1.9, 2.0, 2.1, 1.5, 2.6, 2.1, 1.4, 1.1, 1.0, 1.0, 1.0, 1.2, 1.2, 1.6, 2.2, 2.0, 1.9, 1.7, 1.9, 2.5, 3.6, 3.9, 3.9, 3.7, 3.5, 3.5, 2.8, 2.5, 2.3, 1.7, 1.5, 1.4, 1.1,
            1.5, 1.4, 1.0, 1.7, 1.8, 2.0, 2.1, 1.8, 2.0, 2.2, 1.5, 2.1, 2.9, 4.5, 6.3, 7.6, 8.7, 9.3, 9.5, 9.4, 9.1, 9.6, 10.1, 10.7, 11.5, 11.4]                     # from 13.0 s, she reaches at 21.4
    assert mv.reach(np.array(bite)) == pytest.approx(83.5, abs=1.5)
    plate = [2.0, 1.3, 1.6, 1.9, 1.7, 1.6, 2.3, 3.3, 3.1, 3.6, 2.1, 2.6, 2.5, 1.4, 1.6, 2.3, 1.9, 1.2, 1.2, 1.7, 1.1, 1.0, 1.1, 1.2, 1.7, 1.0, 0.9, 0.9, 1.6, 1.4, 1.5, 1.1, 0.8, 0.8, 0.8, 0.7,
             0.6, 0.8, 1.2, 1.2, 1.7, 3.2, 4.8, 6.8, 8.3, 9.6, 10.2, 10.7, 9.7, 9.4, 9.6, 8.9, 7.1, 3.6, 3.9, 3.2, 1.9, 2.3, 1.7, 1.2, 1.4, 1.1, 1.2, 1.5, 1.8, 2.2, 2.9, 2.6, 2.2, 1.8]
    assert mv.reach(np.array(plate)) == pytest.approx(41, abs=1.5), "not the calm second after it, when she already holds the phone"
    talk = [0.5] * 100 + [0.4, 0.4, 0.8, 1.8, 2.8, 3.1, 3.2, 2.5, 2.3, 2.3, 2.0, 2.0, 2.3, 2.8, 2.7, 2.5, 2.0, 1.5, 0.8]
    assert mv.reach(np.array(talk)) == pytest.approx(102.5, abs=1)
    assert mv.reach(np.array([0.4, 0.5, 0.6, 0.5] * 25)) is None and mv.reach(np.zeros(5)) is None, "she stopped it with the remote, or there is nothing to see"


def film(path, moves, seconds):
    """A calm picture in which a big box jumps about while `moves` last."""
    on = "+".join(f"between(t,{a},{b})" for a, b in moves) or "0"
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "lavfi", "-i", f"color=c=gray:s=108x192:r=30:d={seconds}", "-f", "lavfi", "-i",
                    f"color=c=white:s=40x40:r=30:d={seconds}", "-filter_complex", f"[0][1]overlay=x='if({on},mod(t*300,68),0)':y=60", "-c:v", "libx264", "-preset", "ultrafast", str(path)], check=True)


def test_the_tasting_belongs_to_the_video(mv, monkeypatch, tmp_path, capsys):
    """She says "Probamo malo", eats for seven seconds without a word, says how it is, and reaches for the camera."""
    from pipeline import gate, stages
    film("src.mp4", [(5.0, 6.0), (11.0, 12.8)], 13)
    monkeypatch.setattr(mv, "heard", lambda src: None)
    job(tmp_path, [("Probamo", 2.0, 2.5), ("malo.", 2.5, 3.0), ("Fino.", 9.0, 9.4)], [[2.0, 3.0], [9.0, 9.4]], 13.0)
    c, = mv.closing("src.mp4", list(np.arange(0, 13, 0.25)))
    assert c["face"] and c["reach"] == pytest.approx(11.0, abs=0.25) and c["end"] == pytest.approx(10.85, abs=0.25) and c["said"] == 9.4
    assert len(c["busy"]) == 1 and c["busy"][0] == [pytest.approx(5.0, abs=0.3), pytest.approx(6.0, abs=0.3)]
    told = "\n".join(stages._closing(tmp_path))
    assert f"ends at **{c['end']}**" in told and "without a word" in told
    plain = {"src": "src.mp4", "start": 1.0, "clean_regions": False}
    e = mv.Edit({**plain, "end": c["end"]})
    assert not any(b[0] - a[1] > 0.05 and a[1] < 6 and b[0] > 5 for a, b in zip(e.iv, e.iv[1:])), "the pause in which she eats is not cut"
    assert mv.compare(e)["end"] is None
    early = mv.compare(mv.Edit({**plain, "end": 4.2}))
    assert early["end"] == {"now": 4.2, "should": c["end"]} and "ENDS TOO EARLY" in capsys.readouterr().out
    why = [w for w in gate.not_said(tmp_path, {}) if "video staje na 4.2" in w]
    assert len(why) == 1 and str(c["end"]) in why[0]
    assert mv.compare(mv.Edit({**plain, "end": 9.8}))["end"] is None, "she only stands there for another second: a matter of taste"


def test_standing_still_after_her_last_word_is_not_dragged_out(mv, monkeypatch, tmp_path):
    film("src.mp4", [(14.0, 15.5)], 16)
    monkeypatch.setattr(mv, "heard", lambda src: None)
    job(tmp_path, [("Zapamtite", 2.0, 2.6), ("to.", 2.6, 3.0)], [[2.0, 3.0]], 16.0)
    (tmp_path / "work" / "clips.json").write_text(json.dumps([{"n": 1, "name": "a.mp4", "s": 0.0, "e": 16.0}]))
    c, = mv.closing("src.mp4", [])
    assert c["end"] == pytest.approx(3.0 + mv.STILL, abs=0.05) and c["busy"] == [] and not c["face"]
    assert mv.busy_at({"src": "src.mp4"}) == [] and mv.compare(mv.Edit({"src": "src.mp4", "start": 1.0, "end": 3.2, "clean_regions": False}))["end"] is None, \
        "a bowl filmed from above has no ending of hers"


def test_the_last_piece_of_a_put_together_video_ends_where_she_finishes(mv, tmp_path, monkeypatch):
    """Hermes' last piece was 279.1 to 292.1, and she finishes at 300.2."""
    monkeypatch.setattr(mv, "heard", lambda src: None)
    job(tmp_path, [("Probamo", 10.0, 10.5), ("malo.", 10.5, 11.0)], [[10.0, 11.0]], 13.0)
    job(tmp_path, [("Probamo", 289.3, 289.8), ("malo.", 289.8, 290.3)], [[10.0, 11.0]], 13.0, "tr_src")
    (tmp_path / "work" / "closing.json").write_text(json.dumps([{"s": 0.0, "e": 279.1, "said": 270.0, "reach": 278.0, "end": 277.9, "busy": [], "face": False},
                                                                {"s": 279.1, "e": 302.07, "said": 298.3, "reach": 300.4, "end": 300.2, "busy": [[292.6, 293.2]], "face": True}]))
    def edit(last):
        n = last - 279.1
        (tmp_path / "work" / "assemble.json").write_text(json.dumps({"src": "asm/src.mov", "whole": [], "pieces": [{"s": 279.1, "e": last, "speed": 1.0, "at": 0.0, "dur": n}]}))
        return mv.Edit({"src": "asm/src.mov", "start": 0.0, "end": n, "clean_regions": False})
    assert mv.ends_early(edit(292.1)) == (292.1, 300.2) and mv.ends_early(edit(300.2)) is None
    assert mv.busy_at({"src": "asm/src.mov"}) == [[pytest.approx(13.5, abs=0.01), pytest.approx(14.1, abs=0.01)]]
