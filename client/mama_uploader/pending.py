"""Packages that stayed on the laptop (no internet, server off) are sent by themselves: at start and every
15 minutes (ARCHITECTURE section 2). The camera is not touched here: it is emptied at its next plug in (ui.camera_found).

One package that the server will not take, or that lost a file, never holds up the others: it is written down in its state.json
("problem"), tried again after REFUSED_EVERY_S, and Jure reads about it in the laptop's report (update.py)."""
from __future__ import annotations

import json
import threading
import time
from pathlib import Path
from typing import Callable

from . import awake, package, upload
from .log import log

CHECK_EVERY_S = 15 * 60
FIRST_CHECK_AFTER_S = 30
REFUSED_EVERY_S = 6 * 3600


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


def problems(videos_dir: Path) -> list[str]:
    """"2026-12-24_143200: HTTP 400 ..." for every package that cannot go by itself."""
    out = []
    for d in waiting(videos_dir):
        if why := _state(d).get("problem"):
            out.append(f"{d.name}: {why}")
    return out


def _state(d: Path) -> dict:
    try:
        return json.loads((d / "state.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def send_waiting(videos_dir: Path, uploader: upload.Uploader, lock: threading.Lock) -> int:
    """Send every waiting package; stops when the server cannot be reached. Returns how many the server confirmed."""
    sent = 0
    for d in waiting(videos_dir):
        state = _state(d)
        if state.get("problem") and time.time() - float(state.get("tried") or 0) < REFUSED_EVERY_S:
            continue
        if not lock.acquire(blocking=False):  # mom is sending right now: try again next round
            return sent
        try:
            if not uploader.health():
                log.info("pending: server not reachable, %s keeps waiting", d.name)
                return sent
            manifest = json.loads((d / "manifest.json").read_text(encoding="utf-8"))
            with awake.while_sending():
                receipt = uploader.send(manifest, files_of(d, manifest), lambda n: None)
            package.write_state(d, {"state": "confirmed", "package_id": manifest["package_id"], "receipt": receipt})
            log.info("pending: %s sent later and confirmed by the server", d.name)
            sent += 1
        except (upload.Refused, OSError, ValueError, KeyError) as e:
            log.warning("pending: %s cannot be sent as it is (%s), the next one goes on", d.name, e)
            package.write_state(d, {**state, "problem": str(e)[:200], "tried": time.time()})
        except upload.SendFailed as e:
            log.warning("pending: %s not sent yet (%s)", d.name, e)
            return sent
        finally:
            lock.release()
    return sent


class PendingSender:
    def __init__(self, videos_dir: Path, make_uploader: Callable[[], upload.Uploader], lock: threading.Lock,
                 chores: Callable[[], object] = lambda: None, on_sent: Callable[[], object] = lambda: None):
        self.videos_dir, self.make_uploader, self.lock, self.chores, self.on_sent = videos_dir, make_uploader, lock, chores, on_sent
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
                if send_waiting(self.videos_dir, self.make_uploader(), self.lock):
                    self.on_sent()
            except Exception:
                log.exception("pending: check failed")
            try:
                package.clean_broken(self.videos_dir)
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
