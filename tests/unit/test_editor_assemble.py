"""E18: a piece whose picture comes from another clip while the sound keeps playing from the talk.

The approved srce video does exactly this: the 18 s b-roll of hands, a bottle and a spoon, 9.00 to 13.90,
over the talk's 10.80 to 15.70. Two synthetic clips prove it: the talk is blue with a tone, the insert is
red with silence, so the colour says which picture played and the volume says which sound played.
"""
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
EDITOR = ROOT / "server" / "editor" / "mama_video.py"
PY = next((p for p in (ROOT / "server" / "editor" / ".venv" / "Scripts" / "python.exe",
                       ROOT / "server" / "editor" / ".venv" / "bin" / "python") if p.exists()), None)

pytestmark = pytest.mark.skipif(PY is None, reason="the editor venv is not built here; the server-install job builds it")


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
