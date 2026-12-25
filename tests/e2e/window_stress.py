"""Windows only: her window is called, hidden and spoken to from several threads at once, as the camera watcher, the look for new
videos and her own clicks do it, only much faster. At the end the program must still answer.

    python tests/e2e/window_stress.py [seconds] [--old]

On 25 Dec 2026 one whole path in four stood still for good a moment after the window had come to the front, without a word in the log.
`--old` brings that way back (`window.on_top` from another thread), to see it stop. The clock that ends a frozen program is faulthandler's:
it runs outside Python's lock and prints where every thread stands. First of all a window she minimised has to come back."""
from __future__ import annotations

import faulthandler
import sys
import tempfile
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "client"))

import webview  # noqa: E402
from mama_uploader import config, ui  # noqa: E402

FROZEN_AFTER_S = 25


def main(argv: list[str]) -> int:
    old = "--old" in argv
    seconds = next((float(a) for a in argv if a.replace(".", "").isdigit()), 60.0)
    here = Path(tempfile.mkdtemp(prefix="mama-prozor-"))
    config.app_dir = lambda: here
    api = ui.Api([], False, config.Config())
    if old:
        api._on_top = lambda on: setattr(api._window, "on_top", on)
    window = webview.create_window("Nutricentar proba", str(ui.ui_dir() / "index.html"), js_api=api, hidden=True, width=1000, height=700)
    api._attach(window)
    count, stop, failed = {"shown": 0, "hidden": 0, "asked": 0}, threading.Event(), []

    def again(name: str, do, every: float) -> None:
        while not stop.is_set():
            do()
            count[name] += 1
            stop.wait(every)

    def comes_back(show, win) -> bool:
        import ctypes
        user = ctypes.windll.user32
        there = lambda: (w := user.FindWindowW(None, "Nutricentar proba")) and user.IsWindowVisible(w) and not user.IsIconic(w)
        win.minimize()
        time.sleep(1)
        assert not there(), "the trial did not minimise the window"
        show()
        time.sleep(3)
        return bool(there())

    def hammer(win) -> None:
        show = lambda: api._show(lambda: api._js("reset", api.get_start()))
        show()
        failed.append(not comes_back(show, win))
        print("a minimised window comes back:", "no" if failed[0] else "yes", flush=True)
        for args in (("shown", show, 0.21), ("hidden", api.close, 0.34), ("asked", lambda: win.evaluate_js("window.pywebview.api.get_start().then(() => 1); 1"), 0.05)):
            threading.Thread(target=again, args=args, daemon=True).start()
        end, was = time.monotonic() + seconds, None
        while time.monotonic() < end:
            faulthandler.dump_traceback_later(FROZEN_AFTER_S, exit=True)
            was = dict(count)
            time.sleep(2)
            if count == was:                  # a lock of ours, not Python's: this thread still runs
                time.sleep(FROZEN_AFTER_S)
        stop.set()
        time.sleep(2)
        faulthandler.cancel_dump_traceback_later()
        print(f"still answers after {seconds:.0f} s: {count}", flush=True)
        win.destroy()

    faulthandler.dump_traceback_later(FROZEN_AFTER_S + 35, exit=True)
    webview.start(hammer, window, private_mode=False, storage_path=str(here / "webview"))
    return int(any(failed))


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
