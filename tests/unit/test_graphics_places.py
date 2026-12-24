"""E22, 21 Dec: the places for graphics are found in code, Jure sees in his mail what was drawn, a broken letter
never reaches a graphic or a caption, and the face around every cut is measured (E23)."""
import json
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "server" / "graphics"))
sys.path.insert(0, str(ROOT / "server"))
sys.path.insert(0, str(ROOT / "server" / "editor"))
import gfx  # noqa: E402
import hints  # noqa: E402
import mama_video  # noqa: E402
from pipeline import gate, stages  # noqa: E402


def tr(text: str, start: float = 10.0, step: float = 0.4) -> list:
    words = [{"w": w, "s": round(start + i * step, 2), "e": round(start + i * step + 0.3, 2), "p": 0.9}
             for i, w in enumerate(text.split())]
    return [{"text": text, "words": words}]


HISTAMIN = ("Posebno ga ima puno u fermentiranoj hrani, suhomesnatim proizvodima, ribi i alkoholu. "
            "To je tvar koja se nalazi u našem tijelu, ali i u mnogim namirnicama. "
            "Otežano disanje znak je ozbiljne reakcije i zahtijeva hitnu medicinsku pomoć. "
            "I zapamtite, što svježije to bolje. Jedna porcija ima 200 kalorija.")


def test_her_lists_warnings_tips_and_numbers_are_found_with_their_words():
    places = hints.find(tr(HISTAMIN))
    kinds = [p["type"] for p in places]
    assert kinds == ["list", "warn", "tip", "number"], kinds
    items = [i["words"] for i in places[0]["items"]]
    assert items == ["fermentiranoj hrani", "suhomesnatim proizvodima", "ribi", "alkoholu"]
    assert places[0]["items"][2]["t"] == next(w["s"] for w in tr(HISTAMIN)[0]["words"] if w["w"] == "ribi")
    assert places[3]["number"] == "200 kalorija"


def test_ali_i_joins_a_clause_and_is_no_enumeration():
    assert hints.find(tr("To je tvar koja se nalazi u našem tijelu, ali i u mnogim namirnicama.")) == []


def test_counted_steps_are_one_place_with_a_time_for_each_step():
    places = hints.find(tr("Prvo dajte probiotik. Drugo, držite isti ritam. Treće, mrak u sobi."))
    steps = [p for p in places if p["type"] == "steps"]
    assert len(steps) == 1 and [i["words"] for i in steps[0]["items"]] == ["Prvo", "Drugo", "Treće"]


def test_the_places_reach_task_md_after_analyze(tmp_path, monkeypatch):
    job = tmp_path / "jobs" / "J1"
    (job / "package").mkdir(parents=True)
    (job / "work").mkdir()
    (job / "package" / "manifest.json").write_text(json.dumps({"kind": "single", "scripts": []}), encoding="utf-8")
    monkeypatch.setattr(stages, "run_editor", lambda j, *a, **k: (j / "work" / "tr.json").write_text(
        json.dumps(tr(HISTAMIN), ensure_ascii=False), encoding="utf-8"))
    stages.analyze(job)
    task = (job / "task.md").read_text(encoding="utf-8")
    assert "## Places for graphics" in task and "fermentiranoj hrani" in task and "notes_for_jure" in task
    assert json.loads((job / "work" / "graphics_hints.json").read_text(encoding="utf-8"))[0]["type"] == "list"


def test_steps_show_one_at_a_time_and_only_the_last_must_still_be_read():
    g = {"kind": "steps", "items": [{"t": 20, "text": "Probiotik za mamu i bebu"}, {"t": 24, "text": "Isti ritam svaki dan"},
                                    {"t": 28, "text": "Mrak u sobi"}]}
    said = "Probiotik za mamu i bebu. Isti ritam svaki dan. Mrak u sobi."
    (p,), out = gfx.schedule([g], lambda t: t, said, 10, 80)
    assert out == [] and p["dur"] < 28 - 19.85 + 0.45 + 2.5, "one step on screen, so the card leaves after the last one"
    page = gfx.page(g, p["at"], p["dur"])
    assert page.count('class="st"') == 3 and "KORAK 3/3" in page
    assert gfx.wrong_shape({**g, "items": g["items"][:1]}), "one step is not steps"


def test_a_graphic_with_broken_letters_is_left_out_with_the_reason():
    g = {"kind": "tip", "t": 30, "text": "Svježe meso".encode("utf-8").decode("cp1250")}
    drawn, out = gfx.schedule([g], lambda t: t, "Svježe meso", 10, 80)
    assert drawn == [] and "slova" in out[0]["why"]


def test_every_round_trip_of_a_croatian_letter_is_caught():
    assert mama_video.broken_letters("SVJEżE") and mama_video.broken_letters("MOĹ˝DA")
    assert mama_video.broken_letters("SVJEŽE ČAŠA ĐAK ĆUP svježe šećer") == ""
    assert gfx.BROKEN == mama_video.BROKEN, "the editor and the graphics must refuse the same signs"


def test_a_face_that_is_gone_or_jumps_at_a_cut_is_named():
    ok = {"w": 0.24, "cx": 0.55}
    at = [10.0, 10.3, 12.1, 12.4]
    assert mama_video.judge_cut(at, [ok] * 4, 0.24, 0.55) == ""
    assert "bez lica" in mama_video.judge_cut(at, [ok, ok, None, ok], 0.24, 0.55)
    assert mama_video.judge_cut(at, [None] * 4, 0.24, 0.55) == "", "a bowl filmed from above has no face"
    assert mama_video.judge_cut(at, [ok, ok, None, None], 0.24, 0.55, scene=True) == "", "from her face to the bowl"
    assert "bez lica" in mama_video.judge_cut(at, [ok, ok, None, None], 0.24, 0.55), "within one shot it is her walking away"
    assert "bez lica" in mama_video.judge_cut(at, [None, ok, None, None], 0.24, 0.55, scene=True)
    assert "veće" in mama_video.judge_cut(at, [ok, ok, {"w": 0.36, "cx": 0.55}, ok], 0.24, 0.55)
    assert "pomaknuto" in mama_video.judge_cut(at, [ok, ok, ok, {"w": 0.24, "cx": 0.85}], 0.24, 0.55)


def test_the_gate_refuses_a_bad_cut_only_when_it_was_measured_on_this_config(tmp_path):
    (tmp_path / "work").mkdir()
    (tmp_path / "config.json").write_text("{}", encoding="utf-8")
    cuts = {"cuts": [{"src": 12.1, "out": 11.6, "why": "lice 1.5x veće na 12.18"}, {"src": 30.0, "out": 28.0, "why": ""}]}
    path = tmp_path / "work" / "cuts.json"
    path.write_text(json.dumps(cuts), encoding="utf-8")
    later = time.time() + 5
    os.utime(path, (later, later))
    reasons = gate.cut_reasons(tmp_path)
    assert len(reasons) == 1 and "11.6" in reasons[0]
    os.utime(path, (later - 100, later - 100))
    assert gate.cut_reasons(tmp_path) == [], "measured on an older config: not this video"
    path.unlink()
    assert gate.cut_reasons(tmp_path) == []


def test_jure_reads_which_graphics_were_drawn_and_why_one_was_left_out(tmp_path):
    (tmp_path / "work").mkdir()
    (tmp_path / "work" / "graphics.json").write_text(json.dumps({
        "drawn": [{"kind": "list"}, {"kind": "tip"}], "left_out": [{"graphic": 2, "why": "ne stane prije kartice"}]}), encoding="utf-8")
    (tmp_path / "work" / "graphics_hints.json").write_text(json.dumps([{"type": "list"}] * 4), encoding="utf-8")
    (tmp_path / "decision.json").write_text(json.dumps({"notes_for_jure": "Upozorenje je palo na karticu."}), encoding="utf-8")
    text = gate.for_jure(tmp_path)
    assert "2 nacrtano, list, tip" in text and "ne stane prije kartice" in text
    assert "Mjesta za grafike u transkriptu: 4" in text and "Upozorenje je palo na karticu." in text


def test_moms_mail_never_carries_jures_notes(tmp_path, monkeypatch):
    (tmp_path / "work").mkdir()
    (tmp_path / "out.mp4").write_bytes(b"x")
    (tmp_path / "work" / "graphics.json").write_text(json.dumps({"drawn": [], "left_out": []}), encoding="utf-8")
    sent = {}
    monkeypatch.setattr(gate, "send_message", lambda env, subject, body, to, attachment=None: sent.update(body=body) or to)
    cfg = {"title": "NASLOV", "subtitle": "pod"}
    gate.mail(tmp_path, cfg, {"PIPELINE_MODE": "auto", "MAIL_MOM": "mama@example.com", "MAIL_JURE": "j@example.com"})
    assert "Grafike" not in sent["body"]
    ux = (ROOT / "docs/UX_COPY_HR.md").read_text(encoding="utf-8")
    assert sent["body"].splitlines()[0].replace("NASLOV", "{naslov videa}") in ux and "otvori Nutricentar na laptopu" in sent["body"]
    assert "http" not in sent["body"], "the review page does not answer on her phone"
    gate.mail(tmp_path, cfg, {"PIPELINE_MODE": "shadow", "MAIL_JURE": "j@example.com"})
    assert "Grafike: 0 nacrtano" in sent["body"]


def test_the_gate_never_mails_broken_letters_in_the_title_or_the_captions(tmp_path):
    (tmp_path / "work").mkdir()
    cfg = {"title": "MOŽDA NIJE MAMURLUK", "subtitle": "Histaminska intolerancija"}
    (tmp_path / "work" / "subs.ass").write_text("Dialogue: 0,0:00:01.00,0:00:02.00,Cap,,0,0,0,,SVJEŽE RIBA", encoding="utf-8")
    assert gate.broken_text(tmp_path, cfg) == ""
    assert gate.broken_text(tmp_path, {**cfg, "title": "MOĹ˝DA NIJE MAMURLUK"}) == "MOĹ˝DA"
    (tmp_path / "work" / "subs.ass").write_text("Dialogue: 0,0:00:01.00,0:00:02.00,Cap,,0,0,0,,SVJEżE RIBA", encoding="utf-8")
    assert gate.broken_text(tmp_path, cfg) == "SVJEżE"
    assert gate.BROKEN == mama_video.BROKEN
