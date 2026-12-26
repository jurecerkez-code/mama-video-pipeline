"""E18: a piece whose picture comes from another clip while the sound keeps playing from the talk.

The approved srce video does exactly this: the 18 s b-roll of hands, a bottle and a spoon, 9.00 to 13.90,
over the talk's 10.80 to 15.70. Two synthetic clips prove it: the talk is blue with a tone, the insert is
red with silence, so the colour says which picture played and the volume says which sound played.
"""
import importlib.util
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
EDITOR = ROOT / "server" / "editor" / "mama_video.py"
PY = next((p for p in (ROOT / "server" / "editor" / ".venv" / "Scripts" / "python.exe",
                       ROOT / "server" / "editor" / ".venv" / "bin" / "python", ROOT / "server" / ".venv" / "bin" / "python") if p.exists()), None)
# For weeks these tests were skipped everywhere but on Jure's laptop, because only he has the first folder.
PY = PY or (sys.executable if importlib.util.find_spec("numpy") and importlib.util.find_spec("PIL") else None)

pytestmark = pytest.mark.skipif(PY is None or not shutil.which("ffmpeg"), reason="no numpy, PIL or ffmpeg here")


def sh(*args) -> None:
    subprocess.run([str(a) for a in args], check=True, capture_output=True)


@pytest.fixture()
def clips(tmp_path: Path) -> Path:
    base = tmp_path / "base"
    (base / "work").mkdir(parents=True)
    sh("ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=blue:s=270x480:r=30:d=10",
       "-f", "lavfi", "-i", "sine=frequency=440:sample_rate=48000:duration=10", "-shortest",
       "-c:v", "libx264", "-crf", "24", "-pix_fmt", "yuv420p", "-c:a", "aac", base / "src.mp4")
    sh("ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=red:s=270x480:r=30:d=8",
       "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-t", "8", "-c:v", "libx264", "-crf", "24",
       "-pix_fmt", "yuv420p", "-c:a", "aac", base / "ins.mp4")
    (base / "work" / "tr.json").write_text(json.dumps([{"text": "", "words": [
        {"w": "prva", "s": 1.2, "e": 1.5}, {"w": "druga", "s": 4.5, "e": 4.9}]}]), encoding="utf-8")
    (base / "work" / "regions.json").write_text(json.dumps({"threshold": -50, "noise_floor": -70,
                                                            "regions": [[1.1, 6.0]], "duration": 10.0}),
                                                encoding="utf-8")
    return base


def colour(path: Path, t: float) -> tuple:
    out = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-ss", str(t), "-i", str(path), "-frames:v", "1",
                          "-vf", "scale=1:1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                         check=True, capture_output=True).stdout
    return tuple(out[:3])


def mean_volume(path: Path, start: float, dur: float) -> float:
    out = subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-ss", str(start), "-t", str(dur), "-i", str(path),
                          "-af", "volumedetect", "-f", "null", "-"], capture_output=True, text=True).stderr
    line = [x for x in out.splitlines() if "mean_volume" in x][-1]
    return float(line.split("mean_volume:")[1].split("dB")[0])


def test_an_insert_plays_its_own_picture_over_the_talk_s_sound(clips: Path, tmp_path: Path):
    out = tmp_path / "out"
    pieces = [{"talk": [1, 3]}, {"talk": [4, 6], "insert": {"src": str(clips / "ins.mp4"), "from": 0, "to": 2,
                                                            "hflip": False}}]
    r = subprocess.run([str(PY), str(EDITOR), "assemble", str(clips), str(out), json.dumps(pieces)],
                       capture_output=True, text=True, cwd=str(ROOT / "server" / "editor"))
    assert r.returncode == 0, r.stderr[-800:]
    mov = out / "src.mov"
    assert colour(mov, 1.0)[2] > 200, "the first piece is the talk, blue"
    assert colour(mov, 3.2)[0] > 200, "the second piece takes its picture from the insert, red"
    assert mean_volume(mov, 2.3, 1.0) > -40, "and its sound from the talk, not the insert's silence"
    tr = json.loads((out / "work" / "tr.json").read_text(encoding="utf-8"))
    assert [w["w"] for w in tr[0]["words"]] == ["prva", "druga"], "the transcript moved with the talk"


def test_an_insert_shorter_than_its_talk_span_is_refused(clips: Path, tmp_path: Path):
    out = tmp_path / "out2"
    pieces = [{"talk": [4, 8], "insert": {"src": str(clips / "ins.mp4"), "from": 0, "to": 2}}]
    r = subprocess.run([str(PY), str(EDITOR), "assemble", str(clips), str(out), json.dumps(pieces)],
                       capture_output=True, text=True, cwd=str(ROOT / "server" / "editor"))
    assert r.returncode != 0 and "moraju biti jednaki" in (r.stdout + r.stderr)


def test_a_sped_piece_is_shorter_and_quieter_and_the_words_after_it_follow(clips: Path, tmp_path: Path):
    """E10: the jetrica video has nine pieces at 2x to 5x; the captions must not stay where they were."""
    out = tmp_path / "out3"
    pieces = [{"talk": [1, 3]}, {"talk": [6, 8], "speed": 2}, {"talk": [4, 5.5]}]
    r = subprocess.run([str(PY), str(EDITOR), "assemble", str(clips), str(out), json.dumps(pieces)],
                       capture_output=True, text=True, cwd=str(ROOT / "server" / "editor"))
    assert r.returncode == 0, r.stderr[-800:]
    mov = out / "src.mov"
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                                str(mov)], capture_output=True, text=True).stdout)
    assert abs(dur - 4.5) < 0.1, "2 s and 1.5 s at 1x plus 2 s at 2x is 4.5 s"
    words = json.loads((out / "work" / "tr.json").read_text(encoding="utf-8"))[0]["words"]
    assert abs(words[1]["s"] - 3.5) < 0.05, f"the word at 4.5 s of the source lands at 3.5 s, not {words[1]['s']}"
    assert mean_volume(mov, 2.2, 0.6) < mean_volume(mov, 0.3, 0.6) - 4, "the sped sound is dropped, not just faster"


def test_a_speed_piece_keeps_whole_frames_so_the_concat_does_not_drift(clips: Path, tmp_path: Path):
    out = tmp_path / "out4"
    pieces = [{"talk": [6, 7.5], "speed": 3}] * 3  # 1.5 s / 3 = 0.5 s each
    r = subprocess.run([str(PY), str(EDITOR), "assemble", str(clips), str(out), json.dumps(pieces)],
                       capture_output=True, text=True, cwd=str(ROOT / "server" / "editor"))
    assert r.returncode == 0, r.stderr[-800:]
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                                str(out / "src.mov")], capture_output=True, text=True).stdout)
    assert abs(dur - 1.5) < 0.05


def test_a_speech_region_whisper_missed_is_found(clips: Path):
    """E17: the acne clip lost its first 28 s to Whisper, and a job then cuts her speech as if it were silence."""
    sys.path.insert(0, str(ROOT / "server" / "editor"))
    import importlib.util
    spec = importlib.util.spec_from_file_location("mama_video", ROOT / "server" / "editor" / "mama_video.py")
    mv = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mv)  # importing runs no work: every command sits behind __main__
    words = [{"w": "a", "s": 10.2, "e": 11.0}, {"w": "b", "s": 11.0, "e": 12.0}]
    reg = [[0.5, 9.4], [10.0, 12.4], [13.0, 13.4]]
    found = mv.holes(reg, words)
    assert found == [(0.5, 9.4)], f"only the region with almost no words is a hole, got {found}"
