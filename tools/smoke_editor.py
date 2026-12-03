"""Three-second real render using the editor's own plan and render paths.

Usage from repo root: python tools/smoke_editor.py <scratch-folder>
No golden videos, vision checks, real speech, uploads or mail. The generated clip and captions are synthetic.
Proves font files, Windows escaping, caption rendering, loudnorm parsing, and the final codec settings.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EDITOR = ROOT / "server" / "editor" / "mama_video.py"


def run(args, cwd, **kw):
    return subprocess.run(args, cwd=cwd, check=True, text=True, capture_output=True, **kw)


def main(folder: str) -> int:
    p = Path(folder).resolve()
    p.mkdir(parents=True, exist_ok=True)
    (p / "work").mkdir(exist_ok=True)
    src = p / "src.mp4"
    run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=steelblue:s=1080x1920:r=30:d=3",
         "-f", "lavfi", "-i", "sine=f=440:d=3", "-c:v", "libx264", "-pix_fmt", "yuv420p",
         "-c:a", "aac", "-shortest", str(src)], p)
    (p / "work" / "regions.json").write_text(json.dumps(
        {"duration": 3.0, "regions": [[0.4, 2.9]], "threshold": -40, "noise_floor": -60}), encoding="utf-8")
    words = ["Ovo", "je", "samoproba", "editora."]
    tr = [{"text": "Ovo je samoproba editora.", "words": [
        {"w": word, "s": round(0.5 + i * 0.5, 3), "e": round(1.0 + i * 0.5, 3), "p": 0.99}
        for i, word in enumerate(words)]}]
    (p / "work" / "tr.json").write_text(json.dumps(tr, ensure_ascii=False), encoding="utf-8")
    cfg = {"src": str(src), "start": 0.2, "end": 2.8, "title": "SMOKE TEST", "subtitle": "Provjera editora",
           "intro": {"title": "SMOKE TEST", "sub": "Provjera", "y": 1080, "until_word": "Ovo", "tags": []},
           "fixes": [], "keep_pauses": [], "card_from_word": "", "max_mb": 17, "out": str(p / "out.mp4")}
    (p / "config.json").write_text(json.dumps(cfg, ensure_ascii=False, indent=1), encoding="utf-8")
    venv = ROOT / "server" / "editor" / ".venv" / "Scripts" / "python.exe"
    python = str(venv if venv.exists() else ROOT / "server" / "editor" / ".venv" / "bin" / "python")
    if not Path(python).exists():
        python = sys.executable
    for command in ("plan", "render"):
        result = run([python, str(EDITOR), command, "config.json"], p)
        sys.stdout.write(result.stdout)
    assert (p / "out.mp4").stat().st_size > 1000
    streams = json.loads(run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width,height,r_frame_rate",
                              "-show_entries", "format=duration", "-of", "json", str(p / "out.mp4")], p).stdout)
    video = next(s for s in streams["streams"] if s["codec_type"] == "video")
    assert (video["width"], video["height"]) == (1080, 1920), video
    assert video["r_frame_rate"] == "30/1", video
    print(f"PASS: {p / 'out.mp4'} ({float(streams['format']['duration']):.2f}s, 1080x1920, 30fps)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1]) if len(sys.argv) == 2 else "give a scratch folder")
