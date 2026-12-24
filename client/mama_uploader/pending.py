"""Packages that stayed on the laptop (no internet, server off) are sent by themselves: at start and every
15 minutes (ARCHITECTURE section 2). The camera is not touched here; wiping comes later, after Jure's tests."""
from __future__ import annotations

import json
import threading
from pathlib import Path
from typing import Callable

from . import upload
from .log import log

CHECK_EVERY_S = 15 * 60
FIRST_CHECK_AFTER_S = 30


def waiting(videos_dir: Path) -> list[Path]:
    """Package folders whose state is not yet confirmed by the server, oldest first."""
    out = []
    if not videos_dir.exists():
        return out
    for d in sorted(p for p in videos_dir.iterdir() if p.is_dir()):
        try:
            state = json.loads((d / "state.json").read_text(encoding="utf-8")).get("state")
        except (OSError, ValueError):
            continue
        if state in ("local_ok", "uploaded") and (d / "manifest.json").exists():
            out.append(d)
    return out


def files_of(d: Path, manifest: dict) -> dict[str, Path]:
    files = {c["name"]: d / c["name"] for c in manifest["clips"]}
    files.update({a["name"]: d / "prilozi" / a["name"] for a in manifest.get("attachments", [])})
    return files


def send_waiting(videos_dir: Path, uploader: upload.Uploader, lock: threading.Lock) -> int:
    """Send every waiting package; stops at the first one that fails. Returns how many the server confirmed."""
    sent = 0
    for d in waiting(videos_dir):
        if not lock.acquire(blocking=False):  # mom is sending right now: try again next round
            return sent
        try:
            if not uploader.health():
                log.info("pending: server not reachable, %s keeps waiting", d.name)
                return sent
            manifest = json.loads((d / "manifest.json").read_text(encoding="utf-8"))
            receipt = uploader.send(manifest, files_of(d, manifest), lambda n: None)
            (d / "state.json").write_text(json.dumps({"state": "confirmed", "package_id": manifest["package_id"],
                                                      "receipt": receipt}), encoding="utf-8")
            log.info("pending: %s sent later and confirmed by the server", d.name)
            sent += 1
        except (upload.SendFailed, OSError, ValueError) as e:
            log.warning("pending: %s not sent yet (%s)", d.name, e)
            return sent
        finally:
            lock.release()
    return sent


class PendingSender:
    def __init__(self, videos_dir: Path, make_uploader: Callable[[], upload.Uploader], lock: threading.Lock,
                 chores: Callable[[], object] = lambda: None):
        self.videos_dir, self.make_uploader, self.lock, self.chores = videos_dir, make_uploader, lock, chores
        self._stop = threading.Event()
        self._now = threading.Event()

    def poke(self) -> None:
        """Check now (for example right after a send went through)."""
        self._now.set()

    def run(self) -> None:
        wait = FIRST_CHECK_AFTER_S
        while not self._stop.is_set():
            self._now.wait(wait)
            self._now.clear()
            if self._stop.is_set():
                return
            try:
                send_waiting(self.videos_dir, self.make_uploader(), self.lock)
            except Exception:
                log.exception("pending: check failed")
            try:
                self.chores()        # old raw clips (raw.py): nothing to do most of the time
            except Exception:
                log.exception("pending: chores failed")
            wait = CHECK_EVERY_S

    def start(self) -> threading.Thread:
        t = threading.Thread(target=self.run, daemon=True)
        t.start()
        return t

    def stop(self) -> None:
        self._stop.set()
        self._now.set()
