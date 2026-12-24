"""Resumable upload to the inbox (ARCHITECTURE section 3, D7). 1 MB chunks; after a drop it asks the server
for the offset and continues; the server's receipt must name every file with the hash the laptop computed."""
from __future__ import annotations

import time
from pathlib import Path
from typing import Callable
from urllib.parse import quote

import requests

from .log import log

CHUNK = 1024 * 1024     # one piece has 60 s: with 8 MB a line slower than 1.1 Mbit/s never got a single piece through
RETRY_WAITS = (10, 30, 60, 120, 300)  # ARCHITECTURE "Client numbers": then screen E5


class SendFailed(Exception):
    """Retries exhausted or the server refused: the package stays on the laptop and the camera is not wiped."""


class Refused(SendFailed):
    """The server answers and will not take this package as it is: trying again right away changes nothing."""


class NoAccess(SendFailed):
    """HTTP 401: this laptop's token is not (or no longer) on the server's list. Only Jure can fix that."""


def failed(what: str, r: requests.Response) -> SendFailed:
    kind = NoAccess if r.status_code == 401 else SendFailed if r.status_code >= 500 or r.status_code in (408, 429) else Refused
    return kind(f"{what}: HTTP {r.status_code} {r.text[:200]}")


class Uploader:
    def __init__(self, server_url: str, token: str, waits: tuple = RETRY_WAITS, timeout: float = 60,
                 on_wait=lambda seconds: None):
        self.base = server_url.rstrip("/")
        self.on_wait = on_wait  # tells the window that the connection dropped and it waits
        self.s = requests.Session()
        self.s.headers["Authorization"] = f"Bearer {token}"
        self.waits, self.timeout = waits, timeout

    def _call(self, method: str, path: str, timeout: float | None = None, **kw) -> requests.Response:
        """One request with the retry waits; returns the response for any HTTP status (callers decide)."""
        for attempt in range(len(self.waits) + 1):
            try:
                return self.s.request(method, self.base + path, timeout=timeout or self.timeout, **kw)
            except requests.RequestException as e:
                if attempt == len(self.waits):
                    raise SendFailed(f"{method} {path}: {e}") from e
                log.warning("%s %s failed (%s), retrying in %s s", method, path, e, self.waits[attempt])
                self.on_wait(self.waits[attempt])
                time.sleep(self.waits[attempt])
        raise SendFailed("unreachable")

    def health(self) -> bool:
        try:
            return self.s.get(self.base + "/v1/health", timeout=10).ok
        except requests.RequestException:
            return False

    def _file(self, pid: str, name: str, path: Path, on_bytes: Callable[[int], None]) -> None:
        url = f"/v1/packages/{pid}/files/{quote(name, safe='')}"
        size = path.stat().st_size
        r = self._call("HEAD", url)
        if r.status_code != 200:
            raise failed(f"HEAD {name}", r)
        offset = int(r.headers.get("Upload-Offset", 0))
        on_bytes(offset)
        with open(path, "rb") as f:
            while offset < size:
                f.seek(offset)
                chunk = f.read(CHUNK)
                r = self._call("PATCH", url, data=chunk, headers={"Upload-Offset": str(offset),
                                                                  "Content-Type": "application/offset+octet-stream"})
                if r.status_code in (204, 409):  # 409: the server has a different offset, continue from there
                    new = int(r.headers.get("Upload-Offset", offset))
                else:
                    raise failed(f"PATCH {name}", r)
                on_bytes(new - offset)
                offset = new

    def send(self, manifest: dict, files: dict[str, Path], on_bytes: Callable[[int], None]) -> dict:
        pid = manifest["package_id"]
        r = self._call("POST", "/v1/packages", json=manifest)
        if r.status_code != 200:
            raise failed("create package", r)
        for name, path in files.items():
            self._file(pid, name, path, on_bytes)
        for _ in range(2):  # a 422 names a file the server dropped: send it again from 0, once
            r = self._call("POST", f"/v1/packages/{pid}/finalize", timeout=900)      # it reads every byte again: 8 GB on an old disk
            if r.status_code == 200:
                break
            if r.status_code == 422:
                bad = r.json().get("detail", {}).get("file")
                log.warning("server hash differs for %s, sending it again", bad)
                self._file(pid, bad, files[bad], lambda n: None)
                continue
            raise failed("finalize", r)
        else:
            raise SendFailed("finalize failed twice")
        receipt = r.json()
        want = {c["name"]: c["sha256"] for c in manifest["clips"]}
        want.update({a["name"]: a["sha256"] for a in manifest.get("attachments", [])})
        if receipt.get("files") != want:
            raise SendFailed("receipt does not match the laptop's hashes")
        return receipt
