"""Report and remote update (Block 5.4, ARCHITECTURE section 2): mom's laptop never needs a visit.

At start (after a minute) and every hour the app
1. posts a report to the server: its version, packages still waiting on the laptop, free disk, the Windows
   version, the result of the last update and its last 50 log lines;
2. asks /v1/client/latest. A newer version is downloaded over Tailscale into update/, its size and SHA 256
   checked, and the app switches to it only while idle: no camera window, nothing being copied or sent.

Switching on Windows (a running exe can be renamed, not overwritten):
  MamaUploader.exe -> MamaUploader.old.exe, update/MamaUploader-<v>.exe -> MamaUploader.exe,
  release the single instance lock, start the new exe with --after-update <marker>, and wait for the marker.
  The marker appears once the new version is running and watching for the camera: the old process exits.
  No marker within START_TIMEOUT_S: the new process is stopped, the files are put back, the old version keeps running,
  remembers the bad version so it does not try it again, and the next report says so.

Only the packaged exe updates itself; started from source (python -m mama_uploader) it only reports.
"""
from __future__ import annotations

import hashlib
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path
from typing import Callable

import requests

from . import __version__, config, pending, single
from .log import log, log_path

CHECK_EVERY_S = 60 * 60
FIRST_CHECK_AFTER_S = 60
START_TIMEOUT_S = 180       # an old disk and an antivirus that reads a new exe for the first time
EXE = "MamaUploader.exe"
OLD = "MamaUploader.old.exe"


def parse_version(v: str) -> tuple[int, ...]:
    m = re.fullmatch(r"v?(\d+)\.(\d+)\.(\d+)", (v or "").strip())
    if not m:
        raise ValueError(f"not a version: {v!r}")
    return tuple(int(x) for x in m.groups())


def is_newer(candidate: str, current: str) -> bool:
    try:
        return parse_version(candidate) > parse_version(current)
    except ValueError:
        return False


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def log_tail(n: int = 50) -> list[str]:
    try:
        lines = log_path().read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return []
    return [ln[:300] for ln in lines[-n:]]


def free_gb(p: Path) -> float | None:
    try:
        target = p if p.exists() else p.parent if p.parent.exists() else Path.home()
        return round(shutil.disk_usage(target).free / 1e9, 1)
    except OSError:
        return None


def raw_gb(videos_dir: Path) -> float:
    """What her sent clips still take on this laptop."""
    try:
        return round(sum(p.stat().st_size for p in Path(videos_dir).rglob("*") if p.is_file()) / 1e9, 1)
    except OSError:
        return 0.0


class Updater:
    def __init__(self, server_url: str, token: str, app_dir: Path, videos_dir: Path,
                 is_idle: Callable[[], bool], lock: threading.Lock, current: str = __version__,
                 frozen: bool | None = None, launch: Callable[[list[str]], subprocess.Popen] | None = None,
                 timeout: float = 30):
        self.base = server_url.rstrip("/")
        self.headers = {"Authorization": f"Bearer {token}"}
        self.app_dir, self.videos_dir = app_dir, videos_dir
        self.is_idle, self.lock = is_idle, lock
        self.current = current
        self.frozen = getattr(sys, "frozen", False) if frozen is None else frozen
        self.launch = launch or (lambda args: subprocess.Popen(
            args, cwd=str(self.app_dir), close_fds=True,
            # a one file exe takes a start from its own path for a helper and gives it the OLD version's unpacked folder,
            # which is deleted when the old version ends (PyInstaller 6.9 and later)
            env={**os.environ, "PYINSTALLER_RESET_ENVIRONMENT": "1"}))
        self.timeout = timeout
        # the running exe (install.ps1 names it MamaUploader.exe); from source there is none
        self.exe = Path(sys.executable) if self.frozen and getattr(sys, "frozen", False) else app_dir / EXE
        self.state_file = app_dir / "update_state.json"
        self._stop = threading.Event()
        self._now = threading.Event()

    # ------------------------------------------------------------ state kept between runs
    def _state(self) -> dict:
        try:
            return json.loads(self.state_file.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {}

    def _save(self, **kw) -> None:
        s = self._state()
        s.update(kw)
        try:
            self.state_file.write_text(json.dumps(s, ensure_ascii=False), encoding="utf-8")
        except OSError:
            log.exception("could not write %s", self.state_file)

    # ------------------------------------------------------------ report
    def report(self) -> bool:
        body = {
            "client_version": self.current,
            "pending": len(pending.waiting(self.videos_dir)),
            "problems": pending.problems(self.videos_dir)[:5],
            "raw_gb": raw_gb(self.videos_dir),
            "free_gb": free_gb(self.videos_dir),
            "windows": platform.platform(),
            "update": self._state().get("last_result", ""),
            "log_tail": log_tail(),
        }
        try:
            r = requests.post(f"{self.base}/v1/devices/report", json=body, headers=self.headers, timeout=self.timeout)
            return r.status_code == 200
        except requests.RequestException as e:
            log.info("report not sent (%s)", e.__class__.__name__)
            return False

    # ------------------------------------------------------------ update
    def latest(self) -> dict | None:
        try:
            r = requests.get(f"{self.base}/v1/client/latest", headers=self.headers, timeout=self.timeout)
        except requests.RequestException:
            return None
        if r.status_code != 200:
            return None
        info = r.json()
        return info if {"version", "sha256", "size"} <= set(info) else None

    def wanted(self, info: dict | None) -> bool:
        if not info or not is_newer(info["version"], self.current):
            return False
        return info["version"] not in self._state().get("bad_versions", [])

    def download(self, info: dict) -> Path | None:
        """The verified new exe in update/, or None. A partly downloaded file goes on where it stopped."""
        d = self.app_dir / "update"
        d.mkdir(exist_ok=True)
        final = d / f"MamaUploader-{info['version']}.exe"
        if final.exists() and final.stat().st_size == info["size"] and sha256_file(final) == info["sha256"]:
            return final
        part = final.with_suffix(".part")
        have = part.stat().st_size if part.exists() else 0
        if have > info["size"]:
            part.unlink()
            have = 0
        headers = dict(self.headers)
        if have:
            headers["Range"] = f"bytes={have}-"
        try:
            with requests.get(f"{self.base}/v1/client/download/{info['version']}", headers=headers,
                              timeout=self.timeout, stream=True) as r:
                if r.status_code == 200 and have:
                    have = 0  # the server sent the whole file: start again
                elif r.status_code not in (200, 206):
                    log.warning("update download refused: HTTP %s", r.status_code)
                    return None
                with open(part, "ab" if have else "wb") as f:
                    for chunk in r.iter_content(1 << 20):
                        f.write(chunk)
        except requests.RequestException as e:
            log.info("update download stopped (%s); it goes on next time", e.__class__.__name__)
            return None
        if part.stat().st_size != info["size"] or sha256_file(part) != info["sha256"]:
            log.error("update %s: size or SHA 256 does not match, deleted", info["version"])
            part.unlink()
            return None
        os.replace(part, final)
        log.info("update %s downloaded and verified", info["version"])
        return final

    def apply(self, new_exe: Path, version: str) -> bool:
        """Switch to new_exe. True: the new version runs and this process should exit. False: nothing changed."""
        exe, old = self.exe, self.exe.with_name(OLD)
        marker = self.app_dir / f"update_ok_{version}"
        marker.unlink(missing_ok=True)
        old.unlink(missing_ok=True)
        os.replace(exe, old)              # Windows allows renaming the running exe
        try:
            shutil.copyfile(new_exe, exe)
        except OSError:
            os.replace(old, exe)
            log.exception("update %s: could not put the new exe in place", version)
            return False
        single.release()
        proc = None
        try:
            proc = self.launch([str(exe), "--after-update", str(marker)])
            for _ in range(int(START_TIMEOUT_S * 2)):
                if marker.exists():
                    marker.unlink(missing_ok=True)
                    self._save(last_result=f"updated {self.current} -> {version}")
                    log.info("update %s is running; this version (%s) exits", version, self.current)
                    return True
                if proc.poll() is not None:
                    break
                time.sleep(0.5)
        except OSError:
            log.exception("update %s: the new exe did not start", version)
        # fall back: stop the new one, put the old exe back, keep running
        if proc is not None and proc.poll() is None:
            if sys.platform == "win32":      # the exe is two processes, and kill() stops only the unpacker
                subprocess.run(["taskkill", "/F", "/T", "/PID", str(proc.pid)], capture_output=True)
            proc.kill()
            try:
                proc.wait(10)
            except subprocess.TimeoutExpired:
                pass
        try:
            exe.unlink(missing_ok=True)
            os.replace(old, exe)
        except OSError:
            log.exception("update %s: could not put the old exe back", version)
        single.first_instance()
        bad = sorted(set(self._state().get("bad_versions", [])) | {version})
        self._save(bad_versions=bad, last_result=f"update {version} did not start, stayed on {self.current}")
        log.error("update %s did not start within %d s; staying on %s", version, START_TIMEOUT_S, self.current)
        return False

    def tick(self) -> bool:
        """One round. True when this process must exit because the new version took over."""
        self.report()
        clean_unpacked()          # not at the start: then the version before this one may still be running
        if not self.frozen:
            return False
        info = self.latest()
        if not self.wanted(info):
            return False
        new_exe = self.download(info)
        if new_exe is None or not self.is_idle():
            return False
        if not self.lock.acquire(blocking=False):   # a package is being sent right now
            return False
        try:
            if not self.is_idle():
                return False
            return self.apply(new_exe, info["version"])
        finally:
            self.lock.release()

    # ------------------------------------------------------------ thread
    def poke(self) -> None:
        self._now.set()

    def stop(self) -> None:
        self._stop.set()
        self._now.set()

    def run(self, exit_app: Callable[[], None]) -> None:
        wait = FIRST_CHECK_AFTER_S
        while not self._stop.is_set():
            self._now.wait(wait)
            self._now.clear()
            if self._stop.is_set():
                return
            try:
                if self.tick():
                    exit_app()
                    return
            except Exception:  # noqa: BLE001 - never let the updater take the app down
                log.exception("report or update round failed")
            wait = CHECK_EVERY_S

    def start(self, exit_app: Callable[[], None]) -> threading.Thread:
        t = threading.Thread(target=self.run, args=(exit_app,), name="updater", daemon=True)
        t.start()
        return t


def confirm_started(marker: str | None) -> None:
    """The new version is up and watching: tell the old process it may exit."""
    if marker:
        try:
            Path(marker).write_text(__version__, encoding="utf-8")
        except OSError:
            log.exception("could not write the update marker %s", marker)


def clean_after_update(app_dir: Path | None = None) -> None:
    """Remove downloads of versions that are now installed or older (the old exe stays for one more update)."""
    app_dir = app_dir or config.app_dir()
    d = app_dir / "update"
    if not d.is_dir():
        return
    for p in d.glob("MamaUploader-*"):
        m = re.search(r"MamaUploader-(\d+\.\d+\.\d+)", p.name)
        if m and not is_newer(m.group(1), __version__):
            p.unlink(missing_ok=True)


def clean_unpacked(mine: str | None = None) -> None:
    """The exe unpacks itself into %TEMP%\\_MEI1234 (40 MB) and clears that away when it ends, but not when it is ended by force or the
    battery dies. The copy that watches takes away what such ends left behind, once it is a day old."""
    mine = mine or getattr(sys, "_MEIPASS", None)
    for d in Path(mine).parent.glob("_MEI*") if mine else ():
        if d != Path(mine) and (d / "ui" / "nutricentar.ico").is_file() and time.time() - d.stat().st_mtime > 86400:
            shutil.rmtree(d, ignore_errors=True)
