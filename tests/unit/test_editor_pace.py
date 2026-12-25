"""E19: pauses keep the length the sentence asks for. E20: a caption does not end on a leaning word."""
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "server" / "editor"))
mv = pytest.importorskip("mama_video")


def edit(tmp_path, monkeypatch, words, regions, **cfg):
    (tmp_path / "work").mkdir()
    (tmp_path / "work" / "tr.json").write_text(json.dumps(
        [{"text": "", "words": [{"w": w, "s": s, "e": e, "p": 1} for w, s, e in words]}]), encoding="utf-8")
    (tmp_path / "work" / "regions.json").write_text(json.dumps({"regions": regions}), encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    return mv.Edit({"src": "x", "start": 0.0, "end": regions[-1][1] + 1, "clean_regions": False, **cfg})


WORDS = [("To", 0.5, 0.9), ("je", 0.9, 1.2), ("jedna", 1.2, 1.6), ("tvar", 1.6, 2.0),
         ("koja", 2.4, 2.8), ("pomaže.", 2.8, 3.5), ("Sada", 5.5, 6.0), ("slušajte", 6.0, 6.6), ("ovo,", 6.6, 7.0)]
REGIONS = [[0.5, 2.0], [2.4, 3.5], [5.5, 7.0]]


def removed(e):
    return [(round(a[1], 2), round(b[0], 2)) for a, b in zip(e.iv, e.iv[1:]) if b[0] - a[1] > 0.01]


def test_short_pause_inside_a_sentence_is_never_cut(tmp_path, monkeypatch):
    e = edit(tmp_path, monkeypatch, WORDS, REGIONS)
    assert all(not (2.0 <= a <= 2.4) for a, _ in removed(e))


def test_long_pause_after_a_sentence_keeps_its_air(tmp_path, monkeypatch):
    e = edit(tmp_path, monkeypatch, WORDS, REGIONS)
    (a, b), = removed(e)
    assert 2.0 - (b - a) == pytest.approx(0.70, abs=0.05)
    assert a - 3.5 > 5.5 - b          # more air after her word than before the next


def test_keep_pauses_still_wins(tmp_path, monkeypatch):
    e = edit(tmp_path, monkeypatch, WORDS, REGIONS, keep_pauses=[[3.5, 5.5]])
    assert removed(e) == []


def test_tight_pace_is_the_old_cut(tmp_path, monkeypatch):
    e = edit(tmp_path, monkeypatch, WORDS, REGIONS, pace="tight")
    assert len(removed(e)) == 2


def test_question_and_short_line_get_a_beat(tmp_path, monkeypatch):
    e = edit(tmp_path, monkeypatch, WORDS, REGIONS)
    e.words = [["Pecka", 0, 1], ["u", 1, 2], ["grlu.", 2, 3], ["Što", 3, 4], ["je", 4, 5], ["to", 5, 6], ["sad", 6, 7], ["dobro?", 7, 8]]
    assert e.pause_kind(2) == "beat" and e.pause_kind(7) == "beat" and e.pause_kind(4) == "inside"


def test_caption_does_not_end_on_a_preposition(tmp_path, monkeypatch):
    words = [("prirodno", 0.5, 1.0), ("nalazi", 1.0, 1.4), ("u", 1.4, 1.5), ("našem", 1.5, 1.9), ("tijelu.", 1.9, 2.5)]
    e = edit(tmp_path, monkeypatch, words, [[0.5, 2.5]])
    e.subs()
    text = (tmp_path / "work" / "subs.ass").read_text(encoding="utf-8")
    plain = __import__("re").sub(r"\{[^}]*\}", "", text)
    assert "U NAŠEM TIJELU" in plain and "NALAZI U" not in plain


def test_a_percent_sign_stays_with_its_number(tmp_path, monkeypatch):
    """25 Dec 2026, in the first part of the series: "OD ČAK 60", and then "% MASNOĆA"."""
    words = [("sastoji", 0.5, 1.0), ("od", 1.0, 1.2), ("čak", 1.2, 1.5), ("60", 1.5, 2.1), ("%", 2.1, 2.5), ("masnoća.", 2.5, 3.0)]
    e = edit(tmp_path, monkeypatch, words, [[0.5, 3.0]])
    e.subs()
    text = (tmp_path / "work" / "subs.ass").read_text(encoding="utf-8")
    plain = [line.rsplit(",,", 1)[-1] for line in __import__("re").sub(r"\{[^}]*\}", "", text).splitlines() if ",Cap," in line]
    assert any(c.endswith("60 %") or "60 % " in c for c in plain) and not any(c.startswith("%") for c in plain), plain
