"""The window (decision D13): one local HTML page in client/ui/, drawn by WebView2 through pywebview.

Python side of the page: start data, file checks, the Open dialog, dropped files, sending.
Facts: FACTS W1 to W4 (WebView2, pywebviewFullPath, create_file_dialog, PyInstaller).
"""
from __future__ import annotations

import datetime as dt
import json
import math
import os
import shutil
import sys
import tempfile
import threading
from pathlib import Path

from . import __version__, config, demo, detect, files, greeting, package, pending, update, upload, wipe
from .log import log
from .log import setup as setup_log


def ui_dir() -> Path:
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent))
    return base / "ui"


class Api:
    """Every public method is callable from the page as window.pywebview.api.<name>()."""

    def __init__(self, clips: list[dict], demo_mode: bool, cfg: config.Config | None = None):
        self._cfg = cfg or config.Config()
        self._clips = clips  # dicts for the page (Clip.for_window)
        self._cam_clips: list = []  # the same clips as detect.Clip objects: the only thing the wipe may touch
        self._demo = demo_mode  # True: fake clips; False: clips from the camera the watcher found
        self._window = None
        self._sending = False
        self._lock = threading.Lock()  # one upload at a time: hers or a waiting package sent later
        self._pending = None
        self._updater = None

    def idle(self) -> bool:
        """Nothing on screen and nothing being sent: the only time the app may switch to a new version."""
        return not self._sending and not self._clips and not self._cam_clips

    def _use_camera(self, cam_clips: list) -> None:
        """Remember the camera's clips twice: as objects for the wipe and as dicts for the page."""
        self._cam_clips = list(cam_clips)
        self._clips = [c.for_window() for c in self._cam_clips]

    def camera_found(self, cam_clips: list) -> None:
        """The watcher found the camera. Clips the server already confirmed are deleted first (decision D2,
        a package that waited on the laptop was sent later); only new clips reach the window."""
        clips = list(cam_clips)
        if self._cfg.wipe_camera:
            old = wipe.already_sent(clips, wipe.confirmed(package.videos_dir()))
            if old:
                log.info("%d clips on the camera are already on the server: deleting them", len(old))
                wipe.wipe(old)
                clips = [c for c in clips if c not in old]
                if not clips:
                    self._cam_clips, self._clips = [], []
                    self._show(lambda: self._js("done", {"package": "", "unplug": True}))
                    return
        self._use_camera(clips)
        self._show(lambda: self._js("reset", self.get_start()))

    def set_clips(self, clips: list[dict]) -> None:
        """Show these clips (dicts) and open the window; demo mode and tests use it without a camera."""
        self._clips = clips
        self._show(lambda: self._js("reset", self.get_start()))

    def _show(self, fill) -> None:
        if self._window is None:
            return
        # Show first: a hidden window may not load its page until it is shown. The page asks
        # get_start() itself when it loads; reset() covers a page that was already loaded.
        self._window.show()
        self._to_front()
        log.info("window shown with %d clips", len(self._clips))
        if self._window.events.loaded.wait(20):
            fill()
        else:
            log.error("page did not load within 20 s")

    def _to_front(self) -> None:
        """Windows keeps a background app's window behind the active one; a moment on top brings it forward."""
        try:
            self._window.on_top = True
            threading.Timer(1.5, self._release_top).start()
        except Exception:
            log.exception("could not bring the window to the front")

    def _release_top(self) -> None:
        try:
            self._window.on_top = False
        except Exception:
            pass

    def camera_gone(self) -> None:
        """Camera unplugged before she sent: hide and forget. While sending, Block 5.1 handles it (R4)."""
        if self._sending:
            return
        self._clips, self._cam_clips = [], []
        if self._window is not None:
            log.info("window hidden: the camera was unplugged before sending")
            self._window.hide()

    def _attach(self, window) -> None:
        self._window = window

    def _js(self, call: str, payload) -> None:
        if self._window is not None:
            self._window.evaluate_js(f"app.{call}({json.dumps(payload, ensure_ascii=False)})")

    # called by the page
    def get_start(self) -> dict:
        now = dt.datetime.now()
        n = len(self._clips)
        total_s = sum(c.get("duration_s", 0) for c in self._clips)
        return {
            "greeting": greeting.greeting(now),
            "question": greeting.question(now.date()),
            "clips_label": greeting.clips_label(n),
            "total_min": max(1, math.ceil(total_s / 60)) if total_s else None,
            "parts_default": min(max(2, n), 8),
            "clips": [{"time": c.get("time", ""), "duration_s": c.get("duration_s", 0)} for c in self._clips],
            "demo": self._demo,
        }

    def pick_files(self) -> list[dict]:
        """Normal Windows Open dialog, Word or text files (FACTS W3)."""
        import webview  # imported here so the pure modules and tests do not need it

        chosen = self._window.create_file_dialog(
            webview.FileDialog.OPEN, allow_multiple=True, file_types=files.DIALOG_FILTER
        )
        return [files.check(p) for p in (chosen or [])]

    def send(self, choice: dict) -> dict:
        if self._sending:
            return {"ok": False}
        self._sending = True
        threading.Thread(target=self._send, args=(choice,), daemon=True).start()
        return {"ok": True}

    def close(self) -> None:
        """"U redu" or the window's X. In watch mode the app keeps running, hidden, for the next camera."""
        if self._window is None:
            return
        if self._demo:
            self._window.destroy()
        else:
            log.info("window hidden: closed by her (X or U redu)")
            self._clips, self._cam_clips = [], []
            self._window.hide()

    # internal
    def _send(self, choice: dict) -> None:
        try:
            if self._demo or not self._cfg.device_token:
                if not self._demo:
                    log.info("no device_token in client.toml: sending is simulated")
                self._send_simulated(choice)
            else:
                with self._lock:
                    self._send_real(choice)
                if self._pending:
                    self._pending.poke()  # the server answers: send anything that waited
        except Exception as e:
            log.exception("sending failed")
            # A full disk during the copy is E6, never E5: E5 would tell her the clips are safe on the laptop.
            self._js("lowDisk" if package.is_disk_full(e) else "offline", {})
        finally:
            self._sending = False

    def _send_simulated(self, choice: dict) -> None:
        """Demo, or no token yet: the package goes to Temp and sending is played back."""
        clips = [{"name": c["name"], "size": c["size"], "recorded_at": c["recorded_at"],
                  "sha256": c.get("sha256") or package.sha256_file(c["path"])} for c in self._clips]
        manifest = package.build_manifest(choice, clips, package.device_name(), __version__)
        out = Path(tempfile.gettempdir()) / "mama-uploader-demo" / manifest["package_id"]
        (out / "prilozi").mkdir(parents=True, exist_ok=True)
        for a in choice.get("attachments") or []:
            shutil.copy2(a["path"], out / "prilozi" / Path(a["path"]).name)
        (out / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
        demo.simulate_send(self._clips, lambda p: self._js("progress", p))
        self._js("done", {"package": str(out)})

    def _send_real(self, choice: dict) -> None:
        """Copy to Videos\\Nutricentar and verify, then upload with resume, then check the server's receipt."""
        import time

        n = len(self._clips)
        need = sum(c["size"] for c in self._clips)
        need += sum(Path(a["path"]).stat().st_size for a in choice.get("attachments") or [])
        if not package.has_room(package.videos_dir(), need):
            # Screen E6 before anything is copied: the clips stay on the camera, nothing is deleted.
            log.warning("not enough free space for %d bytes in %s: nothing copied", need, package.videos_dir())
            self._js("lowDisk", {})
            return
        progress = _Progress(self._js)
        stamp = dt.datetime.now().strftime("%Y-%m-%d_%H%M%S")
        dest = package.videos_dir() / stamp
        copy_total = sum(c["size"] for c in self._clips) or 1
        copied, done_bytes = [], 0
        for c in self._clips:
            def on_copy(k, _c=c):
                nonlocal done_bytes
                done_bytes += k
                progress.set(round(15 * done_bytes / copy_total), "Kopiram snimke na laptop", 0)
            digest = package.copy_verified(Path(c["path"]), dest / c["name"], on_copy)
            copied.append({"name": c["name"], "size": c["size"], "recorded_at": c["recorded_at"], "sha256": digest})
        log.info("copied and verified %d clips to %s", n, dest)

        local_choice = dict(choice)
        local_choice["attachments"] = []
        for a in choice.get("attachments") or []:
            target = dest / "prilozi" / Path(a["path"]).name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(a["path"], target)
            local_choice["attachments"].append({**a, "path": str(target)})
        manifest = package.build_manifest(local_choice, copied, package.device_name(), __version__)
        (dest / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
        (dest / "skripta.txt").write_text("\n\n".join(s for s in manifest["scripts"] if s), encoding="utf-8")
        state = dest / "state.json"
        state.write_text(json.dumps({"state": "local_ok", "package_id": manifest["package_id"]}), encoding="utf-8")

        files = {c["name"]: dest / c["name"] for c in copied}
        files.update({Path(a["path"]).name: Path(a["path"]) for a in local_choice["attachments"]})
        total = sum(p.stat().st_size for p in files.values()) or 1
        cum, acc = [], 0  # where each clip ends in the byte stream, to say which clip is on its way
        for nm in list(files)[:n]:
            acc += files[nm].stat().st_size
            cum.append(acc)
        sent, start = 0, time.monotonic()

        def on_bytes(k):
            nonlocal sent
            sent += k
            idx = next((i + 1 for i, end in enumerate(cum) if sent < end), n)
            rate = sent / max(0.5, time.monotonic() - start)
            eta = max(1, round((total - sent) / rate / 60)) if 0 < sent < total else 0
            progress.set(15 + round(80 * sent / total), f"Šaljem {idx}. {greeting.of_clips(n)}", eta)

        up = upload.Uploader(self._cfg.server_url, self._cfg.device_token,
                             on_wait=lambda s: progress.set(progress.percent, "Veza je prekinuta. Čekam i nastavljam sama.", 0, force=True))
        if not up.health():  # no server at all: tell her now that the clips are safe, not after minutes of retries
            log.warning("server %s does not answer: package kept in %s", self._cfg.server_url, dest)
            self._js("offline", {})
            return
        progress.set(15, f"Šaljem 1. {greeting.of_clips(n)}", 0, force=True)
        receipt = up.send(manifest, files, on_bytes)
        progress.set(98, "Provjeravam da je sve stiglo", 0, force=True)
        state.write_text(json.dumps({"state": "confirmed", "package_id": manifest["package_id"],
                                     "receipt": receipt}), encoding="utf-8")
        # Decision D2: the receipt names every file with the hash this laptop computed, and a verified copy
        # stays in Videos\Nutricentar, so the camera is no longer the last copy. Only the clips of this
        # package are deleted, and only where wipe_camera is on (mom's laptop, set by install.ps1).
        if self._cfg.wipe_camera:
            # The card stays until the server has actually begun: a confirmed package that nobody started
            # would still leave her with an empty camera and no work in progress.
            started = self._wait_started(up, manifest["package_id"], receipt)
            if started:
                sent_names = {c["name"] for c in copied}
                wiped, problems = wipe.wipe([c for c in self._cam_clips if c.name in sent_names])
                log.info("package %s is being processed; camera wiped, %d files, %d problems",
                         manifest["package_id"], wiped, len(problems))
            else:
                log.warning("package %s is confirmed but the server has not started; camera left alone",
                            manifest["package_id"])
        else:
            started = True
            log.info("wipe_camera is off in client.toml: the camera keeps its clips")
        self._js("done", {"package": str(dest), "unplug": started})

    def _wait_started(self, up, pid: str, receipt: dict, seconds: int = 240) -> bool:
        """True once the server is working on it: a job past 'received', or a duplicate of one already there."""
        if receipt.get("duplicate_of"):
            return True
        import time
        t0 = time.monotonic()
        while time.monotonic() - t0 < seconds:
            try:
                st = up.job_state(pid).get("state") or ""
            except Exception as e:  # a flaky tailnet must not cost her the wipe
                log.warning("job state: %s", e)
                st = ""
            if st and st != "received":
                return True
            time.sleep(5)
        return False

    def on_drop(self, event: dict) -> None:
        """Dropped files: full paths come from pywebview (FACTS W2); the page knows which field."""
        found = []
        for f in event.get("dataTransfer", {}).get("files", []):
            path = f.get("pywebviewFullPath")
            found.append(files.check(path) if path else {"name": f.get("name", ""), "error": files.UNREADABLE})
        if found:
            self._js("addFiles", found)


class _Progress:
    """At most about 4 updates a second to the page."""

    def __init__(self, js):
        self.js, self.last, self.status, self.percent = js, 0.0, None, 0

    def set(self, percent: int, status: str, eta_min: int, force: bool = False) -> None:
        import time
        now = time.monotonic()
        self.percent = percent
        if force or status != self.status or now - self.last > 0.25:  # a new status line always shows
            self.last, self.status = now, status
            self.js("progress", {"percent": max(0, min(100, percent)), "status": status, "eta_min": eta_min})


def keep_running_on_x(window, api: Api) -> None:
    """Her click on X only hides the window. Every other close (Ctrl+C, Windows shutting down or logging off) goes through.

    Done on the native WinForms form because only its FormClosing event says why the window closes (CloseReason).
    Cancelling pywebview's own closing event instead also cancelled Ctrl+C and would have blocked a Windows shutdown.
    """
    import time

    for _ in range(100):
        if getattr(window, "native", None) is not None:
            break
        time.sleep(0.1)
    form = window.native
    if form is None:
        log.error("no native window: X will quit the app")
        return
    from System.Windows.Forms import CloseReason  # pythonnet, part of pywebview on Windows

    def on_form_closing(sender, args):
        if args.CloseReason == CloseReason.UserClosing:
            args.Cancel = True
            api.close()
        else:
            log.info("closing: %s", args.CloseReason)

    form.FormClosing += on_form_closing


def run(demo_mode: bool = True, debug: bool = False, after_update: str = "") -> None:
    """demo_mode: window opens at once with fake clips. Otherwise the app starts hidden and waits for the camera."""
    import webview
    from webview.dom import DOMEventHandler

    log.info("Mama Uploader %s starting (%s), log: %s", __version__, "demo" if demo_mode else "watch", setup_log())
    cfg = config.load()
    api = Api(demo.fake_clips() if demo_mode else [], demo_mode, cfg)
    window = webview.create_window(
        "Nutricentar",
        str(ui_dir() / "index.html"),
        js_api=api,
        width=976,
        height=679,
        resizable=False,
        hidden=not demo_mode,
        background_color="#f5f1e8",
        text_select=True,
    )
    api._attach(window)

    def bind(win):
        # The watcher starts at once, not after the page loads: a hidden window may never load it.
        if not demo_mode:
            keep_running_on_x(win, api)
            watcher = detect.Watcher(
                on_found=lambda cam: api.camera_found(cam.clips),
                on_gone=lambda root: api.camera_gone(),
                dev_mode=cfg.dev_mode,
            )
            watcher.start()
            log.info("waiting for the camera (dev_mode=%s)", cfg.dev_mode)
            if cfg.device_token:
                api._pending = pending.PendingSender(
                    package.videos_dir(),
                    lambda: upload.Uploader(cfg.server_url, cfg.device_token, waits=(10, 30)),
                    api._lock,
                )
                api._pending.start()
                log.info("packages that wait on this laptop are sent at start and every 15 min")
                # Block 5.4: report to the server and update itself while idle (ARCHITECTURE section 2)
                api._updater = update.Updater(cfg.server_url, cfg.device_token, config.app_dir(), package.videos_dir(),
                                              api.idle, api._lock)
                api._updater.start(exit_app=lambda: os._exit(0))
                log.info("report and update check at start and every hour")
            update.confirm_started(after_update)
            update.clean_after_update()
        win.events.loaded.wait()
        log.info("page loaded")
        win.dom.document.events.dragover += DOMEventHandler(lambda e: None, True, True, debounce=500)
        win.dom.document.events.drop += DOMEventHandler(api.on_drop, True, True)

    webview.start(bind, window, debug=debug)
