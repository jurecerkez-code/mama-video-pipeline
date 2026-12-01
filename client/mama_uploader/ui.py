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

from . import __version__, demo, files, greeting, package


def ui_dir() -> Path:
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent))
    return base / "ui"


class Api:
    """Every public method is callable from the page as window.pywebview.api.<name>()."""

    def __init__(self, clips: list[dict], demo_mode: bool):
        self._clips = clips
        self._demo = demo_mode
        self._window = None
        self._sending = False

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
        if self._window is not None:
            self._window.destroy()

    # internal
    def _send(self, choice: dict) -> None:
        clips = [{k: c[k] for k in ("name", "size", "sha256", "recorded_at")} for c in self._clips]
        manifest = package.build_manifest(choice, clips, package.device_name(), __version__)
        if self._demo:
            out = Path(tempfile.gettempdir()) / "mama-uploader-demo" / manifest["package_id"]
            (out / "prilozi").mkdir(parents=True, exist_ok=True)
            for a in choice.get("attachments") or []:
                shutil.copy2(a["path"], out / "prilozi" / Path(a["path"]).name)
            (out / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
            demo.simulate_send(self._clips, lambda p: self._js("progress", p))
            self._js("done", {"package": str(out)})
        else:
            raise NotImplementedError("real copy and upload arrive in Block 5.1")
        self._sending = False

    def on_drop(self, event: dict) -> None:
        """Dropped files: full paths come from pywebview (FACTS W2); the page knows which field."""
        found = []
        for f in event.get("dataTransfer", {}).get("files", []):
            path = f.get("pywebviewFullPath")
            found.append(files.check(path) if path else {"name": f.get("name", ""), "error": files.UNREADABLE})
        if found:
            self._js("addFiles", found)


def run(demo_mode: bool = True, debug: bool = False) -> None:
    import webview
    from webview.dom import DOMEventHandler

    clips = demo.fake_clips() if demo_mode else []
    api = Api(clips, demo_mode)
    window = webview.create_window(
        "Nutricentar",
        str(ui_dir() / "index.html"),
        js_api=api,
        width=976,
        height=679,
        resizable=False,
        background_color="#f5f1e8",
        text_select=True,
    )
    api._attach(window)

    def bind(win):
        win.events.loaded.wait()
        win.dom.document.events.dragover += DOMEventHandler(lambda e: None, True, True, debounce=500)
        win.dom.document.events.drop += DOMEventHandler(api.on_drop, True, True)

    webview.start(bind, window, debug=debug)
