"""What mom corrects arrives, and the captions of the fast new version stand on the cuts of the voice she hears.

A reviewer laid 65 corrections over three real videos (25 Dec 2026): until then two of three were lost without a word, because the
second of a caption and the second of its word in the transcript are not quite the same; and a correction that left out the full stop
moved the cuts of the captions, but not those of the voice and the picture the fast mix takes over."""
import json
import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "server" / "editor"))
mv = pytest.importorskip("mama_video")
from pipeline import changes, db, gate, review, send, stages, versions  # noqa: E402
from test_moji_videi import env, state  # noqa: E402,F401

WORDS = [("Pijte", 0.5, 0.9), ("vodu.", 1.0, 1.6), ("Prvo", 3.0, 3.4), ("jedna", 3.5, 3.8), ("čaša.", 3.9, 4.4),
         ("Onda", 7.0, 7.3), ("pijte", 7.4, 7.8), ("vodu.", 7.9, 8.5), ("I", 10.0, 10.1), ("tako.", 10.2, 10.8)]
REGIONS = [[0.5, 1.6], [3.0, 4.4], [7.0, 8.5], [10.0, 10.8]]


def video(tmp_path, monkeypatch, words=WORDS, made=None, **cfg):
    (tmp_path / "work").mkdir(exist_ok=True)
    (tmp_path / "work" / "tr.json").write_text(json.dumps([{"text": "", "words": [{"w": w, "s": s, "e": e, "p": 1} for w, s, e in words]}]), encoding="utf-8")
    (tmp_path / "work" / "regions.json").write_text(json.dumps({"regions": REGIONS}), encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    return mv.Edit({"src": "x", "start": 0.0, "end": 12.0, "clean_regions": False, **cfg}, made)


def said(e):
    return " ".join(w for w, _, _ in e.TW)


# ---------------------------------------------------------------- the right words, and only these
@pytest.mark.parametrize("near", [6.2, 7.0, 7.9])
def test_a_correction_finds_its_words_though_the_seconds_differ(tmp_path, monkeypatch, near):
    e = video(tmp_path, monkeypatch, fixes=[{"from": ["Onda", "pijte", "vodu."], "to": ["Zatim", "pijte", "vodu."], "near": near}])
    assert said(e) == "Pijte vodu. Prvo jedna čaša. Zatim pijte vodu. I tako."


def test_only_the_caption_she_paused_on_changes(tmp_path, monkeypatch):
    twice = [("Pijte", 0.5, 0.9), ("vodu.", 1.0, 1.6), ("Pijte", 7.0, 7.4), ("vodu.", 7.5, 8.1)]
    e = video(tmp_path, monkeypatch, twice, fixes=[{"from": ["Pijte", "vodu."], "to": ["Pijte", "čaj."], "near": 6.5}])
    assert said(e) == "Pijte vodu. Pijte čaj."
    shown = gate.apply_fixes([{"w": w, "s": s, "e": x, "p": 1} for w, s, x in twice], [{"from": ["Pijte", "vodu."], "to": ["Pijte", "čaj."], "near": 6.5}])
    assert [t["w"] for t in shown] == ["Pijte", "vodu.", "Pijte", "čaj."], "the gate reads the captions the same way"


def test_a_cough_that_was_cut_out_of_the_sentence_does_not_hide_it(tmp_path, monkeypatch):
    words = [("Prvo", 3.0, 3.4), ("hrm", 3.45, 3.7), ("jedna", 3.8, 4.0), ("čaša.", 4.1, 4.4), ("I", 10.0, 10.1), ("tako.", 10.2, 10.8)]
    e = video(tmp_path, monkeypatch, words, drop=[[3.42, 3.75]], fixes=[{"from": ["Prvo", "jedna", "čaša."], "to": ["Prvo", "dvije", "čaše."], "near": 3.0}])
    assert said(e) == "Prvo dvije čaše. I tako."


def test_words_that_stand_nowhere_are_reported_and_nothing_else_changes(tmp_path, monkeypatch, capsys):
    e = video(tmp_path, monkeypatch, fixes=[{"from": ["Nema", "ovoga."], "to": ["Ima."], "near": 3.0}])
    assert said(e) == " ".join(w for w, _, _ in WORDS) and "ispravak nije našao svoje riječi: Nema ovoga." in capsys.readouterr().out


# ---------------------------------------------------------------- the fast mix stands on its own cuts
def test_a_correction_never_moves_the_captions_off_the_voice_that_is_there(tmp_path, monkeypatch):
    first = video(tmp_path, monkeypatch)
    made = {"iv": first.iv, "zs": first.zs, "cuts": first.cuts}
    fix = [{"from": ["Prvo", "jedna", "čaša."], "to": ["Prvo", "jedna", "čaša"], "near": 3.0}]       # she left out the full stop
    alone = video(tmp_path, monkeypatch, fixes=fix)
    assert alone.iv != first.iv, "without a full stop the pause after it would be shorter"
    fast = video(tmp_path, monkeypatch, made=made, fixes=fix)
    assert fast.iv == first.iv and fast.DUR == first.DUR and said(fast) == "Pijte vodu. Prvo jedna čaša Onda pijte vodu. I tako."
    assert [round(s, 3) for _, s, _ in fast.TW] == [round(s, 3) for _, s, _ in first.TW]


def test_the_layers_are_taken_only_when_they_belong_to_this_cut(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path), (tmp_path / "work").mkdir(), (tmp_path / "src.mp4").write_bytes(b"x")
    cfg = {"src": "src.mp4", "start": 0.3, "end": 40.0, "title": "PRVI", "fixes": [], "voice_advance": 0.05}
    save = lambda c: (tmp_path / "work" / "layers.json").write_text(json.dumps({"of": mv.layers_of(c), "iv": [[0.3, 40.0]], "zs": [False], "cuts": 0}))
    save(cfg)
    assert mv.layers(cfg) is None, "the files themselves are not there"
    for f in ("voice.wav", "zoomed.mkv"): (tmp_path / "work" / f).write_bytes(b"x")
    assert mv.layers({**cfg, "title": "DRUGI", "music_lufs": -27.5, "fixes": [{"from": ["a"], "to": ["b"]}], "mix_only": True, "thumb_times": [1]})["iv"] == [[0.3, 40.0]]
    for other in ({"end": 39.0}, {"drop": [[3, 4]]}, {"voice_clean": "strong"}, {"something_new": 1}):
        assert mv.layers({**cfg, **other}) is None, other
    os.utime(tmp_path / "src.mp4", (1, 1))
    assert mv.layers(cfg) is None, "another recording under the same name"
    (tmp_path / "work" / "layers.json").write_text("{half")
    assert mv.layers(cfg) is None


def test_the_finished_video_is_looked_at_by_the_cuts_it_really_has(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path), (tmp_path / "work").mkdir()
    (tmp_path / "work" / "plan.json").write_text(json.dumps({"segments": [{"src_s": 1.0, "src_e": 4.0, "out_s": 0, "out_e": 3.0}, {"src_s": 6.0, "src_e": 9.0, "out_s": 3.0, "out_e": 6.0}]}))
    assert mv.as_made({"src": "x"}) == [[1.0, 4.0], [6.0, 9.0]]


def test_a_false_start_before_the_video_does_not_take_the_cover_away(tmp_path, monkeypatch):
    words = [("Bok", 0.5, 0.8), ("svima.", 0.9, 1.4), ("Bok", 3.0, 3.4), ("svima.", 3.5, 4.4), ("Danas", 7.0, 7.3), ("pijemo", 7.4, 7.8), ("vodu.", 7.9, 8.5)]
    e = video(tmp_path, monkeypatch, words, start=2.8, end=8.8, intro={"title": "VODA", "until_word": "svima."})
    e.subs()
    assert said(e) == "Bok svima. Danas pijemo vodu." and e.intro_T == pytest.approx(4.4 - 2.8 + 0.25, abs=0.1)


# ---------------------------------------------------------------- what the server makes of it
def answer(job, text):
    """The new version is rendered: its captions."""
    (job / "work" / "captions.json").write_text(json.dumps([{"w": w, "s": i, "e": i + 0.5} for i, w in enumerate(text.split())]), encoding="utf-8")


def test_a_correction_that_did_not_arrive_stops_the_video(env):  # noqa: F811
    changes.submit(env["job"], env["con"], 1, [{"kind": "captions", "words": [2, 5], "text": "Čak 95 % beba!"}])
    answer(env["job"], "Zamislite bebu. Čak 90 posto beba. Naručite se.")
    why, = gate.not_arrived(env["job"])
    assert "Čak 90 posto beba." in why and "Čak 95 % beba!" in why and "fixes" in why
    answer(env["job"], "Zamislite bebu. ČAK 95 % beba. Naručite se.")
    assert gate.not_arrived(env["job"]) == []


def test_a_sentence_she_corrected_and_then_cut_out_is_not_missed(env):  # noqa: F811
    changes.submit(env["job"], env["con"], 1, [{"kind": "captions", "words": [2, 5], "text": "Čak 95 % beba."}, {"kind": "cut", "words": [2, 5]}])
    answer(env["job"], "Zamislite bebu. Naručite se.")
    assert len(review.sent_for(env["job"], 2)) == 2 and gate.not_arrived(env["job"]) == []


@pytest.mark.parametrize("reasons, then", [
    ([gate.CAPTIONS_RUN + ": 300 ms prije nje"], "held"),
    ([gate.CAPTIONS_RUN + ": 300 ms prije nje", "naslov nije valjan"], "needs_fix"),
    (["naslov nije valjan"], "needs_fix")])
def test_hermes_is_not_asked_to_repair_what_he_cannot_move(env, monkeypatch, reasons, then):  # noqa: F811
    db.set_state(env["con"], "01MOJ", "render")
    monkeypatch.setattr(gate, "check", lambda *a: list(reasons))
    send.submit(env["job"], env["con"], {})
    assert state(env) == then and json.loads((env["job"] / "work" / "gate_reasons.json").read_text(encoding="utf-8")) == reasons


def test_old_numbers_never_judge_a_new_render(env, monkeypatch):  # noqa: F811
    old = env["job"] / "work" / "sync.json"
    old.write_text("{}")
    seen = []
    monkeypatch.setattr(stages, "run_editor", lambda job, *a, **k: seen.append((a[0], old.exists())) or (_ for _ in ()).throw(RuntimeError("no memory")))
    stages.measure(env["job"])
    assert seen == [("sheets", False), ("sync", False), ("cuts", False)] and not old.exists()


def test_a_revision_does_not_ask_for_the_doubts_of_the_first_version_again(env):  # noqa: F811
    job = env["job"]
    (job / "work" / "tr.json").write_text(json.dumps([{"text": "x", "words": [{"w": "x", "s": 1, "e": 2, "p": 1}]}]))
    (job / "work" / "second.json").write_text(json.dumps([{"s": 1.0, "e": 3.0, "whisper": "izbjegao", "second": "ispekao"}]))
    assert "Doubtful sentences" not in stages.write_task(job).read_text(encoding="utf-8")
    monkey = versions.root(job)
    monkey.rename(job / "versions_away")
    assert "Doubtful sentences" in stages.write_task(job).read_text(encoding="utf-8")


def test_the_second_model_is_fetched_in_the_night_until_it_is_there(monkeypatch):
    from pipeline import housekeeping
    there, asked = [False], []

    def run(cmd, timeout=20):
        asked.append(cmd[-1])
        if cmd[-1] == "fetch": there[0] = len(asked) > 4          # the first night its server does not answer
        return "ok" if cmd[-1] == "check" and there[0] else ""
    monkeypatch.setattr(housekeeping, "_run", run)
    assert housekeeping.second_model(True) == "" and asked == [], "a folder set by hand, as in these tests, is left alone"
    monkeypatch.delenv("MAMA_ALIGN_MODEL")
    assert "nema ga" in housekeeping.second_model(False) and asked == ["check"]
    assert "sutra" in housekeeping.second_model(True) and housekeeping.second_model(True) == "model za titlove: stigao"
    assert housekeeping.second_model(True) == ""
