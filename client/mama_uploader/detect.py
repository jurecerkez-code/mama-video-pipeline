"""Find mom's camera among the drives (ARCHITECTURE section 2, Block 5.1).

A drive counts as the camera when its folders and file names are the Pocket 3's: DCIM\\DJI_001\\DJI_20261224143200_0001_D.MP4.
That is true for the camera on its cable and for its microSD card in a card reader; any other drive is ignored. "Naming Management"
in the camera's settings adds words of her own to both, DJI_001_KUHINJA\\DJI_20261224143200_0001_D_KUHINJA.MP4, and with one tap there
the program would have seen no clip at all: only what DJI itself writes is asked for (FACTS D5).
dev_mode also takes the fake camera stick: any DCIM folder with .MP4 files.
"""
from __future__ import annotations

import datetime as dt
import os
import re
import sys
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Iterable

from .log import log
from .mp4 import duration_seconds

POCKET3_FOLDER = re.compile(r"^DJI_\d{3}(_.*)?$", re.I)
POCKET3_CLIP = re.compile(r"^DJI_(\d{14})_\d{4}_.*\.MP4$", re.I)
SIDECARS = (".LRF", ".SRT", ".WAV")       # the small copy; subtitles; "Built-in Mic Audio Backup", 11 MB a minute that nobody else would clear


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
    """The camera on this drive, or None. Only .MP4 clips are taken; the files of the same name beside them go when they go."""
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


DJI = "VID_2CA3"        # FACTS D6


def dji_on_cable() -> bool:
    """A DJI device is on a USB cable right now, whatever it was told to be (FACTS D1: a drive only after "File Transfer" was
    tapped on its little screen; with "Webcam" or no answer Windows sees no clips and she sees nothing happen)."""
    if sys.platform != "win32":
        return Path(os.environ.get("MAMA_DJI_USB") or "/nonexistent").exists()
    import ctypes
    cfg, size = ctypes.WinDLL("cfgmgr32"), ctypes.c_ulong()
    present_usb = 0x1 | 0x100            # CM_GETIDLIST_FILTER_ENUMERATOR | CM_GETIDLIST_FILTER_PRESENT
    if cfg.CM_Get_Device_ID_List_SizeW(ctypes.byref(size), "USB", present_usb) != 0 or not size.value:
        return False
    buf = ctypes.create_unicode_buffer(size.value)
    if cfg.CM_Get_Device_ID_ListW("USB", buf, size, present_usb) != 0:
        return False
    return DJI in buf[:size.value].upper()


class Watcher:
    """Looks at the drives every 2 s. Calls on_found(camera) once when a camera appears and on_gone(root) when it goes; and
    on_charging(True) once when the camera has been on the cable for ASK_AFTER_S without giving its clips, and on_charging(False)
    when that is over."""

    ASK_AFTER_S = 20

    def __init__(self, on_found: Callable[[Camera], None], on_gone: Callable[[Path], None],
                 dev_mode: bool = False, roots: Callable[[], Iterable[Path]] = drive_roots, interval: float = 2.0,
                 on_charging: Callable[[bool], None] = lambda on: None, on_cable: Callable[[], bool] = dji_on_cable):
        self.on_found, self.on_gone, self.dev_mode, self.roots, self.interval = on_found, on_gone, dev_mode, roots, interval
        self.on_charging, self.on_cable = on_charging, on_cable
        self.known: set[Path] = set()
        self.cameras: dict[Path, Camera] = {}
        self._since: float | None = None      # since when the camera is on the cable without its clips
        self._asked = False
        self._stop = threading.Event()

    def charging(self, now: float) -> None:
        """Once per plug in: she may really only want to charge it, and an empty card is no reason to ask either."""
        if self.known_cards() or not self.on_cable():
            if self._asked:
                self.on_charging(False)
            self._since, self._asked = None, False
            return
        self._since = self._since if self._since is not None else now
        if not self._asked and now - self._since >= self.ASK_AFTER_S:
            self._asked = True
            log.info("a DJI camera is on the cable, but its card is not here: asking for File Transfer")
            self.on_charging(True)

    def known_cards(self) -> bool:
        return any((Path(r) / "DCIM").is_dir() for r in self.known)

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
                self.charging(time.monotonic())
            except Exception:  # a drive that vanishes while being read must not stop the watcher
                log.exception("watcher tick failed")
            self._stop.wait(self.interval)

    def start(self) -> threading.Thread:
        t = threading.Thread(target=self.run, daemon=True)
        t.start()
        return t

    def stop(self) -> None:
        self._stop.set()
