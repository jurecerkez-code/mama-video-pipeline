"""E15: every cut sits on the frame grid, so the video keeps exactly as many frames as the audio has seconds * FPS.
Before E15 the select filter dropped about one frame per cut and the picture ran 0.56 s ahead of the voice after 37 cuts
(12 Dec 2026, acne video). No ffmpeg needed: the timeline is built from a fake transcript and regions."""
import importlib.util
import json
import math
from pathlib import Path

import pytest

pytest.importorskip("numpy")
EDITOR = Path(__file__).resolve().parents[2] / "server" / "editor" / "mama_video.py"


def editor():
    spec = importlib.util.spec_from_file_location("mama_video_e15", EDITOR)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def timeline(tmp_path, monkeypatch):
    mv = editor()
    monkeypatch.chdir(tmp_path)
    (tmp_path / "work").mkdir()
    # 37 speech regions with odd, off grid edges and pauses long enough to be cut
    regions, words, t = [], [], 2.013
    for k in range(37):
        s, e = t, t + 1.37 + 0.011 * k
        regions.append([s, e])
        words.append({"w": f"rijec{k}.", "s": s + 0.05, "e": e - 0.05, "p": 0.99})
        t = e + 0.71 + 0.007 * k
    (tmp_path / "work" / "regions.json").write_text(json.dumps({"threshold": -48, "noise_floor": -59, "regions": regions, "duration": t}))
    (tmp_path / "work" / "tr.json").write_text(json.dumps([{"text": "", "words": words}]))
    cfg = {"src": "src.mp4", "start": 2.0, "end": t - 0.3, "clean_regions": False}
    return mv, mv.Edit(cfg)


def test_cuts_sit_on_the_frame_grid(tmp_path, monkeypatch):
    mv, ed = timeline(tmp_path, monkeypatch)
    assert len(ed.iv) > 30
    for s, e in ed.iv:
        assert abs(s * mv.FPS - round(s * mv.FPS)) < 1e-6 and abs(e * mv.FPS - round(e * mv.FPS)) < 1e-6


def test_video_frames_match_audio_length(tmp_path, monkeypatch):
    """The render's select keeps frames s*FPS .. e*FPS-1 of every interval; their count must equal DUR * FPS."""
    mv, ed = timeline(tmp_path, monkeypatch)
    frames = 0
    for s, e in ed.iv:
        lo, hi = s - 0.25 / mv.FPS, e - 0.75 / mv.FPS          # the bounds render() passes to between()
        frames += math.floor(hi * mv.FPS + 1e-9) - math.ceil(lo * mv.FPS - 1e-9) + 1
    assert frames == round(ed.DUR * mv.FPS)


def test_default_music_level_and_voice_advance():
    mv = editor()
    assert mv.MUSIC_LUFS == -24.5 and mv.VOICE_ADVANCE == 0.05
