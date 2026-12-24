"""Find mom's camera among the drives (ARCHITECTURE section 2, Block 5.1).

A drive counts as the camera when its folders and file names are the Pocket 3's: DCIM\\DJI_001\\DJI_20261224143200_0001_D.MP4.
That is true for the camera on its cable and for its microSD card in a card reader; any other drive is ignored.
The exact names come from FACTS D5 and are confirmed on the real camera in Block 5.3 (then only these two patterns change).
dev_mode also takes the fake camera stick: any DCIM folder with .MP4 files.
"""
from __future__ import annotations

import datetime as dt
import os
import re
import sys
import threading
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Iterable

from .log import log
from .mp4 import duration_seconds

POCKET3_FOLDER = re.compile(r"^DJI_\d{3}$", re.I)
POCKET3_CLIP = re.compile(r"^DJI_(\d{14})_\d{4}_D\.MP4$", re.I)
SIDECARS = (".LRF", ".SRT")


@dataclass
class Clip:
    path: Path
    size: int
    recorded_at: dt.datetime
    duration_s: float
    sidecars: list[Path] = field(default_factory=list)

    @property
    def name(self) -> str:
        return self.path.name

    def for_window(self) -> dict:
        return {"name": self.name, "size": self.size, "recorded_at": self.recorded_at.isoformat(timespec="seconds"),
                "duration_s": round(self.duration_s), "time": self.recorded_at.strftime("%H:%M"), "path": str(self.path)}


@dataclass
class Camera:
    root: Path
    kind: str  # "pocket3" or "dev"
    clips: list[Clip]


def _recorded_at(p: Path) -> dt.datetime:
    m = POCKET3_CLIP.match(p.name)
    if m:
        try:
            return dt.datetime.strptime(m.group(1), "%Y%m%d%H%M%S")
        except ValueError:
            pass
    return dt.datetime.fromtimestamp(p.stat().st_mtime)


def _clip(p: Path) -> Clip | None:
    try:
        size = p.stat().st_size
    except OSError:
        return None
    if size == 0:
        return None
    sidecars = [s for s in p.parent.iterdir() if s.stem.lower() == p.stem.lower() and s.suffix.upper() in SIDECARS]
    return Clip(p, size, _recorded_at(p), duration_seconds(p) or 0.0, sidecars)


def clip_from(p: Path) -> Clip | None:
    """One video she picked on her laptop (not from the camera), or None when it cannot be read."""
    clip = _clip(p)
    if clip is not None:
        clip.sidecars = []
    return clip


def find_camera(root: str | Path, dev_mode: bool = False) -> Camera | None:
    """The camera on this drive, or None. Only .MP4 clips are taken; .LRF and .SRT are their sidecars."""
    dcim = Path(root) / "DCIM"
    try:
        folders = [d for d in dcim.iterdir() if d.is_dir()]
    except OSError:
        return None
    clips: list[Clip] = []
    for d in folders:
        if POCKET3_FOLDER.match(d.name):
            clips += [c for p in d.iterdir() if p.is_file() and POCKET3_CLIP.match(p.name) and (c := _clip(p))]
    kind = "pocket3"
    if not clips and dev_mode:
        kind = "dev"
        for d in folders:
            clips += [c for p in d.iterdir() if p.is_file() and p.suffix.upper() == ".MP4" and (c := _clip(p))]
    if not clips:
        return None
    clips.sort(key=lambda c: (c.recorded_at, c.name))
    return Camera(Path(root), kind, clips)


def drive_roots() -> list[Path]:
    """Mounted drives other than the system drive (Windows). Elsewhere: MAMA_DRIVES, separated by os.pathsep."""
    if sys.platform != "win32":
        return [Path(p) for p in os.environ.get("MAMA_DRIVES", "").split(os.pathsep) if p and Path(p).is_dir()]
    import psutil

    system = (os.environ.get("SystemDrive", "C:") + "\\").upper()
    roots = []
    for part in psutil.disk_partitions(all=False):
        mount = part.mountpoint.upper()
        if mount == system or "cdrom" in part.opts.lower() or not part.fstype:
            continue
        roots.append(Path(part.mountpoint))
    return roots


class Watcher:
    """Looks at the drives every 2 s. Calls on_found(camera) once when a camera appears and on_gone(root) when it goes."""

    def __init__(self, on_found: Callable[[Camera], None], on_gone: Callable[[Path], None],
                 dev_mode: bool = False, roots: Callable[[], Iterable[Path]] = drive_roots, interval: float = 2.0):
        self.on_found, self.on_gone, self.dev_mode, self.roots, self.interval = on_found, on_gone, dev_mode, roots, interval
        self.known: set[Path] = set()
        self.cameras: dict[Path, Camera] = {}
        self._stop = threading.Event()

    def tick(self) -> None:
        now = set(self.roots())
        for root in sorted(now - self.known):
            cam = find_camera(root, self.dev_mode)
            if cam:
                log.info("camera on %s (%s): %d clips", root, cam.kind, len(cam.clips))
                self.cameras[root] = cam
                self.on_found(cam)
            else:
                log.info("drive %s is not the camera, ignored", root)
        for root in sorted(self.known - now):
            if self.cameras.pop(root, None):
                log.info("camera on %s is gone", root)
                self.on_gone(root)
        self.known = now

    def run(self) -> None:
        while not self._stop.is_set():
            try:
                self.tick()
            except Exception:  # a drive that vanishes while being read must not stop the watcher
                log.exception("watcher tick failed")
            self._stop.wait(self.interval)

    def start(self) -> threading.Thread:
        t = threading.Thread(target=self.run, daemon=True)
        t.start()
        return t

    def stop(self) -> None:
        self._stop.set()
