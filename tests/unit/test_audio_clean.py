"""E25, E26: the voice is cleaned as hard as the recording needs, the music starts where it is full, and the gate holds
a video whose pauses still carry the room or whose first seconds have no music. Real audio through ffmpeg, as the editor."""
import json
import os
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "server" / "editor"))
sys.path.insert(0, str(ROOT / "server"))
import mama_video as m  # noqa: E402
from pipeline import gate  # noqa: E402

SR = 48000


def wav(path: Path, x: np.ndarray, sr: int = SR) -> Path:
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(sr), "-ac", "1", "-i", "-", "-c:a", "pcm_s16le", str(path)],
                   input=x.astype(np.float32).tobytes(), check=True)
    return path


def speech_like(seconds: float, level: float, hum: float, seed: int = 1) -> tuple[np.ndarray, list]:
    """Bursts of a voiced tone (0.8 s on, 0.6 s off) over a 200 Hz room hum: the shape of the baby recording."""
    rng = np.random.default_rng(seed)
    t = np.arange(int(seconds * SR)) / SR
    x = hum * (np.sin(2 * np.pi * 200 * t) + 0.3 * rng.standard_normal(len(t)))
    regs, s = [], 0.3
    while s + 0.8 < seconds:
        k = (t >= s) & (t < s + 0.8)
        x[k] += level * (np.sin(2 * np.pi * 180 * t[k]) + 0.5 * np.sin(2 * np.pi * 900 * t[k]) + 0.2 * np.sin(2 * np.pi * 2400 * t[k]))
        regs.append([s, s + 0.8]); s += 1.4
    return x, regs


def test_a_quiet_recording_gets_the_strong_chain_and_a_clear_one_the_light(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "work").mkdir()
    quiet, regs = speech_like(12, level=0.012, hum=0.001)
    clear, _ = speech_like(12, level=0.05, hum=0.0006)
    chain, a = m.voice_chain(str(wav(tmp_path / "q.wav", quiet)), regs, -60.0)
    assert a["snr_db"] < m.CLEAN_SNR and (a["clean"] == "strong") == m.has_filter("arnndn")
    if a["clean"] == "strong":
        assert "arnndn=m=work/rnnoise.rnnn" in chain and (tmp_path / "work" / "rnnoise.rnnn").exists()
    chain, a = m.voice_chain(str(wav(tmp_path / "c.wav", clear)), regs, -60.0)
    assert a["snr_db"] >= m.CLEAN_SNR and a["clean"] == "light" and "arnndn" not in chain
    assert "agate=threshold=" in chain, "both chains close the pauses under the measured floor"


def test_pause_gap_tells_a_hummy_voice_from_a_clean_one(tmp_path):
    hummy, _ = speech_like(12, level=0.2, hum=0.02)
    clean, _ = speech_like(12, level=0.2, hum=0.0005)
    assert m.pause_gap(str(wav(tmp_path / "h.wav", hummy))) < m.PAUSE_GAP_MIN
    assert m.pause_gap(str(wav(tmp_path / "c.wav", clean))) >= m.PAUSE_GAP_MIN


def test_the_music_starts_where_the_track_is_full(tmp_path):
    t = np.arange(40 * SR) / SR
    level = np.where(t < 6, 0.02, 0.2)                      # a soft six second intro, like Leva, Eternity
    x = level * np.sin(2 * np.pi * 330 * t)
    off, edge = m.music_start(str(wav(tmp_path / "m.wav", x)))
    assert 5.0 <= off <= 7.0 and edge >= -m.MUSIC_FULL_DB
    full = 0.2 * np.sin(2 * np.pi * 330 * t)
    assert m.music_start(str(wav(tmp_path / "f.wav", full)))[0] == 0.0, "a track that is full from the start is not cut"


def test_the_gate_holds_hum_in_the_pauses_and_a_silent_start(tmp_path):
    (tmp_path / "work").mkdir()
    (tmp_path / "config.json").write_text("{}", encoding="utf-8")
    path = tmp_path / "work" / "audio.json"
    later = time.time() + 5

    def write(a):
        path.write_text(json.dumps(a), encoding="utf-8")
        os.utime(path, (later, later))

    write({"pause_gap_db": 22.4, "clean": "light", "snr_db": 22.1, "music_start_vs_body_db": -9.0})
    reasons = gate.audio_reasons(tmp_path)
    assert len(reasons) == 2 and "22 dB" in reasons[0] and "glazba" in reasons[1]
    write({"pause_gap_db": 44.6, "clean": "strong", "snr_db": 22.1, "music_start_vs_body_db": -1.0})
    assert gate.audio_reasons(tmp_path) == []
    write({"pause_gap_db": 22.4, "clean": "light", "snr_db": 22.1, "music_start_vs_body_db": -9.0})
    os.utime(path, (1, 1))
    assert gate.audio_reasons(tmp_path) == [], "measured on an older config: not this video"
    assert gate.PAUSE_GAP_MIN == m.PAUSE_GAP_MIN


def test_the_rnnoise_model_ships_with_the_editor():
    assert Path(m.RNNOISE).is_file() and Path(m.RNNOISE).read_bytes().startswith(b"rnnoise-nu model file")
