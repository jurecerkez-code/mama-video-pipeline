"""E41 to E44: the captions follow her voice. On 24 Dec 2026 the first two videos Hermes made alone went out with captions half a second
ahead of her, in places three, for three reasons: the phone's sound has holes that only its time stamps know about, a corrected
sentence spread its words evenly, and Whisper's times are a guess. Jure saw it; no check did."""
import importlib.util
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

np = pytest.importorskip("numpy")
EDITOR = Path(__file__).resolve().parents[2] / "server" / "editor"
sys.path.insert(0, str(EDITOR))
import word_times as wt  # noqa: E402

LETTERS = {" ": 0, "[PAD]": 1, "[UNK]": 2, **{c: 3 + i for i, c in enumerate("abcdefghijklmnopqrstuvwxyzćčđšž0123456789")}}


def editor():
    spec = importlib.util.spec_from_file_location("mama_video_e43", EDITOR / "mama_video.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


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


def starts(words):
    return [w[1] for w in words]


# ---------------------------------------------------------------- E43: every word where she says it
def test_every_word_goes_where_it_is_said():
    said = [("vrlo", 1.0), ("je", 1.5), ("sočan", 3.4), ("kolač", 4.2)]
    guess = [["Vrlo", 0.2, 0.7], ["je", 0.7, 1.2], ["sočan", 1.2, 3.5], ["kolač.", 3.5, 4.0]]
    out, score = wt.exact(sound(said, 7), guess, LETTERS)
    assert [w[0] for w in out] == ["Vrlo", "je", "sočan", "kolač."], "the words themselves stay as they were written"
    assert starts(out) == pytest.approx([1.0 - wt.LATE, 1.5 - wt.LATE, 3.4 - wt.LATE, 4.2 - wt.LATE], abs=0.03)
    assert all(x > wt.SURE for x in score)
    assert all(a[2] <= b[1] + 1e-6 for a, b in zip(out, out[1:])), "no word lies over the next one"


def test_numbers_are_found_as_digits_and_as_words():
    assert [wt.number(n) for n in (3, 21, 60, 170, 2026, 22000)] == ["tri", "dvadeset jedan", "šezdeset", "sto sedamdeset",
                                                                     "dvije tisuće dvadeset šest", "dvadeset dvije tisuće"]
    for heard in ([("dodamo", 1.0), ("60", 1.8), ("ml", 2.4)], [("dodamo", 1.0), ("šezdeset", 1.8), ("mililitara", 2.6)]):
        out, _ = wt.exact(sound(heard, 6), [["dodamo", 0.5, 1.0], ["60", 1.0, 1.4], ["ml", 1.4, 1.8]], LETTERS)
        assert starts(out) == pytest.approx([at - wt.LATE for _, at in heard], abs=0.03)


def test_a_sentence_nobody_said_does_not_push_her_words_away():
    """Whisper wrote "na našoj kanali" over the mixer, and "Iscijedimo naranču" after it looked unsaid too."""
    said = [("iscijedimo", 9.0), ("naranču", 9.9), ("dodajemo", 14.0), ("voće", 14.8)]
    guess = [["na", 6.0, 6.3], ["našoj", 6.3, 6.8], ["kanali.", 6.8, 8.5], ["Iscijedimo", 8.7, 9.4], ["naranču.", 9.4, 10.0], ["Dodajemo", 13.7, 14.4], ["voće.", 14.4, 15.0]]
    out, score = wt.exact(sound(said, 20), guess, LETTERS)
    assert starts(out)[3:] == pytest.approx([at - wt.LATE for _, at in said], abs=0.03)
    assert max(score[:3]) < wt.UNHEARD < wt.SURE < min(score[3:])


def test_a_word_it_does_not_hear_moves_with_its_sentence_and_a_strange_sound_changes_nothing():
    said = [("još", 2.0), ("malo", 2.5), ("narezati", 3.0)]
    out, score = wt.exact(sound(said, 8), [["još", 1.6, 2.0], ["malo", 2.1, 2.5], ["narezati", 2.6, 3.2], ["oraškov.", 3.5, 4.1]], LETTERS)
    assert out[3][1] == pytest.approx(3.5 + 0.35, abs=0.12) and score[3] < wt.UNHEARD
    assert wt.exact(sound([], 8), [["ništa", 1.0, 1.4], ["ovdje", 1.4, 1.8]], LETTERS)[0] is None, "then Whisper's times stay"


def test_a_word_stays_in_one_piece_and_near_the_place_where_it_was_heard():
    """"malo" was found with its last letter in a noise six seconds later, and once altogether in a noise."""
    p = sound([("malo", 3.0)], 16)
    p[int(9 / wt.STEP), LETTERS["o"]] = 0.0                                                # an "o" in a clatter
    out, _ = wt.exact(p, [["malo.", 2.6, 3.0]], LETTERS)
    assert out[0][1] == pytest.approx(3.0 - wt.LATE, abs=0.03) and out[0][2] < 3.6
    far = sound([("malo", 14.0)], 16)
    assert wt.exact(far, [["malo.", 2.6, 3.0]], LETTERS)[0] is None, "eleven seconds away is another sound"


def test_a_lone_letter_is_not_found_in_a_noise_seconds_away():
    """In the fruit cake "U jaja dodajemo" stood on the screen as "U", and five seconds later "jaja dodajemo"."""
    p = sound([("ponovno", 2.0), ("u", 4.0), ("jaja", 9.0), ("dodajemo", 9.6)], 14)       # that "u" is the mixer
    out, _ = wt.exact(p, [["Ponovno.", 1.9, 2.5], ["U", 8.7, 8.8], ["jaja", 8.9, 9.3], ["dodajemo", 9.5, 10.1]], LETTERS)
    assert 8.6 < out[1][1] < out[2][1] == pytest.approx(9.0 - wt.LATE, abs=0.03)


def test_a_word_that_was_heard_is_not_dragged_away_by_one_that_was_not():
    said = [("jedan", 9.0), ("dva", 10.0), ("tri", 11.0), ("kolač", 13.0)]
    guess = [["jedan", 9.0, 9.4], ["dva", 10.0, 10.3], ["tri", 11.0, 11.3], ["kolač", 12.0, 12.3], ["oraščićima", 12.1, 12.6], ["pa", 12.6, 12.8]]
    out, score = wt.exact(sound(said, 16), guess, LETTERS)
    assert out[3][1] == pytest.approx(13.0 - wt.LATE, abs=0.03) and out[3][1] < out[4][1] < out[5][1] and score[4] < wt.UNHEARD
    # and with hardly any room between two that were heard, the others share it
    said = [("dodamo", 1.0), ("jaja", 2.0), ("dobro", 3.0), ("kolač", 3.5), ("sočan", 4.5), ("malo", 5.5)]
    guess = [["dodamo", 1.0, 1.4], ["jaja", 2.0, 2.3], ["dobro", 3.0, 3.3], ["xx", 2.9, 3.0], ["yy", 2.9, 3.0], ["kolač", 3.5, 3.9], ["sočan", 4.5, 4.9], ["malo.", 5.5, 5.8]]
    out, _ = wt.exact(sound(said, 8), guess, LETTERS)
    assert [starts(out)[k] for k in (0, 1, 2, 5, 6, 7)] == pytest.approx([at - wt.LATE for _, at in said], abs=0.03) and starts(out) == sorted(starts(out))


def test_words_it_hears_badly_begin_where_her_voice_does():
    """Three captions of the fruit cake came up to half a second early (26 Dec 2026): "iscijedimo", of which it hears "i jedimo", "izmutimo
    ponovno" over the mixer, and "Jako fino" with a full mouth."""
    said = [("dodajemo", 1.0), ("suho", 1.7), ("voće", 2.1), ("jedimo", 5.5), ("naranču", 6.0), ("dako", 12.0)]
    words = [["Dodajemo", 0.9, 1.4], ["suho", 1.6, 1.9], ["voće.", 2.0, 2.4], ["Iscijedimo", 4.8, 5.7], ["naranču.", 5.9, 6.4], ["Jako", 11.5, 12.1], ["fino.", 12.1, 12.4]]
    out, _ = wt.exact(sound(said, 15), words, LETTERS)
    at = {w: s for w, s, _ in out}
    assert 5.1 < at["Iscijedimo"] < 5.5 and at["naranču."] == pytest.approx(5.95, abs=0.03)
    assert at["Jako"] == pytest.approx(11.95, abs=0.05) and at["Jako"] < at["fino."] < 12.7


def test_a_sentence_that_is_set_aside_costs_its_neighbourhood_not_the_whole_recording(monkeypatch):
    """Six phrases nobody said in ten minutes: the whole of it used to be laid again for every one, and twenty minutes took four."""
    said, guess = [], []
    for m in range(10):
        t = 60.0 * m
        said += [("dodajemo", t + 5), ("voće", t + 6), ("miješamo", t + 40), ("polako", t + 41)]
        guess += [["Dodajemo", t + 4.9, t + 5.5], ["voće.", t + 5.9, t + 6.3]]
        if m < 6: guess += [["Pratite", t + 20, t + 20.5], ["kanal.", t + 20.5, t + 21]]
        guess += [["Miješamo", t + 39.9, t + 40.5], ["polako.", t + 40.9, t + 41.4]]
    laid, path = [], wt.path
    monkeypatch.setattr(wt, "path", lambda logp, *a, **k: laid.append(len(logp)) or path(logp, *a, **k))
    out, score = wt.exact(sound(said, 600), guess, LETTERS)
    assert [w[1] for w, x in zip(out, score) if x > wt.SURE] == pytest.approx([at - wt.LATE for _, at in said], abs=0.03)
    assert sum(x < wt.UNHEARD for x in score) == 12 and sum(laid) * wt.STEP < 3 * 600


def test_what_was_written_twice_goes_and_small_words_stay():
    words = ["Promiješamo.", "Promiješamo.", "u", "frižideru", "u", "kutiji."]
    assert wt.doubled(words, [-0.0, -6.1, -0.2, -0.4, -7.1, -1.3], {0}) == wt.doubled(words, [-0.0, -6.1, -0.2, -0.4, -7.1, -1.3], {1}) == {1}


def test_what_she_says_twice_herself_stays():
    """"Moramo ga ovako dobro dobro pritisnuti", and a clatter over the second one: heard badly is not written twice."""
    words = ["ovako", "dobro", "dobro", "pritisnuti."]
    assert wt.doubled(words, [-0.1, -0.0, -5.5, -0.2], set()) == set()


# ---------------------------------------------------------------- E42: a correction keeps the times of her words
def test_a_corrected_sentence_keeps_the_times_of_its_words():
    """One correction of 43 words, to take out commas, spread them evenly over 24 s."""
    mv = editor()
    said = [["Prije,", 3.0, 3.3], ["nekoliko,", 3.4, 3.9], ["desetljeća,", 4.0, 4.7], ["jedno,", 9.0, 9.4], ["je,", 9.4, 9.5], ["istraživanje,", 9.6, 10.3]]
    out = mv.corrected(said, ["Prije", "nekoliko", "desetljeća,", "jedno", "je", "istraživanje"])
    assert [w[0] for w in out] == ["Prije", "nekoliko", "desetljeća,", "jedno", "je", "istraživanje"]
    assert starts(out) == [3.0, 3.4, 4.0, 9.0, 9.4, 9.6]


def test_new_words_share_only_the_time_of_what_they_replace():
    mv = editor()
    said = [["Kolač", 1.0, 1.4], ["se", 1.4, 1.5], ["izbjegao,", 1.6, 2.2], ["sad", 5.0, 5.2]]
    assert starts(mv.corrected(said, ["Kolač", "se", "ispekao,", "sad"])) == [1.0, 1.4, 1.6, 5.0]
    out = mv.corrected([["suhe", 1.0, 1.4], ["sastojke", 1.5, 2.1], ["šećer", 9.0, 9.4]], ["Suhe", "sastojke", "pomiješamo,", "šećer"])
    assert starts(out)[:2] == [1.0, 1.5] and 2.1 <= out[2][1] < out[2][2] <= 9.0 and out[3][1] == 9.0
    assert mv.corrected(said, []) == []


# ---------------------------------------------------------------- E41: one clock
@pytest.fixture
def phone(tmp_path):
    """A recording as her phone writes it: clicks at 1, 3 and 5 s, and 0.3 s of sound lost at 2 s, which only the time stamps know."""
    if not shutil.which("ffmpeg"):
        pytest.skip("no ffmpeg")
    x = np.zeros(6 * 48000, np.float32)
    for at in (1, 3, 5):
        x[at * 48000:at * 48000 + 480] = 0.8
    (tmp_path / "x.f32").write_bytes(x.tobytes())
    f = tmp_path / "phone.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=green:s=108x192:r=30:d=6", "-f", "f32le", "-ar", "48000", "-ac", "1", "-i",
                    str(tmp_path / "x.f32"), "-af", "asetnsamples=n=480:p=0,aselect='not(between(t,1.995,2.285))'", "-c:v", "libx264", "-c:a", "aac", str(f)], check=True)
    raw = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", str(f), "-af", "asetpts=N/SR/TB", "-ar", "16000", "-ac", "1", "-f", "f32le", "-"],
                                       capture_output=True, check=True).stdout, np.float32)
    if len(raw) / 16000 > 5.85:
        pytest.skip("this ffmpeg fills the hole while it encodes")
    return f


def clicks(a):
    loud = np.flatnonzero(np.abs(a) > 0.2) / 16000
    return [float(loud[0])] + [float(b) for x, b in zip(loud, loud[1:]) if b - x > 0.5]


def test_a_sample_is_where_its_second_is(phone):
    assert clicks(editor().pcm(str(phone))) == pytest.approx([1, 3, 5], abs=0.02)


def test_joined_clips_run_on_one_clock_with_their_picture(phone, tmp_path, monkeypatch):
    mv = editor()
    monkeypatch.setattr(mv, "W", 108), monkeypatch.setattr(mv, "H", 192)
    out = tmp_path / "src.mp4"
    mv.join(str(out), [str(phone), str(phone)])
    assert clicks(mv.pcm(str(out))) == pytest.approx([1, 3, 5, 7, 9, 11], abs=0.06)
    stamps = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries", "packet=pts", "-of", "csv=p=0", str(out)],
                            capture_output=True, text=True).stdout.replace(",", " ").split()
    steps = {b - a for a, b in zip(*(lambda v: (v, v[1:]))(sorted(map(int, stamps))))}
    assert steps == {1024}, "no hole is left for a later step to lose"
    clips = json.loads((tmp_path / "work" / "clips.json").read_text(encoding="utf-8"))
    assert [(c["n"], c["s"], c["e"]) for c in clips] == [(1, 0.0, 6.0), (2, 6.0, 12.0)], "where she finishes is looked for at the end of every clip"


# ---------------------------------------------------------------- what the editor does with it
def job(tmp_path, monkeypatch, words, regions):
    mv = editor()
    monkeypatch.chdir(tmp_path)
    (tmp_path / "work").mkdir()
    (tmp_path / "work" / "regions.json").write_text(json.dumps({"threshold": -48, "noise_floor": -59, "regions": regions, "duration": 12}))
    (tmp_path / "work" / "tr.json").write_text(json.dumps([{"text": "", "words": [{"w": w, "s": s, "e": e, "p": 0.9} for w, s, e in words]}]))
    return mv, {"src": "src.mp4", "start": 0.0, "end": 12.0, "clean_regions": False}


def test_with_the_second_model_the_captions_stand_on_her_voice(tmp_path, monkeypatch):
    """The noise of the kitchen begins at 0.5 s and she at 2: without it the first caption came with the noise."""
    words = [("Ovo", 1.0, 1.3), ("je", 1.3, 1.5), ("kolač.", 1.5, 2.0)]
    mv, cfg = job(tmp_path, monkeypatch, words, [[0.5, 4.0]])
    assert mv.Edit(cfg).timed[0][1] == pytest.approx(0.5), "as it was, and still is without the model"
    heard = sound([("ovo", 2.0), ("je", 2.4), ("kolač", 2.7)], 12)
    monkeypatch.setattr(mv, "heard", lambda src: heard)
    monkeypatch.setitem(wt._loaded, "m", None), monkeypatch.setitem(wt._loaded, "v", LETTERS)
    assert starts(mv.Edit(cfg).timed) == pytest.approx([1.95, 2.35, 2.65], abs=0.03)


def test_under_a_hood_her_cleaned_voice_is_asked(tmp_path, monkeypatch, capsys):
    """Even noise a little louder than her: 21 of 43 words are heard in the recording, 26 in the cleaned voice. The captions stood on
    Whisper's guesses then, and the finished video was refused for it."""
    mv = editor()
    monkeypatch.chdir(tmp_path)
    (tmp_path / "work").mkdir()
    guess = [("Danas", 1.0, 1.6), ("pijemo", 1.6, 2.3), ("vodu", 2.3, 2.9), ("polako.", 2.9, 3.8)]
    (tmp_path / "work" / "tr.json").write_text(json.dumps([{"text": "", "words": [{"w": w, "s": s, "e": e, "p": 1} for w, s, e in guess]}]))
    (tmp_path / "work" / "regions.json").write_text(json.dumps({"regions": [[1.0, 3.8]]}))
    clean = sound([("danas", 1.35), ("pijemo", 2.05), ("vodu", 2.75), ("polako", 3.15)], 6)
    monkeypatch.setattr(mv, "heard", lambda src, known=None: clean if src == "work/voice.wav" else sound([], 6))
    monkeypatch.setitem(wt._loaded, "m", None), monkeypatch.setitem(wt._loaded, "v", LETTERS)
    e = mv.Edit({"src": "src.mp4", "start": 0.0, "end": 5.0, "clean_regions": False, "voice_advance": 0.05})
    assert not e.exact
    e.hear_cleaned()                                      # there is no cleaned voice yet
    assert starts(e.TW) == pytest.approx([1.0, 1.6, 2.3, 2.9], abs=0.01)
    (tmp_path / "work" / "voice.wav").write_bytes(b"x")
    e.hear_cleaned()                                      # 0.05 s of its beginning are left out in the mix
    assert starts(e.TW) == pytest.approx([1.35 - wt.LATE - 0.05, 2.05 - wt.LATE - 0.05, 2.75 - wt.LATE - 0.05, 3.15 - wt.LATE - 0.05], abs=0.03)
    assert "PIJEMO" in (tmp_path / "work" / "subs.ass").read_text(encoding="utf-8")


def test_nothing_is_listened_to_twice_when_the_pieces_are_put_in_another_order(monkeypatch):
    """`plan` after `assemble` waited for the whole recording to be heard again, and Hermes for `plan`."""
    mv = editor()
    monkeypatch.setitem(wt._loaded, "m", None), monkeypatch.setitem(wt._loaded, "v", LETTERS)
    L = sound([("prvo", 1.0), ("drugo", 5.0), ("buka", 8.0)], 10)
    out = mv.heard_in_pieces(L, [{"s": 4.5, "e": 6.5, "speed": 1.0, "at": 0.0, "dur": 2.0}, {"s": 7.5, "e": 9.5, "speed": 4.0, "at": 2.0, "dur": 0.5},
                                 {"s": 0.5, "e": 2.0, "speed": 1.0, "at": 2.5, "dur": 1.5}])
    words, score = wt.exact(out, [["drugo", 0.3, 0.8], ["prvo.", 2.7, 3.2]], LETTERS)
    assert starts(words) == pytest.approx([0.5 - wt.LATE, 3.0 - wt.LATE], abs=0.03) and min(score) > wt.SURE
    assert (out[int(2.05 / wt.STEP):int(2.45 / wt.STEP)].argmax(-1) == LETTERS["[PAD]"]).all(), "what was sped up says nothing"


def test_the_transcript_says_what_nobody_hears(tmp_path, monkeypatch, capsys):
    mv = editor()
    monkeypatch.chdir(tmp_path)
    (tmp_path / "work").mkdir()
    heard = sound([("kolač", 1.0), ("se", 1.5), ("ispekao", 1.8), ("malo", 5.0), ("hladiti", 5.5)], 9)
    monkeypatch.setattr(mv, "heard", lambda src: heard)
    monkeypatch.setitem(wt._loaded, "m", None), monkeypatch.setitem(wt._loaded, "v", LETTERS)
    seg = lambda *ws: {"text": "", "words": [{"w": w, "s": s, "e": s + 0.3, "p": 0.9} for w, s in ws]}
    out = mv.timed("src.mp4", [seg(("Kolač", 0.7), ("se", 1.2), ("izbjegao.", 1.5)), seg(("Malo", 4.8), ("hladiti.", 5.2))])
    p = {w["w"]: w["p"] for s in out for w in s["words"]}
    assert p["izbjegao."] < 0.1 and p["Kolač"] == p["hladiti."] == 0.9
    second = json.loads((tmp_path / "work" / "second.json").read_text(encoding="utf-8"))
    assert [(x["whisper"], x["second"]) for x in second] == [("Kolač se izbjegao.", "kolačseispekao")]


@pytest.mark.parametrize("captions,reason", [
    ({"median_ms": -30, "far": 2, "words": 200, "worst": []}, ""),
    ({"median_ms": -528, "far": 123, "words": 170, "worst": ["orahe -3920"]}, "528 ms prije nje"),
    ({"median_ms": 60, "far": 64, "words": 214, "worst": ["srca. 1480"]}, "64 od 214 riječi"),
    ({}, "")])
def test_the_gate_refuses_captions_that_run_away_from_her_voice(tmp_path, captions, reason):
    from pipeline import gate
    (tmp_path / "work").mkdir()
    (tmp_path / "work" / "sync.json").write_text(json.dumps({"offsets_ms": [-5, -5, -5], "median_ms": -5, "captions": captions}))
    got = gate.sync_reasons(tmp_path)
    assert (reason in got[0] and len(got) == 1) if reason else got == []


def test_hermes_reads_what_the_second_model_hears(tmp_path):
    from pipeline import stages
    (tmp_path / "work").mkdir()
    assert stages._second_opinion(tmp_path) == []
    (tmp_path / "work" / "second.json").write_text(json.dumps([{"s": 240.0, "e": 241.3, "whisper": "Kolač se izbjegao,", "second": "kolač se ispekao"},
                                                               {"s": 95.9, "e": 98.3, "whisper": "Hvala što pratite kanal.", "second": ""}]))
    said = "\n".join(stages._second_opinion(tmp_path))
    assert "kolač se ispekao" in said and '"Hvala što pratite kanal.", second model "(nothing)"' in said


# ---------------------------------------------------------------- the model itself
def test_a_damaged_model_is_fetched_again_and_a_broken_off_download_leaves_nothing(tmp_path, monkeypatch):
    """A power cut right after the download leaves a file of the right name with nothing in it; `fetch` used to be content with that."""
    from types import ModuleType
    monkeypatch.setenv("MAMA_ALIGN_MODEL", str(tmp_path / "align")), monkeypatch.setattr(wt, "_loaded", {})
    (tmp_path / "align").mkdir(), (tmp_path / "align.part").mkdir()
    (tmp_path / "align" / "model.bin").write_bytes(b""), (tmp_path / "align" / "letters.json").write_text(json.dumps(LETTERS))
    (tmp_path / "align.part" / "model.safetensors").write_bytes(b"half of it, the power went")
    asked = []
    hub = ModuleType("huggingface_hub")
    hub.hf_hub_download = lambda repo, name, revision, local_dir: asked.append(name) or (Path(local_dir) / name).write_text("new")

    def convert(source, dest):
        assert sorted(f.name for f in Path(source).iterdir()) == ["config.json", "model.safetensors", "vocab.json"], "nothing old among it"
        Path(dest).mkdir(), (Path(dest) / "model.bin").write_text("whole"), (Path(dest) / "letters.json").write_text(json.dumps(LETTERS))
    monkeypatch.setitem(sys.modules, "huggingface_hub", hub), monkeypatch.setattr(wt, "convert", convert)
    assert wt.ready() and not wt.works()
    wt.fetch()
    assert (tmp_path / "align" / "model.bin").read_text() == "whole" and len(asked) == 3 and not (tmp_path / "align.part").exists()
    monkeypatch.setattr(wt, "listen", lambda s: None)
    wt.fetch()
    assert len(asked) == 3, "it works: nothing is downloaded"

    def broken(*a, **k): raise OSError("no network")
    hub.hf_hub_download = broken
    monkeypatch.setattr(wt, "works", lambda: False)
    with pytest.raises(OSError): wt.fetch()
    assert not (tmp_path / "align.part").exists() and (tmp_path / "align" / "model.bin").read_text() == "whole"


def test_the_letters_are_read_without_the_model(tmp_path, monkeypatch):
    """Every look at the timeline used to load the whole model, 700 MB, only for the list of its letters."""
    monkeypatch.setenv("MAMA_ALIGN_MODEL", str(tmp_path)), monkeypatch.setattr(wt, "_loaded", {})
    (tmp_path / "letters.json").write_text(json.dumps(LETTERS), encoding="utf-8")
    assert wt.letters() == LETTERS and "m" not in wt._loaded
