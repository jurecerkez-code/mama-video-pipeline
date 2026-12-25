"""The window of mom's program without Windows: the real page of client/ui, served to a browser that the test clicks in.

ui.py talks to pywebview through a handful of calls (create_window, start, evaluate_js, show, hide, the Open dialog, dropped
files). They are all here, over HTTP, so ui.run() runs as it is. On Windows the test uses the real thing (WebView2) instead.

    MAMA_E2E_WINDOW    where the address of the page is written
    MAMA_E2E_DIALOG    a file with one path per line: what she picks in the Open dialog
"""
from __future__ import annotations

import json
import mimetypes
import os
import queue
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from types import SimpleNamespace
from urllib.parse import urlparse

BRIDGE = """<script>
(function () {
  const post = (path, body) => fetch(path, { method: 'POST', body: JSON.stringify(body) }).then(r => r.json());
  window.pywebview = { api: new Proxy({}, { get: (_, name) => name === 'then' ? undefined : (...a) => post('/api/' + name, a) }) };
  async function listen() {                    // what Python asks the page to do (evaluate_js), one after another
    for (;;) {
      let job;
      try { job = await post('/next', {}); } catch (e) { await new Promise(r => setTimeout(r, 500)); continue; }
      if (!job.code) continue;
      let value = null, error = null;
      try { value = (0, eval)(job.code); } catch (e) { error = String(e); }
      await post('/result', { id: job.id, value: value === undefined ? null : value, error });
    }
  }
  listen();
  window.dispatchEvent(new CustomEvent('pywebviewready'));
})();
</script></body>"""


class Event:
    def __init__(self):
        self.handlers, self._flag = [], threading.Event()

    def __iadd__(self, handler):
        self.handlers.append(handler)
        return self

    def set(self): self._flag.set()
    def is_set(self): return self._flag.is_set()
    def wait(self, timeout=None): return self._flag.wait(timeout)

    def fire(self, *args):
        for h in self.handlers:
            h(*args)


class FileDialog:
    OPEN, FOLDER, SAVE = 10, 20, 30


class Window:
    def __init__(self, title, url, js_api=None, hidden=False, **kw):
        self.title, self.page, self.js_api, self.visible = title, Path(url), js_api, not hidden
        self.on_top = False
        self.events = SimpleNamespace(loaded=Event(), closing=Event(), closed=Event())
        self.dom = SimpleNamespace(document=SimpleNamespace(events=SimpleNamespace(dragover=Event(), drop=Event())))
        self.native = SimpleNamespace(FormClosing=Event())
        self.shown = 0
        self._todo: queue.Queue = queue.Queue()
        self._answers: dict[int, dict] = {}
        self._n, self._lock, self._answered = 0, threading.Lock(), threading.Condition()
        self._end = threading.Event()

    def show(self):
        self.visible = True
        self.shown += 1

    def hide(self): self.visible = False
    def destroy(self): self._end.set()

    def evaluate_js(self, code):
        with self._lock:
            self._n += 1
            n = self._n
        self._todo.put({"id": n, "code": code})
        with self._answered:
            if not self._answered.wait_for(lambda: n in self._answers, timeout=20):
                raise TimeoutError("the page did not answer")
            a = self._answers.pop(n)
        if a.get("error"):
            raise RuntimeError(a["error"])
        return a.get("value")

    def create_file_dialog(self, kind=FileDialog.OPEN, allow_multiple=False, file_types=()):
        p = Path(os.environ.get("MAMA_E2E_DIALOG", ""))
        return [x for x in p.read_text(encoding="utf-8").splitlines() if x] if p.is_file() else None


_windows: list[Window] = []


def create_window(title, url, js_api=None, **kw):
    w = Window(title, url, js_api, hidden=kw.pop("hidden", False), **kw)
    _windows.append(w)
    return w


def _handler(w: Window):
    class H(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, *a): pass

        def _send(self, body: bytes, kind="application/json", code=200):
            self.send_response(code)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def _json(self, x, code=200): self._send(json.dumps(x, ensure_ascii=False).encode(), code=code)

        def do_GET(self):
            path = urlparse(self.path).path
            if path == "/state":
                return self._json({"visible": w.visible, "shown": w.shown, "title": w.title})
            f = w.page if path == "/" else (w.page.parent / path.lstrip("/")).resolve()
            if not f.is_file() or w.page.parent.resolve() not in [f.parent, *f.parents] and f != w.page:
                return self._json({}, 404)
            body = f.read_bytes()
            if f == w.page:
                body = body.replace(b"</body>", BRIDGE.encode())
            self._send(body, mimetypes.guess_type(f.name)[0] or "application/octet-stream")

        def do_POST(self):
            data = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"{}")
            path = urlparse(self.path).path
            if path == "/next":
                w.events.loaded.set()
                try:
                    return self._json(w._todo.get(timeout=20))
                except queue.Empty:
                    return self._json({})
            if path == "/result":
                with w._answered:
                    w._answers[data["id"]] = data
                    w._answered.notify_all()
                return self._json({})
            if path == "/x":            # her click on the X of the window
                args = SimpleNamespace(CloseReason="UserClosing", Cancel=False)
                w.native.FormClosing.fire(None, args)
                return self._json({"stays": args.Cancel})
            if path == "/drop":
                w.dom.document.events.drop.fire({"dataTransfer": {"files": [{"name": Path(p).name, "pywebviewFullPath": p} for p in data["paths"]]}})
                return self._json({})
            name = path.removeprefix("/api/")
            if name.startswith("_") or not callable(getattr(w.js_api, name, None)):
                return self._json({"error": f"no {name}"}, 404)
            return self._json(getattr(w.js_api, name)(*data))
    return H


def start(func=None, args=None, debug=False, **kw):
    w = _windows[0]
    http = ThreadingHTTPServer(("127.0.0.1", 0), _handler(w))
    http.daemon_threads = True
    threading.Thread(target=http.serve_forever, daemon=True).start()
    where = os.environ.get("MAMA_E2E_WINDOW")
    if where:
        tmp = Path(where).with_suffix(".tmp")
        tmp.write_text(f"http://127.0.0.1:{http.server_address[1]}", encoding="utf-8")
        os.replace(tmp, where)
    if func:
        threading.Thread(target=func, args=(args if isinstance(args, tuple) else (args,)) if args is not None else (), daemon=True).start()
    w._end.wait()
