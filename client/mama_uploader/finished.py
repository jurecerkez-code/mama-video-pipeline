"""Where a finished video lands on her laptop when she presses "Preuzmi video" (decision D24).

    Videos\\Gotovi videi\\                                    client.toml `finished_dir` points it elsewhere
        2026-12-22 Beba koja spava cijelu noć\\
            Beba koja spava cijelu noć.mp4
        2026-12-22 Serijal Probava\\
            1 od 4 Drugi mozak.mp4
            2 od 4 Zašto se napuhneš.mp4

The date is the day she first downloaded it. The folder of a video is remembered (finished.json next to the exe),
so the next part goes beside the first one, and a new version takes the place of the one before it (D25), even on
another day or under a changed title. Only an older version she asks for by hand carries its number in the name.
Her raw clips stay apart, in Videos\\Nutricentar.
"""
from __future__ import annotations

import datetime as dt
import json
import re
from pathlib import Path

MEMORY = "finished.json"
FILES = "finished-files.json"      # which files this app saved for which video: the only ones it may replace
MAX_NAME = 70           # Windows paths end at 260 characters
RESERVED = {"con", "prn", "aux", "nul", *(f"com{i}" for i in range(1, 10)), *(f"lpt{i}" for i in range(1, 10))}


def base(configured: str = "") -> Path:
    return Path(configured).expanduser() if configured.strip() else Path.home() / "Videos" / "Gotovi videi"


def clean(name: str) -> str:
    """A name Windows accepts: no \\ / : * ? " < > |, no dot or space at the end, not too long."""
    s = re.sub(r"\s*[\\/:|]+\s*", " ", name)
    s = re.sub(r'[*?"<>\x00-\x1f]', "", s)
    s = re.sub(r"\s+", " ", s).strip()
    if len(s) > MAX_NAME:
        s = s[:MAX_NAME + 1].rsplit(" ", 1)[0][:MAX_NAME]
    s = s.rstrip(" .")
    return f"{s} video" if s.lower() in RESERVED else s


def sentence(title: str) -> str:
    """The titles are upper case on the video; a file name reads better as a sentence. B12, DNK and HDL stay."""
    def word(w: str) -> str:
        letters = re.sub(r"[^A-Za-zČĆĐŠŽčćđšž]", "", w)
        keep = any(c.isdigit() for c in w) or (len(letters) > 1 and not re.search(r"[aeiourAEIOUR]", letters))
        return w if keep else w.lower()
    s = " ".join(word(w) for w in title.split())
    return s[:1].upper() + s[1:]


def file_name(video: dict, n: int) -> str:
    title = clean(sentence(video.get("title") or "")) or "Video"
    part = video.get("part")
    if part:
        title = f"{part[0]} od {part[1]} {title}"
    return f"{title} (verzija {n}).mp4" if n > 1 else f"{title}.mp4"


def folder_name(video: dict, day: dt.date) -> str:
    if video.get("kind") == "series":
        what = "Serijal " + (clean(video.get("name") or "") or clean(sentence(video.get("title") or "")))
    else:
        what = clean(sentence(video.get("title") or "")) or "Video"
    return f"{day.isoformat()} {what}".strip()


def folder_for(root: Path, memory_dir: Path, video: dict, day: dt.date | None = None) -> Path:
    """The folder of this video: the remembered one while it exists, else a new one that no other video uses."""
    p = Path(memory_dir) / MEMORY
    try:
        seen = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        seen = {}
    # The parts of a series are jobs of their own ("<package>-1", "<package>-2") and share one folder.
    key = video["id"].rsplit("-", 1)[0] if video.get("part") and "-" in video["id"] else video["id"]
    old = seen.get(key)
    if old and Path(old).is_dir() and Path(old).parent == Path(root):
        return Path(old)
    name = folder_name(video, day or dt.date.today())
    taken = {str(v) for k, v in seen.items() if k != key}
    d, i = Path(root) / name, 2
    while str(d) in taken:       # two different videos with the same title on one day
        d, i = Path(root) / f"{name} ({i})", i + 1
    d.mkdir(parents=True, exist_ok=True)
    seen[key] = str(d)
    p.write_text(json.dumps(seen, ensure_ascii=False, indent=1), encoding="utf-8")
    return d


def replaced(memory_dir: Path, video_id: str, saved: Path) -> list[Path]:
    """The newest version is saved as `saved`: the files this app saved earlier for the same video go (D25).
    Only names this app wrote down itself, never anything else in the folder."""
    p = Path(memory_dir) / FILES
    try:
        seen = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        seen = {}
    gone, stay = [], [str(saved)]
    for old in seen.get(video_id, []):
        if Path(old) == saved:
            continue
        try:
            if Path(old).is_file():
                Path(old).unlink()
                gone.append(Path(old))
        except OSError:              # open in a player: it goes with the next download
            stay.append(old)
    seen[video_id] = stay
    p.write_text(json.dumps(seen, ensure_ascii=False, indent=1), encoding="utf-8")
    return gone


def remember(memory_dir: Path, video_id: str, saved: Path) -> None:
    """An older version she saved by hand: written down, so it goes when she takes the newest one."""
    p = Path(memory_dir) / FILES
    try:
        seen = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        seen = {}
    if str(saved) not in seen.setdefault(video_id, []):
        seen[video_id].append(str(saved))
    p.write_text(json.dumps(seen, ensure_ascii=False, indent=1), encoding="utf-8")
