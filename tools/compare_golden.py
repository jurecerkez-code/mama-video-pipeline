"""Technical comparison of Claude's approved video and Hermes' video of the same footage (Blocks 1.2 and 2.4).

Jure wants Hermes' edits to be technically the same as Claude's before anyone works on taste. This tool
measures, it changes nothing:

  python tools/compare_golden.py --claude ~/golden/1/final.mp4 --hermes <job>/out.mp4 \
      [--claude-dir ~/golden/1] [--hermes-dir <job>] [--out ~/golden/1/technical.md] [--side-by-side ~/golden/1/compare.mp4]

Measured on the videos: streams, file size and bitrate, loudness, sharpness (Laplacian variance of the
picture), visible jumps per minute (jump cuts and zoom punches), the air after her last word. With the
folders: the technical keys of both config.json files and the caption words of both work/captions.json.
Needs ffmpeg, ffprobe and numpy (the editor's venv has them). Works on Windows and Linux.
"""
from __future__ import annotations

import argparse
import difflib
import json
import re
import subprocess
import sys
from pathlib import Path

import numpy as np

# config.json keys that change how the video looks or sounds, not what she says (server/editor/mama_video.py)
TECH_KEYS = ("max_mb", "zoom", "pre", "post", "clean_regions", "music_lufs", "remake_music", "title_size",
             "intro.y", "intro.size", "card", "start", "end", "keep_pauses", "segments", "src")


def run(args: list[str]) -> subprocess.CompletedProcess:
    return subprocess.run(args, capture_output=True, text=True, check=True)


def probe(video: Path) -> dict:
    """Streams and sizes from ffprobe."""
    j = json.loads(run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(video)]).stdout)
    v = next(s for s in j["streams"] if s["codec_type"] == "video")
    a = next((s for s in j["streams"] if s["codec_type"] == "audio"), {})
    num, den = (int(x) for x in v.get("avg_frame_rate", "0/1").split("/"))
    dur = float(j["format"]["duration"])
    size = int(j["format"]["size"])
    return {
        "resolution": f"{v['width']}x{v['height']}",
        "fps": round(num / den, 2) if den else 0.0,
        "video codec": f"{v.get('codec_name')} {v.get('profile', '')}".strip(),
        "pixel format": v.get("pix_fmt"),
        "audio codec": f"{a.get('codec_name', 'none')} {a.get('sample_rate', '')}".strip(),
        "duration s": round(dur, 2),
        "file MB": round(size / 1e6, 2),
        "video kbit/s": round(int(v["bit_rate"]) / 1000) if v.get("bit_rate") else None,
        "total kbit/s": round(size * 8 / dur / 1000) if dur else None,
    }


def loudness(video: Path) -> dict:
    """Integrated loudness, range and true peak (ebur128, the gate's own measure)."""
    err = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(video), "-vn", "-af", "ebur128=peak=true",
                          "-f", "null", "-"], capture_output=True, text=True).stderr
    summary = err[err.rfind("Summary:"):]

    def get(label: str) -> float | None:
        m = re.search(label + r":\s+(-?[\d.]+|-inf)", summary)
        return float(m.group(1)) if m and m.group(1) != "-inf" else None

    return {"loudness LUFS": get("I"), "loudness range LU": get("LRA"), "true peak dBFS": get("Peak")}


def gray_frames(video: Path, fps: float, width: int):
    """Grey frames as numpy arrays, `fps` per second, scaled to `width`."""
    w, h = (int(x) for x in run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                                 "stream=width,height", "-of", "csv=p=0", str(video)]).stdout.strip().split(",")[:2])
    height = int(round(h * width / w / 2)) * 2
    proc = subprocess.Popen(["ffmpeg", "-v", "error", "-i", str(video), "-vf", f"fps={fps},scale={width}:{height},format=gray",
                             "-f", "rawvideo", "-"], stdout=subprocess.PIPE)
    n = width * height
    try:
        while len(raw := proc.stdout.read(n)) == n:
            yield np.frombuffer(raw, np.uint8).reshape(height, width).astype(np.float32)
    finally:
        proc.stdout.close()
        proc.wait()


def sharpness(video: Path, fps: float = 1.0, max_frames: int = 120) -> float:
    """Mean variance of the Laplacian at full width: higher is sharper. Only comparable between edits of the same footage."""
    vals = []
    for k, f in enumerate(gray_frames(video, fps, 1080)):
        if k >= max_frames:
            break
        lap = -4 * f[1:-1, 1:-1] + f[:-2, 1:-1] + f[2:, 1:-1] + f[1:-1, :-2] + f[1:-1, 2:]
        vals.append(float(lap.var()))
    return round(float(np.mean(vals)), 1) if vals else 0.0


def jumps(video: Path, fps: float = 30.0) -> list[float]:
    """Times of visible jumps (jump cuts, zoom punches): a frame that differs from the one before far more than
    the video's own motion does."""
    diffs, prev = [], None
    for f in gray_frames(video, fps, 108):
        if prev is not None:
            diffs.append(float(np.abs(f - prev).mean()))
        prev = f
    if not diffs:
        return []
    d = np.array(diffs)
    med = float(np.median(d))
    mad = float(np.median(np.abs(d - med))) or 0.1
    limit = max(4 * med, med + 10 * mad, 3.0)
    out: list[float] = []
    for i in np.where(d > limit)[0]:
        t = (i + 1) / fps
        if not out or t - out[-1] > 0.2:
            out.append(round(t, 2))
    return out


def last_voice(video: Path, rate: int = 16000, win: float = 0.02) -> float | None:
    """Approximate time of her last word: the last 20 ms window within 15 dB of the speech peaks (music sits lower)."""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(video), "-vn", "-ac", "1", "-ar", str(rate), "-f", "s16le", "-"],
                         capture_output=True).stdout
    x = np.frombuffer(raw, np.int16).astype(np.float32) / 32768
    n = int(rate * win)
    if len(x) < n:
        return None
    frames = x[: len(x) // n * n].reshape(-1, n)
    db = 20 * np.log10(np.sqrt((frames ** 2).mean(axis=1)) + 1e-9)
    loud = np.where(db > np.percentile(db, 95) - 15)[0]
    return round(float((loud[-1] + 1) * win), 2) if len(loud) else None


def measure(video: Path) -> dict:
    m = probe(video)
    m.update(loudness(video))
    m["sharpness"] = sharpness(video)
    j = jumps(video)
    m["jumps"] = j
    m["jumps per minute"] = round(len(j) / (m["duration s"] / 60), 1) if m["duration s"] else 0.0
    lv = last_voice(video)
    m["air after last word s"] = round(m["duration s"] - lv, 2) if lv is not None else None
    return m


def config_keys(folder: Path | None) -> dict:
    """The technical keys of a config.json (intro.y means config["intro"]["y"])."""
    if not folder or not (folder / "config.json").exists():
        return {}
    cfg = json.loads((folder / "config.json").read_text(encoding="utf-8"))
    out = {}
    for key in TECH_KEYS:
        node = cfg
        for part in key.split("."):
            node = node.get(part) if isinstance(node, dict) else None
        if node is not None:
            out[key] = len(node) if key in ("keep_pauses", "segments") else node
    return out


def caption_words(folder: Path | None) -> list[str] | None:
    p = folder / "work" / "captions.json" if folder else None
    if not p or not p.exists():
        return None
    return [re.sub(r"[.,:;?!„“\"]+", "", w["w"]).upper() for w in json.loads(p.read_text(encoding="utf-8"))]


def caption_diff(a: list[str], b: list[str]) -> list[str]:
    """Each place the caption words differ, as 'Claude: ... / Hermes: ...'."""
    out = []
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(a=a, b=b, autojunk=False).get_opcodes():
        if op != "equal":
            out.append(f"Claude: {' '.join(a[i1:i2]) or '(none)'} / Hermes: {' '.join(b[j1:j2]) or '(none)'}")
    return out


def verdict(key: str, a, b) -> str:
    """'same', 'differs' or '' (only informative, the content of the two edits is allowed to differ)."""
    if a is None or b is None:
        return ""
    if key in ("resolution", "fps", "video codec", "pixel format", "audio codec"):
        return "same" if a == b else "differs"
    if key in ("video kbit/s", "total kbit/s"):
        return "same" if abs(a - b) <= 0.10 * max(a, b) else "differs"
    if key == "loudness LUFS":
        return "same" if abs(a - b) <= 1.0 else "differs"
    if key == "true peak dBFS":
        return "same" if abs(a - b) <= 1.0 else "differs"
    if key == "sharpness":
        return "same" if b >= 0.9 * a and a >= 0.9 * b else "differs"
    if key == "jumps per minute":
        return "same" if abs(a - b) <= max(1.0, 0.25 * max(a, b)) else "differs"
    if key == "air after last word s":
        return "same" if abs(a - b) <= 0.3 else "differs"
    return ""


def side_by_side(a: Path, b: Path, out: Path) -> None:
    """Claude left, Hermes right, both at 540x960, sound from Claude's."""
    run(["ffmpeg", "-v", "error", "-y", "-i", str(a), "-i", str(b), "-filter_complex",
         "[0:v]scale=540:960,setsar=1[l];[1:v]scale=540:960,setsar=1[r];[l][r]hstack=inputs=2[v]",
         "-map", "[v]", "-map", "0:a?", "-c:v", "libx264", "-crf", "20", "-preset", "veryfast", "-c:a", "aac", str(out)])


def report(claude: Path, hermes: Path, claude_dir: Path | None = None, hermes_dir: Path | None = None) -> str:
    a, b = measure(claude), measure(hermes)
    lines = ["# Technical comparison: Claude vs Hermes", "",
             f"Claude: `{claude}`  ", f"Hermes: `{hermes}`", "",
             "| | Claude | Hermes | |", "|---|---|---|---|"]
    differs = []
    for key in a:
        if key == "jumps":
            continue
        v = verdict(key, a[key], b[key])
        if v == "differs":
            differs.append(key)
        lines.append(f"| {key} | {a[key]} | {b[key]} | {v} |")
    ca, cb = config_keys(claude_dir), config_keys(hermes_dir)
    if ca or cb:
        lines += ["", "## config.json, technical keys", "", "| key | Claude | Hermes | |", "|---|---|---|---|"]
        for key in TECH_KEYS:
            if key in ca or key in cb:
                va, vb = ca.get(key, "(default)"), cb.get(key, "(default)")
                same = "same" if va == vb else ("" if key in ("start", "end", "src", "keep_pauses", "segments") else "differs")
                if same == "differs":
                    differs.append(f"config {key}")
                lines.append(f"| {key} | {va} | {vb} | {same} |")
    wa, wb = caption_words(claude_dir), caption_words(hermes_dir)
    if wa is not None and wb is not None:
        d = caption_diff(wa, wb)
        lines += ["", f"## Caption words ({len(wa)} Claude, {len(wb)} Hermes, {len(d)} places differ)", ""]
        lines += [f"- {x}" for x in d[:60]] or ["- none"]
        if d:
            differs.append("caption words")
    lines += ["", "## Visible jumps (seconds)", "", f"- Claude: {a['jumps']}", f"- Hermes: {b['jumps']}", "",
              "## Verdict", "",
              ("Technically different in: " + ", ".join(differs) + ".") if differs else "No technical difference found.",
              "", "Duration, start and end may differ (that is content). Sharpness and jumps are only comparable "
              "between two edits of the same footage."]
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--claude", required=True, type=Path, help="Claude's approved video (golden final.mp4)")
    ap.add_argument("--hermes", required=True, type=Path, help="Hermes' video of the same footage (out.mp4)")
    ap.add_argument("--claude-dir", type=Path, help="folder with Claude's config.json and work/captions.json")
    ap.add_argument("--hermes-dir", type=Path, help="Hermes' job folder (config.json, work/captions.json)")
    ap.add_argument("--out", type=Path, help="write the report here (markdown); default: print it")
    ap.add_argument("--side-by-side", type=Path, help="also write Claude left, Hermes right as one video")
    args = ap.parse_args(argv)
    text = report(args.claude, args.hermes, args.claude_dir, args.hermes_dir)
    if args.out:
        args.out.write_text(text, encoding="utf-8")
        print(f"report: {args.out}")
    else:
        print(text)
    if args.side_by_side:
        side_by_side(args.claude, args.hermes, args.side_by_side)
        print(f"side by side: {args.side_by_side}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
