"""Gate helpers for one mama video job.

  python gate_probe.py cover <job_dir> [--src asm/src.mov] [--from 0.4] [--to 2.0] [--step 0.2]
  python gate_probe.py sheets <job_dir>

cover asks the gate's own vision model the exact cover question for each candidate frame, so
`start` can be moved to a frame the gate calls a smile instead of one that only looks fine.

sheets rewrites work/sheet_start.png and work/sheet_end.png from out.mp4. `analyze` writes them
from src.mp4, and after a segments cut the gate then judges the raw tail (her hand reaching for
the phone) instead of the delivered video.

Run it with the server venv, which has the pipeline package:
  PYTHONPATH=. C:/Users/jurec/mama-video-pipeline/server/.venv/Scripts/python.exe gate_probe.py ...
Set MAMA_SERVER when the repo lives somewhere else.
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path

SERVER = Path(os.environ.get("MAMA_SERVER", "C:/Users/jurec/mama-video-pipeline/server"))
sys.path.insert(0, str(SERVER))

from pipeline import config, vision  # noqa: E402

COVER_Q = "Is the woman smiling at the camera with her mouth and eyes, looking into the lens, without blur?"


def grab(src: Path, t: float, out: Path) -> None:
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.2f}", "-i", str(src),
                    "-frames:v", "1", "-vf", "scale=1080:1920", str(out)], check=True)


def cover(job: Path, src: Path, t0: float, t1: float, step: float) -> None:
    env = dict(config.load())
    t, best = t0, []
    while t <= t1 + 1e-6:
        p = job / "work" / f"cover_{t:.2f}.png"
        grab(src, t, p)
        r = vision.answer(p, COVER_Q, env)
        print(f"{t:5.2f}  {r.get('answer'):3}  {r.get('why', '')[:90]}")
        if r.get("answer") == "yes":
            best.append(t)
        p.unlink(missing_ok=True)
        t += step
    if best:
        print(f"\nset start to one of: {', '.join(f'{b:.2f}' for b in best)}")
    else:
        print("\nno frame in that range reads as a smile to the gate; widen --from/--to")


def sheets(job: Path) -> None:
    out = job / "out.mp4"
    if not out.exists():
        raise SystemExit(f"no {out}")
    label = (job / "work" / "label.ttf").as_posix()
    vf = ("fps=5,scale=120:-1,drawtext=text='%{pts\\:hms}':x=3:y=3:fontsize=13:fontcolor=yellow:"
          f"fontfile={label}:box=1:boxcolor=black,tile=10x2")
    for name, where in (("start", ["-ss", "0", "-t", "4"]), ("end", ["-sseof", "-4"])):
        dst = job / "work" / f"sheet_{name}.png"
        subprocess.run(["ffmpeg", "-v", "error", "-y", *where, "-i", str(out), "-vf", vf,
                        "-frames:v", "1", str(dst)], check=True)
        print(f"wrote {dst}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("action", choices=["cover", "sheets"])
    ap.add_argument("job")
    ap.add_argument("--src", default="asm/src.mov")
    ap.add_argument("--from", dest="t0", type=float, default=0.4)
    ap.add_argument("--to", dest="t1", type=float, default=2.0)
    ap.add_argument("--step", type=float, default=0.2)
    a = ap.parse_args()
    job = Path(a.job)
    if a.action == "cover":
        cover(job, job / a.src, a.t0, a.t1, a.step)
    else:
        sheets(job)


if __name__ == "__main__":
    main()
