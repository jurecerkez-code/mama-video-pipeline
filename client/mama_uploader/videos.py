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
SIGNAL = "show-videos.flag"
SEEN = "seen-videos.json"
TIMEOUT = 20


class VideosError(Exception):
    """The server said no or could not be reached; the text is for her screen."""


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
            raise VideosError(f"Server je odgovorio greškom ({r.status_code}). Javi Juri.")
        return r

    def _post(self, path: str, body: dict) -> dict:
        try:
            r = self.s.post(self.base + path, json=body, timeout=TIMEOUT)
        except requests.RequestException as e:
            raise VideosError("Server se ne javlja. Promjene nisu poslane, probaj ponovno.") from e
        if r.status_code in (400, 409):
            raise VideosError(str((r.json() or {}).get("detail") or "Ne mogu poslati te promjene."))
        if not r.ok:
            raise VideosError(f"Server je odgovorio greškom ({r.status_code}). Javi Juri.")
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

    def clean(self) -> None:
        """Keep the CACHE_KEEP videos used last, and their covers; the server keeps every version anyway."""
        vids = sorted(self.cache.glob("*.mp4"), key=lambda p: p.stat().st_mtime, reverse=True)
        for p in vids[CACHE_KEEP:]:
            for q in (p, p.with_suffix(".png")):
                try:
                    q.unlink()
                except OSError:
                    pass
        for p in self.cache.glob("*.part"):
            try:
                p.unlink()
            except OSError:
                pass

    def send_changes(self, job: str, n: int, items: list[dict]) -> dict:
        return self._post(f"/v1/videos/{job}/changes", {"version": n, "items": items})

    def restore(self, job: str, n: int) -> dict:
        return self._post(f"/v1/videos/{job}/restore", {"version": n})


# ------------------------------------------------------------- opening the window from outside
def leave_signal(app_dir: Path) -> None:
    """A second start (the desktop shortcut) while the app already runs: ask it to show "Moji videi"."""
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


def new_versions(app_dir: Path, videos: list[dict]) -> list[dict]:
    """Finished versions she has not been shown yet; remembers them so each opens the window once.
    The first run only remembers what is there, so installing the app does not pop up old videos."""
    p = Path(app_dir) / SEEN
    try:
        seen = json.loads(p.read_text(encoding="utf-8"))
        first = False
    except (OSError, ValueError):
        seen, first = {}, True
    fresh = [v for v in videos if v.get("status") == "gotov" and int(v.get("version", 0)) > int(seen.get(v["id"], 0))]
    for v in videos:
        seen[v["id"]] = max(int(seen.get(v["id"], 0)), int(v.get("version", 0)))
    try:
        p.write_text(json.dumps(seen), encoding="utf-8")
    except OSError as e:
        log.warning("cannot remember seen videos: %s", e)
    return [] if first else fresh
