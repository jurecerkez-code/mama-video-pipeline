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
import subprocess
import sys
import tempfile
import threading
from pathlib import Path

from . import __version__, awake, config, demo, detect, files, finished, greeting, media, package, pending, raw, sound, update, upload, videos, wipe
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
        self._visible = False  # she has the window in front of her
        self._watcher = None   # VideosWatcher: asks the server again soon after she sent something
        self._cameras = None   # detect.Watcher: is the camera plugged in when she opens the window herself
        self._media = None     # media.Media, started with the first cover or video
        self._saved = None     # the last downloaded file, for "Pokaži u mapi"
        self._next: list = []  # clips of a camera that came while an earlier send was running: shown when that is done
        self._touched = 0.0    # when she last clicked or typed (time.monotonic)
        self._videos = videos.Videos(self._cfg.server_url, self._cfg.device_token, config.app_dir() / "cache") \
            if self._cfg.device_token else None

    IDLE_AFTER_S = 60 * 60

    def idle(self) -> bool:
        """Nothing being sent and nobody at the window: the only time the app may switch to a new version. A window left open,
        or only minimised, counts as nobody after an hour; before 25 Dec such a laptop never got an update."""
        import time
        if self._sending or self._clips or self._cam_clips:
            return False
        return not self._visible or time.monotonic() - self._touched > self.IDLE_AFTER_S

    def touched(self) -> dict:
        """She clicked or typed (the page says so at most once a minute)."""
        import time
        self._touched = time.monotonic()
        return {"ok": True}

    def _use_camera(self, cam_clips: list) -> None:
        """Remember the camera's clips twice: as objects for the wipe and as dicts for the page."""
        self._cam_clips = list(cam_clips)
        self._clips = [c.for_window() for c in self._cam_clips]

    def camera_found(self, cam_clips: list) -> None:
        """The watcher found the camera. Clips the server already confirmed are deleted first (decision D2,
        a package that waited on the laptop was sent later); only new clips reach the window."""
        clips = list(cam_clips)
        if self._sending:      # another camera, or the same one pulled out and put back: nothing on screen changes under her
            self._next = clips
            return
        if self._cfg.wipe_camera:
            old = wipe.already_sent(clips, wipe.confirmed(package.videos_dir()))
            if old:
                log.info("%d clips on the camera are already on the server: deleting them", len(old))
                wipe.wipe(old)
                clips = [c for c in clips if c not in old]
                if not clips:
                    self._cam_clips, self._clips = [], []
                    self._show(lambda: self._js("done", {"package": "", "there": "sent"}))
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
        self._visible = True
        self.touched()
        self._to_front()
        log.info("window shown with %d clips", len(self._clips))
        if self._window.events.loaded.wait(20):
            fill()
        else:
            log.error("page did not load within 20 s")

    def _to_front(self) -> None:
        """Windows keeps a background app's window behind the active one; a moment on top brings it forward, and out of the taskbar when
        she minimised it: pywebview's show() leaves it there, so neither the camera nor her own icon opened anything (FACTS W12)."""
        self._on_top(True)
        threading.Timer(1.5, self._on_top, args=(False,)).start()

    def _on_top(self, on: bool) -> None:
        """Said to the window's own thread, never done from this one. pywebview's `on_top` does it from here and keeps Python's lock
        while Windows waits for the window, and the window may be waiting for that lock: then her whole program stands still, the
        camera watcher too, until the laptop is restarted (25 Dec 2026, FACTS W11, tests/e2e/window_stress.py)."""
        try:
            form = getattr(self._window, "native", None)
            if not hasattr(form, "BeginInvoke"):      # not Windows: the window of a test
                self._window.on_top = on
                return
            import ctypes
            from System import Action  # pythonnet, part of pywebview on Windows

            def front() -> None:
                hwnd, user = ctypes.c_void_p(form.Handle.ToInt64()), ctypes.windll.user32
                if on and user.IsIconic(hwnd):
                    user.ShowWindow(hwnd, 9)          # SW_RESTORE: a maximised one comes back maximised
                form.TopMost = on
            form.BeginInvoke(Action(front))
        except Exception:
            log.exception("could not bring the window to the front")

    def camera_gone(self) -> None:
        """Camera unplugged before she sent: hide and forget. Nothing else on screen may vanish with it: after a send she is
        told to unplug, and by then she may be watching a video. While sending, Block 5.1 handles it (R4)."""
        self._next = []
        if self._sending or not self._cam_clips:
            return
        self._clips, self._cam_clips = [], []
        if self._window is not None:
            log.info("window hidden: the camera was unplugged before sending")
            self._visible = False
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
            "camera": n > 0,  # without clips the three "send" cards would lead nowhere
            "clips": [{"time": c.get("time", ""), "duration_s": c.get("duration_s", 0)} for c in self._clips],
            "demo": self._demo,
            "videos": self._videos is not None,  # "Moji videi" needs the server, so a laptop without a token hides it
            "theme": theme_get(),
        }

    # ---------------------------------------------------------- Moji videi (Block 7.2, decision D23)
    def _call(self, fn, *a) -> dict:
        if self._videos is None:
            return {"ok": False, "error": "Ovaj laptop nije spojen na server. Javi Juri."}
        try:
            return {"ok": True, **fn(*a)}
        except videos.VideosError as e:
            return {"ok": False, "error": str(e)}
        except Exception:  # noqa: BLE001 - the page shows one plain sentence, the log keeps the rest
            log.exception("videos call failed")
            return {"ok": False, "error": "Nešto nije u redu. Javi Juri."}

    def _url(self, p: Path) -> str:
        """A cached video or cover as an address the window may load (media.py)."""
        if self._media is None:
            self._media = media.Media(p.parent)
        return self._media.url(p)

    def videos_list(self) -> dict:
        def go():
            items = self._videos.list()
            for v in items:
                v["cover"] = ""
            for v in [x for x in items if x.get("version")][:12]:      # covers for the first screenful
                try:
                    v["cover"] = self._url(self._videos.local_cover(v["id"], v["version"]))
                except videos.VideosError:
                    v["cover"] = ""
            return {"videos": items}
        return self._call(go)

    def video_open(self, job: str, n: int = 0) -> dict:
        def go():
            d = self._videos.get(job, n)
            k = int(d.get("shown") or d["versions"][-1]["n"])
            d["src"] = self._url(self._videos.local_video(job, k))
            d["shown"] = k
            return d
        return self._call(go)

    def video_send(self, job: str, n: int, items: list) -> dict:
        r = self._call(lambda: self._videos.send_changes(job, int(n), list(items)))
        self._poke()
        return r

    def video_restore(self, job: str, n: int) -> dict:
        def go():
            r = self._videos.restore(job, int(n))
            videos.mark_seen(config.app_dir(), job, int(r.get("version", 0)))
            return r
        return self._call(go)

    def video_download(self, job: str, n: int) -> dict:
        """"Preuzmi video": the full quality file into its own tidy folder (finished.py)."""
        def go():
            d = self._videos.get(job, n)
            k = int(d.get("shown") or n)
            root = finished.base(self._cfg.finished_dir)
            try:
                folder = finished.folder_for(root, config.app_dir(), d)
            except OSError as e:
                raise videos.VideosError(f"Ne mogu otvoriti mapu {root}. Javi Juri.") from e
            newest = k == max([v["n"] for v in d.get("versions") or []] or [k])
            self._saved = self._videos.download(job, k, folder / finished.file_name(d, 1 if newest else k),
                                                lambda p: self._js("downloading", p))
            log.info("video %s v%d saved to %s", job, k, self._saved)
            if not newest:
                finished.remember(config.app_dir(), job, self._saved)
                return {"file": self._saved.name, "folder": folder.name, "deleted": []}
            # Her yes to this version (D25): the older ones go on the server and on this laptop.
            finished.replaced(config.app_dir(), job, self._saved)
            raw.taken(config.app_dir(), job)
            gone = self._videos.keep(job, k)
            if gone:
                log.info("video %s: older versions %s deleted", job, gone)
            return {"file": self._saved.name, "folder": folder.name, "deleted": gone}
        return self._call(go)

    def show_saved(self) -> dict:
        """Opens Windows Explorer on the file she just downloaded."""
        if self._saved is None or not self._saved.exists():
            return {"ok": False, "error": "Video više nije u toj mapi. Preuzmi ga ponovno."}
        if sys.platform == "win32":
            subprocess.Popen(f'explorer /select,"{self._saved}"')
        return {"ok": True}

    def has_video(self, job: str) -> bool:
        """The server has a finished video of this job (raw.py asks before old clips go)."""
        try:
            return bool(self._videos and self._videos.get(job).get("versions"))
        except videos.VideosError:
            return False

    def _poke(self) -> None:
        if self._watcher is not None:
            self._watcher.poke()

    def set_theme(self, mode: str) -> dict:
        theme_set(mode)
        return {"ok": True, "theme": theme_get()}

    def open_by_her(self) -> None:
        """She clicked the app's icon. A window that is already open, a send or her clips only come forward, so nothing
        she was doing is lost; with the camera plugged in she gets its clips; otherwise her videos."""
        if self._window is None:
            return
        if self._visible or self._sending or self._clips:
            self._window.show()
            self._visible = True
            self.touched()
            self._to_front()
            return
        for root in list(getattr(self._cameras, "cameras", {}) or {}):
            cam = detect.find_camera(root, self._cfg.dev_mode)
            if cam:
                self.camera_found(cam.clips)
                return
        if self._videos is None:
            self._show(lambda: self._js("reset", self.get_start()))
        else:
            self.open_videos()

    def open_videos(self, fresh: list | None = None) -> bool:
        """A new finished video, or her click with no camera: show the window on "Moji videi", never over a send.
        False: not now (her clips or a send are on screen), the watcher asks again."""
        if self._window is None:
            return False
        if self._sending or self._clips:   # a new version waits in the watcher until she is done
            return False
        was_open = self._visible
        self._show(lambda: self._js("openVideos", {"fresh": fresh or [], "was_open": was_open}))
        if fresh and not sound.play_ready(ui_dir()):
            self._js("readySound", {})
        return True

    def add_clips(self) -> dict:
        """"Dodaj snimke s laptopa": videos from any folder instead of the camera. They are only read: the wipe works
        on _cam_clips, and these never go there, so nothing on her laptop is ever deleted."""
        import webview

        chosen = self._window.create_file_dialog(webview.FileDialog.OPEN, allow_multiple=True,
                                                 file_types=("Video (*.mp4;*.mov)",))
        return self.take_clips(chosen or [])

    def take_clips(self, paths) -> dict:
        names, bad = {c["name"].lower() for c in self._clips}, 0
        for p in map(Path, paths):
            clip = detect.clip_from(p) if p.suffix.lower() in (".mp4", ".mov") else None
            if clip is None or clip.duration_s <= 0:
                bad += 1
            elif clip.name.lower() not in names:      # the same name twice cannot be in one package
                names.add(clip.name.lower())
                self._clips.append(clip.for_window())
        self._clips.sort(key=lambda c: c["recorded_at"])
        log.info("%d clips added from the laptop, %d refused", len(paths) - bad, bad)
        return {"ok": not bad, "start": self.get_start(),
                "error": "Ta datoteka nije video koji mogu otvoriti." if bad else ""}

    def pick_files(self) -> list[dict]:
        """Normal Windows Open dialog, Word or text files (FACTS W3)."""
        import webview  # imported here so the pure modules and tests do not need it

        chosen = self._window.create_file_dialog(
            webview.FileDialog.OPEN, allow_multiple=True, file_types=files.DIALOG_FILTER
        )
        return [files.check(p) for p in (chosen or [])]

    def send(self, choice: dict) -> dict:
        if self._sending:
            return {"ok": False, "error": "Još šaljem prethodne snimke. Pričekaj da završim pa pošalji ove."}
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
            if self._next and not self._sending:      # the camera that came while she was sending: its turn
                clips, self._next = self._next, []
                self._clips, self._cam_clips = [], []
                threading.Thread(target=self.camera_found, args=(clips,), daemon=True).start()
                return
            log.info("window hidden: closed by her (X or U redu)")
            self._clips, self._cam_clips = [], []
            self._visible = False
            self._window.hide()
            # Off this thread: X calls close() on the window's own thread, where evaluate_js would wait for itself.
            threading.Thread(target=self._js, args=("hidden", {}), daemon=True).start()

    def charging(self, on: bool) -> None:
        """The camera is on the cable but was not told to give its clips (detect.Watcher): one screen that says what to tap. The page
        takes it away again with the camera; when the clips come, camera_found shows them instead."""
        if on and not (self._window is None or self._sending or self._clips):
            was_open = self._visible
            self._show(lambda: self._js("charging", {"on": True, "was_open": was_open}))
        elif not on and self._visible:
            self._js("charging", {"on": False})

    # internal
    def _send(self, choice: dict) -> None:
        box = None        # the package on this laptop, once every clip in it is copied and checked
        try:
            if self._demo:
                self._send_simulated(choice)
                return
            with awake.while_sending():
                box = self._copy(choice)
                if box is not None:
                    self._deliver(box)
        except Exception as e:  # noqa: BLE001 - every end of a send has its own screen, and none of them says more than is true
            log.exception("sending failed")
            if package.is_disk_full(e):
                screen, what = "lowDisk", {}
            elif box is None:       # E5 would say "spremljene na laptopu", and they are not
                screen, what = "notCopied", {}
            else:
                screen, what = "offline", {"access": not isinstance(e, upload.NoAccess)}
            self._say(screen, what)
        finally:
            self._sending = False
        if self._pending:
            self._pending.poke()  # the server answers: send anything that waited

    def _say(self, screen: str, what: dict) -> None:
        """A screen she must see even when she closed the window while the clips were on their way."""
        if self._visible or self._window is None:
            self._js(screen, what)
        else:
            self._show(lambda: self._js(screen, what))

    def _send_simulated(self, choice: dict) -> None:
        """Demo: the package goes to Temp and sending is played back."""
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

    def _copy(self, choice: dict) -> dict | None:
        """Everything into Videos\\Nutricentar and checked, or nothing: what a pulled cable leaves half done is deleted, because
        only a whole package is ever sent. None: there is no room, and nothing was copied."""
        clips, cam = list(self._clips), list(self._cam_clips)
        need = sum(c["size"] for c in clips) + sum(Path(a["path"]).stat().st_size for a in choice.get("attachments") or [])
        if not package.has_room(package.videos_dir(), need):
            # Screen E6 before anything is copied: the clips stay on the camera, nothing is deleted.
            log.warning("not enough free space for %d bytes in %s: nothing copied", need, package.videos_dir())
            self._say("lowDisk", {})
            return None
        progress = _Progress(self._js)
        dest = package.videos_dir() / dt.datetime.now().strftime("%Y-%m-%d_%H%M%S")
        total, done = sum(c["size"] for c in clips) or 1, 0

        def on_copy(k):
            nonlocal done
            done += k
            progress.set(round(15 * done / total), "Kopiram snimke na laptop", 0)
        try:
            copied = [{"name": c["name"], "size": c["size"], "recorded_at": c["recorded_at"],
                       "sha256": package.copy_verified(Path(c["path"]), dest / c["name"], on_copy)} for c in clips]
            local = {**choice, "attachments": []}
            for a in choice.get("attachments") or []:
                target = package.free_name(dest / "prilozi" / Path(a["path"]).name)      # two parts may both have a "tekst.docx"
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(a["path"], target)
                local["attachments"].append({**a, "path": str(target)})
            manifest = package.build_manifest(local, copied, package.device_name(), __version__)
            (dest / "skripta.txt").write_text("\n\n".join(t for t in manifest["scripts"] if t), encoding="utf-8")
            (dest / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
            package.write_state(dest, {"state": "local_ok", "package_id": manifest["package_id"]})
        except BaseException:
            shutil.rmtree(dest, ignore_errors=True)
            raise
        log.info("copied and verified %d clips to %s", len(copied), dest)
        return {"dest": dest, "manifest": manifest, "progress": progress, "cam": [c for c in cam if c.name in {x["name"] for x in copied}]}

    def _deliver(self, box: dict) -> None:
        """Upload with resume, check the server's receipt, empty the camera. The receipt names every file with the hash this laptop
        computed, and a verified copy stays in Videos\\Nutricentar, so the camera is no longer the last copy (decision D2)."""
        import time

        dest, manifest, progress = box["dest"], box["manifest"], box["progress"]
        files = pending.files_of(dest, manifest)
        n = len(manifest["clips"])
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
            progress.set(15 + round(83 * sent / total), f"Šaljem {idx}. {greeting.of_clips(n)}", eta)

        if not self._cfg.device_token:      # never a thank you for clips that went nowhere; they go once Jure has set it up
            raise upload.NoAccess("client.toml has no device_token")
        up = upload.Uploader(self._cfg.server_url, self._cfg.device_token,
                             on_wait=lambda s: progress.set(progress.percent, "Veza je prekinuta. Čekam i nastavljam.", 0, force=True))
        if not up.health():  # no server at all: tell her now that the clips are safe, not after minutes of retries
            log.warning("server %s does not answer: package kept in %s", self._cfg.server_url, dest)
            self._say("offline", {"access": True})
            return
        if not self._lock.acquire(blocking=False):
            progress.set(15, "Prvo šaljem prethodne snimke", 0, force=True)      # a package that waited since yesterday
            self._lock.acquire()
        try:
            progress.set(15, f"Šaljem 1. {greeting.of_clips(n)}", 0, force=True)
            start = time.monotonic()
            receipt = up.send(manifest, files, on_bytes)
        finally:
            self._lock.release()
        progress.set(99, "Provjeravam da je sve stiglo", 0, force=True)
        package.write_state(dest, {"state": "confirmed", "package_id": manifest["package_id"], "receipt": receipt})
        if self._cfg.wipe_camera:      # only on mom's laptop (install.ps1), and only the clips of this package
            wiped, problems = wipe.wipe(box["cam"])
            log.info("package %s confirmed; camera wiped, %d files, %d problems", manifest["package_id"], wiped, len(problems))
        else:
            log.info("wipe_camera is off in client.toml: the camera keeps its clips")
        same = receipt.get("duplicate_of")
        self._js("done", {"package": str(dest), "there": receipt.get("state", "") if same else ""})
        # The clips are on the server: a finished video may open the window from now on, also when she walks away
        # from this screen without pressing "U redu".
        self._clips, self._cam_clips = [], []
        self._poke()   # from now on the watcher looks for the finished video every minute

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


MIN_SIZE = (976, 679)       # every screen fits in this without scrolling (tests/ui/moji_videi.js)
BEST_SIZE = (1320, 900)


def work_area() -> tuple[int, int]:
    """Her screen without the taskbar, in the units pywebview takes (before Windows' 125 % or 150 % scaling)."""
    if sys.platform != "win32":
        return 1366, 728
    import ctypes
    from ctypes import wintypes
    r = wintypes.RECT()
    if not ctypes.windll.user32.SystemParametersInfoW(0x0030, 0, ctypes.byref(r), 0):   # SPI_GETWORKAREA
        return 1366, 728
    try:
        scale = ctypes.windll.user32.GetDpiForSystem() / 96   # 1.0 as long as Windows scales for this program
    except AttributeError:
        scale = 1.0
    return round((r.right - r.left) / scale), round((r.bottom - r.top) / scale)


def window_size(w: int, h: int) -> tuple[int, int]:
    """The size after "Vrati u prozor" (it opens maximized): as large as helps, never larger than her screen."""
    return max(min(BEST_SIZE[0], w - 40), min(MIN_SIZE[0], w)), max(min(BEST_SIZE[1], h - 24), min(MIN_SIZE[1], h))


def run(demo_mode: bool = True, debug: bool = False, after_update: str = "") -> None:
    """demo_mode: window opens at once with fake clips. Otherwise the app starts hidden and waits for the camera."""
    import webview
    from webview.dom import DOMEventHandler

    log.info("Mama Uploader %s starting (%s), log: %s", __version__, "demo" if demo_mode else "watch", setup_log())
    cfg = config.load()
    api = Api(demo.fake_clips() if demo_mode else [], demo_mode, cfg)
    size = window_size(*work_area())
    window = webview.create_window(
        "Nutricentar",
        str(ui_dir() / "index.html"),
        js_api=api,
        width=size[0],
        height=size[1],
        resizable=True,
        min_size=MIN_SIZE,
        maximized=True,          # the whole screen: nothing small, nothing to scroll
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
                on_charging=api.charging,
            )
            watcher.start()
            api._cameras = watcher
            log.info("waiting for the camera (dev_mode=%s)", cfg.dev_mode)
            IconWatcher(api).start()   # her icon
            api._watcher = VideosWatcher(api)
            api._watcher.start()       # and every new video open the window
            if cfg.device_token:
                api._pending = pending.PendingSender(
                    package.videos_dir(),
                    lambda: upload.Uploader(cfg.server_url, cfg.device_token, waits=(10, 30)),
                    api._lock,
                    lambda: raw.clean(package.videos_dir(), config.app_dir(), cfg.keep_raw_days, api.has_video),
                    api._poke,      # a video is being made from now on: look for it every minute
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

    # One folder for WebView2's own files: in its private mode every start leaves a new one in Temp, for ever.
    webview.start(bind, window, debug=debug, private_mode=False, storage_path=str(config.app_dir() / "webview"))


# ------------------------------------------------------------------ light or dark (Block 7.2)
SETTINGS = "settings.json"
THEMES = ("auto", "light", "dark")


def theme_get() -> str:
    try:
        t = json.loads((config.app_dir() / SETTINGS).read_text(encoding="utf-8")).get("theme", "auto")
    except (OSError, ValueError):
        t = "auto"
    return t if t in THEMES else "auto"


def theme_set(mode: str) -> None:
    p = config.app_dir() / SETTINGS
    try:
        d = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        d = {}
    d["theme"] = mode if mode in THEMES else "auto"
    p.write_text(json.dumps(d), encoding="utf-8")


class IconWatcher(threading.Thread):
    """Opens the window when she clicks the icon while the program already runs: a signal file, looked at twice a second. On its own,
    because the other watcher may be waiting twenty seconds for a server that is asleep or far too busy, and an icon that does nothing
    is clicked again and again (the whole path on a machine at its limit, 25 Dec 2026)."""

    def __init__(self, api: "Api"):
        super().__init__(daemon=True)
        self.api = api

    def step(self) -> None:
        if videos.take_signal(config.app_dir()):
            self.api.open_by_her()

    def run(self) -> None:
        import time
        while True:
            try:
                self.step()
            except Exception:  # noqa: BLE001 - the next click must work again
                log.exception("the icon")
            time.sleep(0.5)


class VideosWatcher(threading.Thread):
    """Opens the window when a new version is finished on the server. It asks the server every minute while a video is being made or
    waits for Jure's "Pusti mami", and every ten minutes otherwise; a laptop without a device token has nothing to ask."""

    POLL_S = 600
    BUSY_S = 60

    def __init__(self, api: "Api"):
        super().__init__(daemon=True)
        self.api = api
        self.waiting: list = []   # finished, not shown yet: she was sending or had clips on screen
        self.next = 0.0           # when to ask the server again (time.monotonic)
        self.poked = False

    def poke(self) -> None:
        """She sent clips or changes: a video is on its way, ask soon. A mark of its own, because an answer that was already
        on its way back ("nothing is being made") would write over the time."""
        self.poked = True

    def step(self, now: float) -> None:
        if (self.poked or now >= self.next) and self.api._videos is not None:
            self.poked = False
            self.next = now + self.BUSY_S      # also after an error: the server may be back in a minute
            items = self.api._videos.list()
            if all(v.get("status") == "gotov" for v in items):
                self.next = now + self.POLL_S
            fresh = videos.new_versions(config.app_dir(), items)
            if fresh:
                log.info("new finished video(s): %s", [v["id"] for v in fresh])
                ids = {v["id"] for v in fresh}
                self.waiting = [v for v in self.waiting if v["id"] not in ids] + fresh
        if self.waiting and self.api.open_videos(self.waiting):
            self.waiting = []

    def run(self) -> None:
        import time
        while True:
            try:
                self.step(time.monotonic())
            except videos.VideosError as e:
                log.info("videos check: %s", e)
            except Exception:  # noqa: BLE001 - never stop the watcher
                log.exception("videos watcher")
            time.sleep(1)
