"""The window (decision D13): one local HTML page in client/ui/, drawn by WebView2 through pywebview.

Python side of the page: start data, file checks, the Open dialog, dropped files, sending.
Facts: FACTS W1 to W4 (WebView2, pywebviewFullPath, create_file_dialog, PyInstaller).
"""
from __future__ import annotations

import datetime as dt
import json
import math
import shutil
import sys
import tempfile
import threading
from pathlib import Path

from . import __version__, config, demo, detect, files, greeting, package
from .log import log
from .log import setup as setup_log


def ui_dir() -> Path:
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent))
    return base / "ui"


class Api:
    """Every public method is callable from the page as window.pywebview.api.<name>()."""

    def __init__(self, clips: list[dict], demo_mode: bool):
        self._clips = clips
        self._demo = demo_mode  # True: fake clips; False: clips from the camera the watcher found
        self._window = None
        self._sending = False

    def set_clips(self, clips: list[dict]) -> None:
        """The watcher found a camera: show its clips and open the window."""
        self._clips = clips
        if self._window is None:
            return
        # Show first: a hidden window may not load its page until it is shown. The page asks
        # get_start() itself when it loads; reset() covers a page that was already loaded.
        self._window.show()
        self._to_front()
        log.info("window shown with %d clips", len(clips))
        if self._window.events.loaded.wait(20):
            self._js("reset", self.get_start())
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
        self._clips = []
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
            self._clips = []
            self._window.hide()

    # internal
    def _send(self, choice: dict) -> None:
        """Until Block 5.1 copies and uploads, the package is written to Temp and sending is simulated."""
        try:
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
        finally:
            self._sending = False

    def on_drop(self, event: dict) -> None:
        """Dropped files: full paths come from pywebview (FACTS W2); the page knows which field."""
        found = []
        for f in event.get("dataTransfer", {}).get("files", []):
            path = f.get("pywebviewFullPath")
            found.append(files.check(path) if path else {"name": f.get("name", ""), "error": files.UNREADABLE})
        if found:
            self._js("addFiles", found)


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


def run(demo_mode: bool = True, debug: bool = False) -> None:
    """demo_mode: window opens at once with fake clips. Otherwise the app starts hidden and waits for the camera."""
    import webview
    from webview.dom import DOMEventHandler

    log.info("Mama Uploader %s starting (%s), log: %s", __version__, "demo" if demo_mode else "watch", setup_log())
    cfg = config.load()
    api = Api(demo.fake_clips() if demo_mode else [], demo_mode)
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
                on_found=lambda cam: api.set_clips([c.for_window() for c in cam.clips]),
                on_gone=lambda root: api.camera_gone(),
                dev_mode=cfg.dev_mode,
            )
            watcher.start()
            log.info("waiting for the camera (dev_mode=%s)", cfg.dev_mode)
        win.events.loaded.wait()
        log.info("page loaded")
        win.dom.document.events.dragover += DOMEventHandler(lambda e: None, True, True, debounce=500)
        win.dom.document.events.drop += DOMEventHandler(api.on_drop, True, True)

    webview.start(bind, window, debug=debug)
