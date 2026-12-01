"""The gate's rules (Block 3.2): it must catch what Hermes could get wrong, without the video."""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "server"))

from pipeline import gate  # noqa: E402

WORDS = [
    ("Popiješ", 1.3, 1.6), ("samo", 1.6, 1.9), ("jednu", 1.9, 2.2), ("čašu", 2.2, 2.5),
    ("vina", 2.5, 2.9), ("i", 2.9, 3.0), ("zaboli", 3.0, 3.3), ("te", 3.3, 3.4),
    ("glava.", 3.4, 3.8), ("Možda", 4.0, 4.3), ("nije", 4.3, 4.6), ("mamurluk.", 4.6, 5.2),
]


@pytest.fixture()
def job(tmp_path: Path) -> Path:
    (tmp_path / "work").mkdir()
    tr = [{"text": "x", "words": [{"w": w, "s": s, "e": e, "p": 0.95} for w, s, e in WORDS]}]
    (tmp_path / "work" / "tr.json").write_text(json.dumps(tr), encoding="utf-8")
    (tmp_path / "work" / "regions.json").write_text(json.dumps(
        {"regions": [[0.8, 3.8], [4.0, 6.2]], "duration": 6.4}), encoding="utf-8")
    return tmp_path


def cfg(**kw) -> dict:
    base = {"src": "src.mp4", "start": 0.8, "end": 6.2, "title": "OVO NIJE MAMURLUK!",
            "subtitle": "Histaminska intolerancija", "fixes": [], "keep_pauses": [], "card_from_word": ""}
    base.update(kw)
    return base


def dec(**kw) -> dict:
    base = {"hold": False, "title": "OVO NIJE MAMURLUK!", "subtitle": "Histaminska intolerancija",
            "credentials": "", "start": 0.8, "end": 6.2, "until_word": "glava.", "intro_y": 1080,
            "card_from_word": "", "fixes": [], "keep_pauses": [], "segments": [],
            "notes_for_jure": "ok"}
    base.update(kw)
    return base


def test_a_valid_decision_passes_every_rule_and_only_misses_the_video(job: Path):
    reasons = gate.check(job, cfg(), dec(), {"MAX_MAIL_MB": "17", "scripts": []})
    assert reasons == ["out.mp4 ne postoji"]


def test_hold_stops_immediately(job: Path):
    reasons = gate.check(job, cfg(), dec(hold=True, hold_reason="nema smijeha"), {"scripts": []})
    assert len(reasons) == 1 and "nema smijeha" in reasons[0]


def test_title_that_differs_between_decision_and_config_is_refused(job: Path):
    reasons = gate.check(job, cfg(title="DRUGI NASLOV"), dec(), {"scripts": []})
    assert any("ne slažu" in r for r in reasons)


def test_an_uncertain_word_on_screen_must_be_fixed_or_checked(job: Path):
    tr = json.loads((job / "work" / "tr.json").read_text())
    tr[0]["words"][3]["p"] = 0.3  # "čašu"
    (job / "work" / "tr.json").write_text(json.dumps(tr))
    reasons = gate.check(job, cfg(), dec(), {"scripts": []})
    assert any("nesigurna riječ" in r and "čašu" in r for r in reasons)
    ok = gate.check(job, cfg(), dec(checked_words=["čašu"]), {"scripts": []})
    assert not any("nesigurna" in r for r in ok)


def test_script_cut_below_seventy_percent_is_held(job: Path):
    long_script = "Popiješ samo jednu čašu vina i zaboli te glava. Ovo je cijela rečenica koju mama nije rekla."
    reasons = gate.check(job, cfg(), dec(), {"scripts": [long_script]})
    assert any("pokrivenost skripte" in r for r in reasons)


def test_words_after_the_last_speech_are_invented(job: Path):
    tr = json.loads((job / "work" / "tr.json").read_text())
    tr[0]["words"].append({"w": "Hvala", "s": 6.3, "e": 6.4, "p": 0.9})
    tr[0]["words"].append({"w": "što", "s": 6.4, "e": 6.5, "p": 0.9})
    (job / "work" / "tr.json").write_text(json.dumps(tr))
    reasons = gate.check(job, cfg(end=6.6), dec(end=6.6), {"scripts": []})
    assert any("poslije zadnjeg govora" in r for r in reasons)


def test_invented_tail_that_a_fix_deletes_is_not_a_reason(job: Path):
    tr = json.loads((job / "work" / "tr.json").read_text())
    tr[0]["words"] += [{"w": "Hvala", "s": 6.3, "e": 6.4, "p": 0.9},
                       {"w": "što", "s": 6.4, "e": 6.5, "p": 0.9},
                       {"w": "pratite", "s": 6.5, "e": 6.6, "p": 0.9},
                       {"w": "kanal.", "s": 6.6, "e": 6.7, "p": 0.9}]
    (job / "work" / "tr.json").write_text(json.dumps(tr))
    fix = [{"from": ["Hvala", "što", "pratite", "kanal."], "to": []}]
    reasons = gate.check(job, cfg(end=6.8, fixes=fix), dec(end=6.8, fixes=fix), {"scripts": []})
    assert not any("poslije zadnjeg govora" in r for r in reasons)


def test_a_provisional_config_from_candidates_is_refused(job: Path):
    reasons = gate.check(job, cfg(provisional=True), dec(), {"scripts": []})
    assert any("privremen" in r for r in reasons)


def test_mail_refuses_without_smtp_instead_of_sending_nothing(job: Path):
    (job / "out.mp4").write_bytes(b"x")
    with pytest.raises(RuntimeError, match="SMTP"):
        gate.mail(job, cfg(), {"PIPELINE_MODE": "shadow"})
