"""E30, E31, E33 and the clip by clip join of E32: what the fruit cake of 22 Dec 2026 (2:57, five clips) showed."""
import subprocess
import sys
from pathlib import Path

import numpy as np
from scipy.io import wavfile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "server" / "editor"))
import mama_video as m  # noqa: E402

R = 8000


def track(path: Path, seconds: int, bar: float = 4.0) -> np.ndarray:
    """A track that repeats every `bar * 4` seconds (four chords) and fades out at its end, like real music."""
    t = np.arange(seconds * R) / R
    chord = np.array([220, 262, 294, 330])[(t // bar).astype(int) % 4]
    x = 0.3 * np.sin(2 * np.pi * chord * t) * (0.6 + 0.4 * np.exp(-(t % 0.5) * 8))
    x[-3 * R:] *= np.linspace(1, 0, 3 * R)
    wavfile.write(path, R, (np.stack([x, x], 1) * 32767).astype(np.int16))
    return x


def test_a_short_track_lasts_as_long_as_the_video(tmp_path):
    f = tmp_path / "music.wav"
    x = track(f, 100)
    assert m.longer_music(str(f), 177) >= 177
    _, y = wavfile.read(f)
    y = y[:, 0].astype(float) / 32768
    level = [np.sqrt((y[i:i + R] ** 2).mean()) for i in range(0, len(y) - 4 * R, R)]
    assert min(level) > 0.5 * float(np.median(level)), "no silent second before the track's own ending"
    assert np.allclose(y[-R:], x[-R:], atol=1e-3), "the video still ends on the track's own ending"


def test_a_track_that_is_long_enough_is_not_touched(tmp_path):
    f = tmp_path / "music.wav"
    track(f, 60)
    before = f.read_bytes()
    assert m.longer_music(str(f), 40) == 60 and f.read_bytes() == before


def test_the_encoder_adds_no_burst_to_a_sharp_click():
    assert m.AAC == ["-c:a", "aac", "-aac_pns", "0", "-aac_tns", "0"]
    code = Path(m.__file__).read_text(encoding="utf-8")
    assert code.count('"-c:a", "aac"') == 1, "every encode in the editor goes through AAC (E31)"


def test_join_turns_back_only_the_named_clips(tmp_path):
    clips = []
    for i in range(2):      # left half white, right half black
        c = tmp_path / f"{i}.mp4"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=white:s=540x960:r=30:d=0.5", "-f", "lavfi", "-i",
                        "color=black:s=540x960:r=30:d=0.5", "-f", "lavfi", "-i", "sine=440:d=0.5", "-filter_complex", "[0:v][1:v]hstack,pad=1080:1920[v]",
                        "-map", "[v]", "-map", "2:a", str(c)], check=True)
        clips.append(str(c))
    subprocess.run([sys.executable, m.__file__, "join", "--hflip=2", "src.mp4", *clips], cwd=tmp_path, check=True, capture_output=True)

    def left_is_white(t):
        raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(t), "-i", "src.mp4", "-frames:v", "1", "-vf", "scale=8:8", "-f", "rawvideo",
                              "-pix_fmt", "gray", "-"], cwd=tmp_path, capture_output=True).stdout
        f = np.frombuffer(raw, np.uint8).reshape(8, 8)
        return f[1, 1] > 200 and f[1, 6] < 60
    assert left_is_white(0.2) and not left_is_white(0.7)


def test_notes_leave_the_bowl_free(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "work").mkdir()
    ed = m.Edit.__new__(m.Edit)
    ed.c = {"title": "KOLAČ", "notes_y": 1365, "notes": [{"t": 1, "dur": 2, "text": "3 JAJA"}, {"t": 4, "dur": 2, "text": "170 °C", "y": 470}]}
    ed.TW, ed.DUR, ed.iv = [("Umutimo", 0.5, 1.0), ("jaja.", 1.0, 1.5)], 10.0, [[0.0, 10.0]]
    ed.subs()
    notes = [ln for ln in (tmp_path / "work" / "subs.ass").read_text(encoding="utf-8").splitlines() if ",Note," in ln and ln.startswith("Dialogue")]
    assert r"\an8\pos(540,1365)" in notes[0] and r"\an8\pos(540,470)" in notes[1]
