"""E22: the rules of the graphics. Drawing itself needs Node and HyperFrames and runs in the server install job."""
import json
import os
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "server" / "graphics"))
import gfx  # noqa: E402

SAID = "Posebno ga ima puno u fermentiranoj hrani, suhomesnatim proizvodima, ribi i alkoholu. To je 200 kalorija."
LIST = {"kind": "list", "items": [{"t": 20, "text": "fermentirano", "icon": "jar"}, {"t": 22, "text": "riba", "icon": "fish"}]}
TIP = {"kind": "tip", "t": 30, "text": "Puno u hrani"}
same = lambda t: t


def plan(graphics, start=10, stop=80, said=SAID):
    return gfx.schedule(graphics, same, said, start, stop)


def test_a_graphic_comes_with_her_word_and_stays_long_enough():
    (p,), out = plan([LIST])
    assert out == [] and p["t0"] == pytest.approx(19.85, abs=0.03) and p["at"][1] - p["at"][0] == pytest.approx(2, abs=0.05)
    assert p["t0"] + p["dur"] - 22.45 >= gfx.HOLD


def test_an_invented_number_never_reaches_the_screen():
    g = {"kind": "number", "t": 40, "big": "500", "unit": "mg", "text": "u hrani"}
    drawn, out = plan([g])
    assert drawn == [] and "500" in out[0]["why"]
    assert plan([{**g, "big": "200"}])[0], "she said 200"


def test_words_that_are_not_hers_stay_out():
    drawn, out = plan([{"kind": "warn", "t": 40, "text": "Liječi migrenu zauvijek"}])
    assert drawn == [] and "njezine" in out[0]["why"]


@pytest.mark.parametrize("start, stop, why", [(25, 80, "natpis"), (10, 23.5, "kartice")])
def test_never_over_the_name_tag_or_the_booking_card(start, stop, why):
    drawn, out = plan([LIST], start, stop)
    assert drawn == [] and why in out[0]["why"]


def test_at_most_three_and_never_two_at_once():
    many = [{**TIP, "t": 30 + 8 * i} for i in range(5)]
    drawn, out = plan(many)
    assert len(drawn) == 3 and len(out) == 2
    assert all(a["t0"] + a["dur"] <= b["t0"] for a, b in zip(drawn, drawn[1:]))


@pytest.mark.parametrize("bad", [None, "x", {}, {"kind": "circus"}, {"kind": "list", "items": []}, {"kind": "tip", "t": "x", "text": "a"},
                                 {"kind": "tip", "t": 30, "text": "Puno u hrani", "icon": "dragon"}, {**LIST, "items": list(reversed(LIST["items"]))},
                                 {"kind": "tip", "t": 30, "text": "x" * 90}])
def test_nonsense_is_left_out_and_never_raises(bad):
    drawn, out = plan([bad])
    assert drawn == [] and out[0]["why"]


def test_a_broken_renderer_costs_the_graphic_not_the_video(tmp_path, monkeypatch):
    monkeypatch.setattr(gfx, "render", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("Node nije instaliran")))
    assert gfx.layers([LIST], same, SAID, 10, 80, tmp_path / "work") == []
    assert "Node" in json.loads((tmp_path / "work" / "graphics.json").read_text(encoding="utf-8"))["left_out"][0]["why"]


def test_a_graphic_is_drawn_once(tmp_path, monkeypatch):
    calls = []
    monkeypatch.setattr(gfx, "render", lambda text, dest, timeout=300: (calls.append(1), dest.parent.mkdir(parents=True, exist_ok=True), dest.write_bytes(b"x")))
    for _ in range(2):
        assert len(gfx.layers([LIST], same, SAID, 10, 80, tmp_path / "work")) == 1
    assert len(calls) == 1


def test_her_text_cannot_become_code():
    page = gfx.page({"kind": "tip", "t": 0, "text": "<script>alert(1)</script>"}, [0.1], 3)
    assert "<script>alert" not in page and "&lt;script&gt;" in page


def test_a_list_without_drawings_is_numbered_and_never_ticked_off():
    symptoms = {"kind": "list", "items": [{"t": 1, "text": "nesanica", "icon": "dot"}, {"t": 2, "text": "tjeskoba"}]}
    page = gfx.page(symptoms, [0.1, 1.1], 5)
    assert '<div class="no in">1</div>' in page and '<div class="no in">2</div>' in page and "<svg" not in page
    mixed = gfx.page({"kind": "list", "items": [{"t": 1, "text": "riba", "icon": "fish"}, {"t": 2, "text": "ostalo"}]}, [0.1, 1.1], 5)
    assert "<svg" not in mixed


def test_every_demo_passes_the_schema_and_every_icon_is_named_in_the_skill():
    jsonschema = pytest.importorskip("jsonschema")
    schema = json.loads((ROOT / "contracts/edit_decision.schema.json").read_text(encoding="utf-8"))["properties"]["graphics"]
    for g in gfx.DEMO:
        assert gfx.wrong_shape(g) == ""
        jsonschema.validate([g], schema)
    skill = (ROOT / "skills/mama-video-auto/SKILL.md").read_text(encoding="utf-8")
    missing = [i for i in gfx.ICONS if not re.search(rf"`{i}`", skill)]
    assert missing == []


def test_a_badly_written_graphic_never_holds_a_video(tmp_path):
    sys.path.insert(0, str(ROOT / "server"))
    from pipeline import gate
    (tmp_path / "work").mkdir()
    (tmp_path / "work" / "regions.json").write_text(json.dumps({"regions": [[1.0, 9.0]]}), encoding="utf-8")
    (tmp_path / "work" / "tr.json").write_text(json.dumps([{"text": "", "words": [{"w": "Riba.", "s": 1.0, "e": 9.0, "p": 0.99}]}]), encoding="utf-8")
    CFG = {"title": "RIBA", "subtitle": "svaki tjedan", "start": 0.5, "end": 10.0, "fixes": [], "keep_pauses": [], "card_from_word": ""}
    dec = {"hold": False, "title": "RIBA", "subtitle": "svaki tjedan", "start": 0.5, "end": 10.0, "until_word": "Riba.", "intro_y": 1100,
           "card_from_word": "", "fixes": [], "keep_pauses": [], "segments": [], "notes_for_jure": "", "graphics": [{"kind": "circus"}] * 5}
    reasons = gate.check(tmp_path, CFG, dec, {"MAMA_VLM_GATE": "0", "scripts": []})
    assert not [r for r in reasons if "shemu" in r]
    assert [r for r in gate.check(tmp_path, CFG, {**dec, "title": 5}, {"MAMA_VLM_GATE": "0", "scripts": []}) if "shemu" in r]


def test_a_graphic_comes_with_the_caption_of_its_word(tmp_path, monkeypatch, capsys):
    """Whisper's raw start and the caption differ by up to 0.2 s; the drawing follows the caption (Jure, 16 Dec)."""
    from types import SimpleNamespace
    sys.path.insert(0, str(ROOT / "server" / "editor"))
    import mama_video
    monkeypatch.chdir(tmp_path)
    ed = SimpleNamespace(intro_T=3.0, card_t=80.0, DUR=90.0, words=[["fermentiranoj", 20.0, 21.0], ["ribi", 22.0, 22.5]],
                         TW=[("fermentiranoj", 20.2, 21.2), ("ribi", 22.2, 22.7)], remap=lambda t: t)
    monkeypatch.delenv("MAMA_GRAPHICS", raising=False)
    mama_video.graphics_of({"graphics": [LIST]}, ed, draw=False)
    start = float(re.search(r"graphic 1 (\d+\.\d+)", capsys.readouterr().out).group(1))
    assert start == pytest.approx(20.2 - 0.15, abs=0.04)


@pytest.mark.skipif(os.name == "nt", reason="umask is a Linux matter")
def test_a_fresh_ubuntu_home_gets_a_cache_that_hyperframes_accepts(tmp_path):
    (tmp_path / ".cache").mkdir()
    (tmp_path / ".cache").chmod(0o775)
    gfx.private_cache(tmp_path)
    assert (tmp_path / ".cache").stat().st_mode & 0o022 == 0 and (tmp_path / ".cache/hyperframes").stat().st_mode & 0o022 == 0
