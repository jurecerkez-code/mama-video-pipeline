"""tools/compare_golden.py on synthetic videos: it must see bitrate, blur, a jump cut and the air after the voice."""
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import compare_golden as cg  # noqa: E402

pytestmark = pytest.mark.skipif(not (shutil.which("ffmpeg") and shutil.which("ffprobe")), reason="needs ffmpeg")

VOICE_THEN_MUSIC = "aevalsrc='if(lt(t,3),0.5*sin(2*PI*220*t),0.01*sin(2*PI*330*t))':s=48000:d=4"


def make(path: Path, video_filter: str = "null", kbps: int = 2500, second: str | None = None) -> Path:
    """4 s at 540x960 30 fps: a voice until 3 s, then quiet music; `second` cuts to another picture at 2 s."""
    src = ["-f", "lavfi", "-i", "testsrc2=s=540x960:r=30:d=4"]
    fc = f"[0:v]{video_filter}[v]"
    if second:
        src += ["-f", "lavfi", "-i", f"{second}=s=540x960:r=30:d=4"]
        fc = f"[0:v]trim=0:2,setpts=PTS-STARTPTS[a];[1:v]trim=2:4,setpts=PTS-STARTPTS[b];[a][b]concat=n=2:v=1:a=0,{video_filter}[v]"
    subprocess.run(["ffmpeg", "-v", "error", "-y", *src, "-f", "lavfi", "-i", VOICE_THEN_MUSIC,
                    "-filter_complex", fc, "-map", "[v]", "-map", f"{2 if second else 1}:a",
                    "-c:v", "libx264", "-b:v", f"{kbps}k", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", str(path)],
                   check=True)
    return path


@pytest.fixture(scope="module")
def videos(tmp_path_factory):
    d = tmp_path_factory.mktemp("cmp")
    return {"claude": make(d / "claude.mp4"),
            "soft": make(d / "soft.mp4", "gblur=sigma=4", kbps=800),
            "cut": make(d / "cut.mp4", second="smptebars")}


def test_same_video_has_no_technical_difference(videos):
    text = cg.report(videos["claude"], videos["claude"])
    assert "No technical difference found." in text


def test_a_softer_lower_bitrate_render_is_reported(videos):
    a, b = cg.measure(videos["claude"]), cg.measure(videos["soft"])
    assert cg.verdict("sharpness", a["sharpness"], b["sharpness"]) == "differs"
    assert cg.verdict("video kbit/s", a["video kbit/s"], b["video kbit/s"]) == "differs"
    assert "sharpness" in cg.report(videos["claude"], videos["soft"]).split("## Verdict")[1]


def test_a_jump_cut_is_found_where_it_is(videos):
    assert cg.jumps(videos["claude"]) == []
    found = cg.jumps(videos["cut"])
    assert len(found) == 1 and abs(found[0] - 2.0) <= 0.1


def test_the_air_after_her_last_word_is_measured(videos):
    m = cg.measure(videos["claude"])
    assert abs(m["air after last word s"] - 1.0) <= 0.1, "voice stops at 3 s of 4 s; the quiet music is not her"


def test_config_keys_and_caption_words_are_compared(tmp_path):
    a, b = tmp_path / "a", tmp_path / "b"
    for d, cfg, words in ((a, {"max_mb": 28.5, "zoom": "punch", "intro": {"y": 860}, "keep_pauses": [[1, 2]]},
                           ["Kokosovo", "ulje", "je", "mast."]),
                          (b, {"max_mb": 17, "zoom": "punch", "intro": {"y": 900}, "clean_regions": False},
                           ["Kokosovo", "ulje", "je", "mas."])):
        (d / "work").mkdir(parents=True)
        (d / "config.json").write_text(json.dumps(cfg), encoding="utf-8")
        (d / "work" / "captions.json").write_text(json.dumps([{"w": w, "s": 0, "e": 1} for w in words]), encoding="utf-8")
    assert cg.config_keys(a) == {"max_mb": 28.5, "zoom": "punch", "intro.y": 860, "keep_pauses": 1}
    assert cg.caption_diff(cg.caption_words(a), cg.caption_words(b)) == ["Claude: MAST / Hermes: MAS"]
