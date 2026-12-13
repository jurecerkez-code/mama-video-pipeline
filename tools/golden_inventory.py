"""Map a folder of mom's finished videos and raw clips into one markdown table (Blocks 2.4, 2.5).

Jure has years of finished videos next to the clips that made them, plus the Word script for many of
them. This walks such a folder, tells finals from raw clips by name (VID_/DJI_ are camera files) and by
size, and prints one row per folder: how many clips, how many seconds of raw, the finals with their
durations, and whether a script or a transcript is there to compare against.

Usage:
    python tools/golden_inventory.py "C:/Users/jurec/Documents/CODE university/PROJEKTI/suplementi PALO"
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

VIDEO = (".mp4", ".mov", ".m4v")
TEXT = (".docx", ".md", ".txt")


def seconds(path: Path) -> float:
    try:
        out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                              "-of", "csv=p=0", str(path)], capture_output=True, text=True, timeout=60).stdout
        return round(float(out.strip() or 0), 1)
    except (OSError, ValueError):
        return 0.0


def is_raw(p: Path) -> bool:
    name = p.name.upper()
    return name.startswith(("VID_", "DJI_")) or p.stat().st_size > 120 * 1024 * 1024


def main() -> int:
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    root = Path(sys.argv[1])
    rows = []
    for folder in sorted({p.parent for p in root.rglob("*") if p.suffix.lower() in VIDEO}):
        videos = sorted(p for p in folder.iterdir() if p.is_file() and p.suffix.lower() in VIDEO)
        raw = [p for p in videos if is_raw(p)]
        finals = [p for p in videos if not is_raw(p)]
        texts = sorted(p.name for p in folder.iterdir() if p.is_file() and p.suffix.lower() in TEXT)
        if not videos:
            continue
        raw_s = round(sum(seconds(p) for p in raw), 1)
        finals_txt = ", ".join(f"{p.stem} ({seconds(p):.0f} s)" for p in finals) or "-"
        rows.append((folder.relative_to(root).as_posix(), len(raw), raw_s, len(finals), finals_txt,
                     ", ".join(texts) or "-"))
    print("| Folder | Raw clips | Raw seconds | Finals | Finals (seconds) | Script or notes |")
    print("|---|---|---|---|---|---|")
    for r in rows:
        print("| " + " | ".join(str(x) for x in r) + " |")
    total_raw = sum(r[2] for r in rows)
    total_finals = sum(r[3] for r in rows)
    print(f"\n{len(rows)} folders, {total_finals} finals, {round(total_raw)} s of raw clips.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
