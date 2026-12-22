"""Gives the window the videos and covers that the app keeps in its cache.

pywebview serves the page from http://127.0.0.1:<port>, and a page from http may not load file:// videos or pictures:
WebView2 blocks them and she sees empty frames (22 Dec 2026, Jure's laptop). So the app serves its cache folder
itself: only on this laptop, only behind a random path, only files directly in that folder. It answers byte ranges,
which the player needs to jump on the timeline.
"""
from __future__ import annotations

import mimetypes
import re
import secrets
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import quote, unquote

CHUNK = 1 << 18


class Media:
    def __init__(self, folder: Path):
        self.folder, self.key = Path(folder), secrets.token_urlsafe(16)
        media = self

        class Handler(BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"

            def log_message(self, *a):
                pass

            def do_HEAD(self):
                self.answer(body=False)

            def do_GET(self):
                self.answer(body=True)

            def refuse(self, code: int):
                self.send_response(code)
                self.send_header("Content-Length", "0")
                self.end_headers()

            def answer(self, body: bool):
                p = media.find(self.path)
                if p is None:
                    return self.refuse(404)
                size = p.stat().st_size
                start, end, code = 0, size - 1, 200
                m = re.fullmatch(r"bytes=(\d*)-(\d*)", self.headers.get("Range", ""))
                if m and (m[1] or m[2]):
                    code = 206
                    if m[1]:
                        start, end = int(m[1]), min(int(m[2] or size - 1), size - 1)
                    else:
                        start = max(0, size - int(m[2]))
                    if start > end:
                        self.send_response(416)
                        self.send_header("Content-Range", f"bytes */{size}")
                        self.send_header("Content-Length", "0")
                        self.end_headers()
                        return None
                self.send_response(code)
                self.send_header("Content-Type", mimetypes.guess_type(p.name)[0] or "application/octet-stream")
                self.send_header("Accept-Ranges", "bytes")
                self.send_header("Content-Length", str(end - start + 1))
                if code == 206:
                    self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
                self.end_headers()
                if not body:
                    return None
                left = end - start + 1
                try:
                    with open(p, "rb") as f:
                        f.seek(start)
                        while left > 0:
                            data = f.read(min(CHUNK, left))
                            if not data:
                                break
                            self.wfile.write(data)
                            left -= len(data)
                except OSError:      # the player jumped elsewhere and closed this request
                    self.close_connection = True
                return None

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.server.daemon_threads = True
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def find(self, path: str) -> Path | None:
        m = re.fullmatch(rf"/{re.escape(self.key)}/([^/\\?]+)(\?.*)?", path)
        if not m:
            return None
        name = unquote(m[1])
        if name in (".", "..") or re.search(r"[/\\:]", name):
            return None
        p = self.folder / name
        return p if p.is_file() else None

    def url(self, p: Path) -> str:
        return f"http://127.0.0.1:{self.server.server_address[1]}/{self.key}/{quote(Path(p).name)}"
