"""Mom's "Moji videi" (Block 7.2, decision D23): her finished videos, inside the same app she sends clips with.

Why in her app and not a web page: she already has the app, the app already reaches the server over Tailscale with
its device token, so there is no link, no login and no second program. The video is copied to this laptop and
played from disk, because a <video> element cannot send the token, and a copy plays smoothly on a slow connection.

    Videos(server_url, token, cache).list()                  her videos, newest first
    .get(job)                                                versions, the map of what is where, her changes
    .local_video(job, n) / .local_cover(job, n)              a copy on disk (downloaded once, kept for CACHE_KEEP)
    .send_changes(job, n, items) / .restore(job, n)          to the server (pipeline/changes.py)

Also here: the signal file a second start ("Moji videi" on the desktop) leaves for the running app, and the
memory of which versions she has already seen, so the app can open by itself when a new video is ready.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

import requests

from .log import log

CACHE_KEEP = 8           # copies of videos kept on her laptop (about 25 MB each)
COVERS_KEEP = 40         # and of their covers, for the list (about 0.6 MB each)
SIGNAL = "show-videos.flag"
SEEN = "seen-videos.json"
TIMEOUT = 20


class VideosError(Exception):
    """The server said no or could not be reached; the text is for her screen."""


def refused(r: requests.Response) -> VideosError:
    """What the server does not explain itself. 401: a new server that never met this laptop, or a token that was taken away."""
    return VideosError("Ovaj laptop nije spojen na server. Javi Juri." if r.status_code == 401
                       else f"Na serveru nešto nije u redu ({r.status_code}). Javi Juri.")


class Videos:
    def __init__(self, server_url: str, token: str, cache: Path):
        self.base = server_url.rstrip("/")
        self.s = requests.Session()
        self.s.headers["Authorization"] = f"Bearer {token}"
        self.cache = Path(cache)

    def _get(self, path: str, **kw) -> requests.Response:
        try:
            r = self.s.get(self.base + path, timeout=TIMEOUT, **kw)
        except requests.RequestException as e:
            raise VideosError("Server se ne javlja. Provjeri internet pa probaj ponovno.") from e
        if r.status_code == 404:
            raise VideosError("Tog videa više nema na serveru.")
        if not r.ok:
            raise refused(r)
        return r

    def _post(self, path: str, body: dict) -> dict:
        try:
            r = self.s.post(self.base + path, json=body, timeout=TIMEOUT)
        except requests.RequestException as e:
            raise VideosError("Server se ne javlja. Promjene nisu poslane, probaj ponovno.") from e
        if r.status_code in (400, 409):         # 409: a sentence for her. 400: this program asked wrongly, and she gets no English for it
            said = (r.json() or {}).get("detail") if r.status_code == 409 else ""
            raise VideosError(str(said or "Ne mogu poslati te promjene."))
        if not r.ok:
            raise refused(r)
        return r.json()

    def list(self) -> list[dict]:
        return self._get("/v1/videos").json().get("videos", [])

    def get(self, job: str, n: int = 0) -> dict:
        return self._get(f"/v1/videos/{job}", params={"n": int(n or 0)}).json()

    def _fetch(self, url: str, dest: Path) -> Path:
        if dest.exists() and dest.stat().st_size > 0:
            os.utime(dest)   # used again: kept longer by the cleanup
            return dest
        dest.parent.mkdir(parents=True, exist_ok=True)
        part = dest.with_suffix(dest.suffix + ".part")
        try:
            with self.s.get(self.base + url, stream=True, timeout=TIMEOUT) as r:
                if not r.ok:
                    raise VideosError("Video se ne može preuzeti sa servera. Probaj ponovno.")
                with open(part, "wb") as f:
                    for chunk in r.iter_content(1 << 20):
                        f.write(chunk)
        except requests.RequestException as e:
            raise VideosError("Veza je prekinuta dok sam preuzimao video. Probaj ponovno.") from e
        part.replace(dest)
        self.clean()
        return dest

    def local_video(self, job: str, n: int) -> Path:
        return self._fetch(f"/v1/videos/{job}/v/{n}/video", self.cache / f"{job}_v{n}.mp4")

    def local_cover(self, job: str, n: int) -> Path:
        return self._fetch(f"/v1/videos/{job}/v/{n}/cover", self.cache / f"{job}_v{n}.png")

    def download(self, job: str, n: int, dest: Path, on_percent=lambda p: None) -> Path:
        """Version n in full quality to dest. A file that is already whole is not fetched again."""
        dest.parent.mkdir(parents=True, exist_ok=True)
        part = dest.with_name(dest.name + ".part")
        try:
            with self.s.get(f"{self.base}/v1/videos/{job}/v/{n}/download", stream=True, timeout=TIMEOUT) as r:
                if not r.ok:
                    raise VideosError("Video se ne može preuzeti sa servera. Probaj ponovno.")
                total, got = int(r.headers.get("Content-Length") or 0), 0
                if total and dest.exists() and dest.stat().st_size == total:
                    return dest
                with open(part, "wb") as f:
                    for chunk in r.iter_content(1 << 20):
                        f.write(chunk)
                        got += len(chunk)
                        if total:
                            on_percent(min(99, 100 * got // total))
            if total and got != total:
                raise VideosError("Veza je prekinuta dok sam preuzimao video. Probaj ponovno.")
            part.replace(dest)
        except requests.RequestException as e:
            raise VideosError("Veza je prekinuta dok sam preuzimao video. Probaj ponovno.") from e
        except PermissionError as e:
            raise VideosError("Taj video je otvoren u drugom programu. Zatvori ga pa probaj ponovno.") from e
        except OSError as e:
            raise VideosError("Video se ne može spremiti. Možda je disk pun. Javi Juri.") from e
        finally:
            part.unlink(missing_ok=True)
        return dest

    def clean(self) -> None:
        """Keep the CACHE_KEEP videos used last, and their covers; the server keeps every version anyway."""
        for kind, keep in (("*.mp4", CACHE_KEEP), ("*.png", COVERS_KEEP)):
            for p in sorted(self.cache.glob(kind), key=lambda p: p.stat().st_mtime, reverse=True)[keep:]:
                try:
                    p.unlink()
                except OSError:
                    pass
        for p in self.cache.glob("*.part"):
            try:
                p.unlink()
            except OSError:
                pass

    def send_changes(self, job: str, n: int, items: list[dict]) -> dict:
        return self._post(f"/v1/videos/{job}/changes", {"version": n, "items": items})

    def keep(self, job: str, n: int) -> list[int]:
        """She has the newest version on her laptop: the server and this laptop let the older ones go (D25).
        Never an error for her: her video is saved, and the next download tries again."""
        try:
            gone = self._post(f"/v1/videos/{job}/keep", {"version": n}).get("deleted", [])
        except VideosError as e:
            log.info("older versions of %s stay for now: %s", job, e)
            return []
        for k in gone:
            for ext in (".mp4", ".png"):
                try:
                    (self.cache / f"{job}_v{k}{ext}").unlink(missing_ok=True)
                except OSError:
                    pass
        return gone

    def restore(self, job: str, n: int) -> dict:
        return self._post(f"/v1/videos/{job}/restore", {"version": n})


# ------------------------------------------------------------- opening the window from outside
def leave_signal(app_dir: Path) -> None:
    """She clicked the app's icon, also while it already runs hidden: ask it to show its window."""
    (Path(app_dir) / SIGNAL).write_text("1", encoding="utf-8")


def take_signal(app_dir: Path) -> bool:
    p = Path(app_dir) / SIGNAL
    if not p.exists():
        return False
    try:
        p.unlink()
    except OSError:
        pass
    return True


FROZEN_AFTER_S = 90      # a healthy one looks every second, and after the longest wait for a server that is not there well within this


def nobody_takes_it(app_dir: Path, seconds: float = FROZEN_AFTER_S) -> bool:
    """She clicked, and the copy that runs did not take the signal: it stands still."""
    import time
    end = time.monotonic() + seconds
    while (Path(app_dir) / SIGNAL).exists():
        if time.monotonic() > end:
            return True
        time.sleep(0.5)
    return False


def mark_seen(app_dir: Path, job: str, version: int) -> None:
    """A version she made herself by "Vrati ovu": no sound and no "video je gotov" for it."""
    p = Path(app_dir) / SEEN
    try:
        seen = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return
    seen[job] = max(int(seen.get(job, 0)), int(version))
    p.write_text(json.dumps(seen), encoding="utf-8")


def new_versions(app_dir: Path, videos: list[dict]) -> list[dict]:
    """Finished versions she has not been shown yet; remembers them so each opens the window once.
    The first run only remembers what is there, so installing the app does not pop up old videos.
    Only a finished version is remembered: the server saves a new one while its mail is still going out, and a look in those
    seconds (25 Dec 2026, on Windows) wrote it down as shown. She was never called for that video."""
    p = Path(app_dir) / SEEN
    try:
        seen = json.loads(p.read_text(encoding="utf-8"))
        first = False
    except (OSError, ValueError):
        seen, first = {}, True
    done = [v for v in videos if v.get("status") == "gotov"]
    fresh = [v for v in done if int(v.get("version", 0)) > int(seen.get(v["id"], 0))]
    for v in done:
        seen[v["id"]] = max(int(seen.get(v["id"], 0)), int(v.get("version", 0)))
    try:
        p.write_text(json.dumps(seen), encoding="utf-8")
    except OSError as e:
        log.warning("cannot remember seen videos: %s", e)
    return [] if first else fresh
