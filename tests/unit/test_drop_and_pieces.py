"""E34 (a part that must not be in the video) and E9 (assemble without hand work), on a synthetic recording and by numbers."""
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "server" / "editor"))
np = pytest.importorskip("numpy")
import mama_video as ed  # noqa: E402

WORDS = [("Dobar", 1.0, 1.4), ("dan.", 1.4, 1.9), ("Danas", 3.0, 3.4), ("kuhamo.", 3.4, 4.0), ("Khm.", 5.0, 5.4),
         ("Prvo", 6.5, 6.9), ("voda.", 6.9, 7.4)]
REGIONS = [[1.0, 1.9], [3.0, 4.0], [5.0, 5.4], [6.5, 7.4]]


@pytest.fixture()
def job(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    Path("work").mkdir()
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc=s=270x480:r=30:d=9", "-f", "lavfi", "-i",
                    "sine=f=300:r=48000:d=9", "-shortest", "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p",
                    "-c:a", "aac", "src.mp4"], check=True)
    Path("work/tr.json").write_text(json.dumps([{"text": "", "words": [{"w": w, "s": s, "e": e, "p": .9} for w, s, e in WORDS]}]), encoding="utf-8")
    Path("work/regions.json").write_text(json.dumps({"threshold": -40, "noise_floor": -60, "regions": REGIONS, "duration": 9.0}), encoding="utf-8")
    return tmp_path


def cfg(**kw):
    return {"src": "src.mp4", "start": 0.6, "end": 8.0, "clean_regions": False, **kw}


def shown(e):
    return [w for w, _, _ in e.TW]


def test_a_dropped_cough_leaves_the_picture_the_sound_and_the_captions(job):
    whole, cut = ed.Edit(cfg()), ed.Edit(cfg(drop=[[4.9, 5.5]]))
    assert "Khm." in shown(whole) and "Khm." not in shown(cut)
    assert all(b <= 4.9 + .04 or a >= 5.5 - .04 for a, b in cut.iv), "no second of it is kept"
    assert cut.DUR < whole.DUR
    k = shown(cut).index("Prvo")
    assert cut.TW[k][1] - cut.TW[k - 1][2] < 0.9, "the pause left behind is an ordinary pause, not a hole"
    assert [round(s * 30) % 1 for s, _ in cut.iv] == [0] * len(cut.iv), "cuts stay on whole frames"


def test_the_other_words_keep_their_place_when_something_is_dropped(job):
    whole, cut = ed.Edit(cfg()), ed.Edit(cfg(drop=[[4.9, 5.5]]))
    src = {w: s for w, s, _ in whole.timed}
    assert all(abs(src[w] - s) < 1e-6 for w, s, _ in cut.timed)


def test_a_drop_that_leaves_nothing_is_refused(job):
    with pytest.raises(SystemExit):
        ed.Edit(cfg(drop=[[0, 9]]))


def test_assemble_in_the_job_is_ready_to_use_and_safe_to_repeat(job):
    pieces = [[0.6, 2.2], {"talk": [2.8, 4.2], "whole": True}, {"talk": [4.2, 6.2], "speed": 4}, {"talk": [6.3, 7.9], "whole": True}]
    Path("decision.json").write_text(json.dumps({"segments": pieces}), encoding="utf-8")
    for _ in range(2):
        subprocess.run([sys.executable, str(ROOT / "server/editor/mama_video.py"), "assemble", ".", "asm", "decision.json"], check=True,
                       capture_output=True)
        words = json.loads(Path("work/tr.json").read_text(encoding="utf-8"))[0]["words"]
        assert [w["w"] for w in words] == [w for w, _, _ in WORDS]
        assert words[2]["s"] == pytest.approx(1.6 + 0.2, abs=.04) and words[5]["s"] == pytest.approx(1.6 + 1.4 + 0.5 + 0.2, abs=.04)
    d = json.loads(Path("work/assemble.json").read_text(encoding="utf-8"))
    assert d["src"] == "asm/src.mov" and len(d["pieces"]) == 4 and len(d["whole"]) == 3
    n = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=duration", "-of", "csv=p=0", "asm/src.mov"], capture_output=True,
                       text=True).stdout.split()
    assert float(n[0]) == pytest.approx(5.1, abs=.02) and float(n[1]) == pytest.approx(float(n[0]), abs=.005), "sound and picture equally long"


def test_a_whole_piece_keeps_its_pauses_and_a_note_finds_its_moment(job):
    Path("asm/work").mkdir(parents=True)
    ed.assemble(".", "asm", [[0.6, 2.2], {"talk": [2.8, 7.9], "whole": True}])
    c = cfg(src="asm/src.mov", start=0, end=6.7)
    e = ed.Edit(c)
    assert not any(a > 1.6 + .1 and b - a > 0.05 for (_, a), (b, _) in zip(e.iv, e.iv[1:]) if b < 6.6), "nothing cut inside it"
    assert ed.from_source(c, 6.9) == pytest.approx(1.6 + 6.9 - 2.8, abs=.02)
    assert ed.from_source(c, 2.5) is None, "a moment that is not in the video has no place for a note"
    assert ed.from_source({"src": "src.mp4"}, 6.9) is None


def test_whole_parts_gives_back_only_what_belongs_to_them():
    assert ed.whole_parts([[0, 1], [3, 4], [6, 7]], [[2.5, 6.5]]) == [[0, 1], [2.5, 3], [3, 6], [6, 7]]
    assert ed.without([[0, 5]], [[1, 2], [4, 9]]) == [[0, 1], [2, 4]]


@pytest.mark.parametrize("top, faces, place", [(1355, [], 1355), (450, [], 450), (450, [(420, 830)], 1355), (1355, [(1200, 1500)], 450),
                                               (450, [(400, 700), (1300, 1500)], 450)])
def test_the_booking_card_leaves_her_face(top, faces, place):
    assert ed.card_place(top, faces) == place


def test_the_delay_of_the_cleaned_voice_is_measured(job):
    rng = np.random.default_rng(1)
    x = np.repeat(rng.normal(0, .2, 4800), 20) * rng.normal(0, 1, 96000)
    from scipy.io import wavfile
    wavfile.write("work/raw.wav", 48000, np.float32(x))
    wavfile.write("work/done.wav", 48000, np.float32(np.r_[np.zeros(1200), x][:96000]))
    assert ed.voice_lag("work/raw.wav", "work/done.wav") == pytest.approx(.025, abs=.0005)
    Path("work/audio.json").write_text('{"voice_lag_s": 0.025}')
    assert ed.advance_of({}) == .025 and ed.advance_of({"voice_advance": .04}) == .04
    Path("work/audio.json").unlink()
    assert ed.advance_of({}) == ed.VOICE_ADVANCE


def said(text, s=0.0):
    return [{"w": w, "s": s + i * .4, "e": s + i * .4 + .3, "p": .9} for i, w in enumerate(text.split())]


def test_invented_phrases_go_and_the_place_is_heard_again_once():
    out = [{"text": "", "words": said("Hvala što pratite kanal.", 1)}, {"text": "", "words": said("Umutimo jaja.", 20)}]
    asked = []

    def hear(a, b):
        asked.append((round(a, 1), round(b, 1)))
        return said("Pomiješamo suhe sastojke. Hvala što pratite kanal.", a + .3)
    got = ed.fill_holes([[1, 11], [20, 20.8]], out, hear)
    assert [s["text"] for s in got] == ["Pomiješamo suhe sastojke.", "Umutimo jaja."] and asked == [(0.8, 11.2)]


def test_a_second_hearing_with_fewer_words_changes_nothing_and_long_holes_are_heard_in_parts():
    out = [{"text": "", "words": said("Jedna dvije tri.", 1)}]
    asked = []
    got = ed.fill_holes([[1, 41]], out, lambda a, b: asked.append(b - a) or [])
    assert got[0]["text"] == "Jedna dvije tri." and len(asked) == 3 and max(asked) < 15


def test_what_she_really_says_is_never_taken_for_invented():
    assert not any(ed.invented(said(t)) for t in ("Hvala vam na pažnji.", "Pogledajte ovu žlicu.", "Naš kanal ima puno recepata.", "Vidimo se."))


def test_a_sum_and_an_amount_stay_on_one_line():
    assert ed.keep_together("VOĆNI KOLAČ 5 + 5") == ["VOĆNI", "KOLAČ", "5 + 5"] and ed.keep_together("SAMO 200 G ŠEĆERA")[1] == "200 G"


def test_a_muted_piece_has_no_sound_and_no_words(job):
    ed.assemble(".", "asm", [[0.6, 2.2], {"talk": [2.8, 7.9], "whole": True, "mute": True}])
    words = json.loads(Path("work/tr.json").read_text(encoding="utf-8"))[0]["words"]
    assert [w["w"] for w in words] == ["Dobar", "dan."]
    a = ed.pcm("asm/src.mov")
    assert np.abs(a[int(2 * 16000):int(6 * 16000)]).max() < 1e-4 < np.abs(a[:16000]).max()


# --- E39: a comma after every word --------------------------------------------------------------------------------------
COPIED = "Prije, nekoliko, desetljeća, jedno, je, istraživanje, optužilo, masti, za, bolesti, srca, savjet, je, bio, okrenite, se."


def test_a_comma_after_every_word_is_heard_again():
    asked = []
    good = "Prije nekoliko desetljeća jedno je istraživanje optužilo masti za bolesti srca. Savjet je bio okrenite se."
    out = [{"text": COPIED, "words": said(COPIED)}]
    got = ed.unlist(out, lambda a, b: asked.append((a, b)) or said(good))
    assert len(asked) == 1 and " ".join(w["w"] for w in got[0]["words"]) == good


def test_when_the_second_hearing_is_no_better_only_the_commas_go():
    for second in (said(COPIED), [], said("Hvala što pratite kanal")):
        got = ed.unlist([{"text": COPIED, "words": said(COPIED)}], lambda a, b, s=second: s)
        assert " ".join(w["w"] for w in got[0]["words"]) == COPIED.replace(",", "")


def test_a_real_list_keeps_its_commas():
    for t in ("Bademi, makadamija, lješnjaci, orasi, indijski oraščići, sezam.",
              "Nalazi se u lisnatom tijestu, kupovnim keksima, čipsu i gotovim jelima.",
              "Marelice, šljive, smokve, brusnice, grožđice, datulje, kruške."):
        assert not ed.listed(said(t)), t


SWALLOWED = ("Znate svi da je maslinovo ulje zdravo, nemoj, kuhati, njemu, postat, toksično, idemo, razjasniti, ekstra, djevičansko, mnogi, "
             "uzimaju, čistog, žlicu, izravnu, potporu, zdravlju.")


def test_swallowed_small_words_are_heard_again_and_a_long_real_list_stays():
    """Series of 24 Dec, part 2: the first 30 s lost "na", "to", "zato ga". No comma stood after a small word."""
    whole = "Znate svi da je maslinovo ulje zdravo. Nemoj kuhati na njemu, postat će toksično. Idemo to razjasniti. Zato ga mnogi uzimaju čistog na žlicu."
    seg = {"text": SWALLOWED, "words": said(SWALLOWED)}
    assert ed.listed(seg["words"]) and not ed.copied(seg["words"])
    assert " ".join(w["w"] for w in ed.unlist([seg], lambda a, b: said(whole))[0]["words"]) == whole
    assert ed.unlist([seg], lambda a, b: said(SWALLOWED)) == [seg], "heard the same twice: she counts, the commas stay"
