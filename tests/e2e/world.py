"""The two companies the pipeline talks to, on this computer: Nebius (the model) and Gmail (the mail).

Both only listen on 127.0.0.1. Nothing the test sends leaves the machine and no real key or password is needed."""
from __future__ import annotations

import base64
import json
import re
import socketserver
import ssl
import subprocess
import threading
from email import message_from_bytes, policy
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

PASSWORD = "abcdefghijklmnop"


# ------------------------------------------------------------------ the model
def reply(messages: list[dict]) -> str:
    """What a content model says: the picture is fine, no word was misheard, clips go to parts in their order."""
    content = messages[0]["content"]
    text = content if isinstance(content, str) else " ".join(p.get("text", "") for p in content)
    if isinstance(content, list):
        fine = "yes" if "looking into the lens" in text or "Is this picture red" in text else "no"
        return json.dumps({"answer": fine, "why": "proba"})
    if "SHOWN:" in text:
        return '{"texts": []}'
    if "proofread the captions" in text:
        return '{"words": []}'
    if m := re.search(r"recorded a series of (\d+) short videos", text):
        n, numbers = int(m[1]), [int(x) for x in re.findall(r"(?m)^(\d+)\. ", text.split("in recording order:")[-1])]
        size = max(1, len(numbers) // n)
        parts = [numbers[i * size:(i + 1) * size] for i in range(n)]
        parts[-1] += numbers[n * size:]
        return json.dumps({"parts": parts, "left_out": [], "problem": ""})
    return json.dumps({"word": "crjeva"})


class Nebius:
    def __init__(self, port: int = 0):
        self.asked: list[dict] = []      # {"picture": bytes of it, "text": ...} for every question
        self.silent = False              # True: the model does not answer (HTTP 503)
        world = self

        class H(BaseHTTPRequestHandler):
            def log_message(self, *a): pass

            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                content = body["messages"][0]["content"]
                pics = [] if isinstance(content, str) else [p["image_url"]["url"] for p in content if p["type"] == "image_url"]
                world.asked.append({"picture": sum(len(p) for p in pics) * 3 // 4, "text": str(content)[:300], "key": self.headers.get("Authorization", "")})
                out = json.dumps({"choices": [{"message": {"content": reply(body["messages"])}}]}).encode()
                self.send_response(503 if world.silent else 200)
                self.send_header("Content-Length", str(len(out)))
                self.end_headers()
                self.wfile.write(out)
        self.http = ThreadingHTTPServer(("127.0.0.1", port), H)
        self.url = f"http://127.0.0.1:{self.http.server_address[1]}/v1/"
        threading.Thread(target=self.http.serve_forever, daemon=True).start()


# ------------------------------------------------------------------ the mail
def certificate(folder: Path) -> tuple[Path, Path]:
    """A certificate for `localhost`; the server's Python trusts it through SSL_CERT_FILE, as it trusts Gmail's in real life."""
    folder.mkdir(parents=True, exist_ok=True)
    crt, key = folder / "mail.crt", folder / "mail.key"
    if not crt.exists():
        subprocess.run(["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-days", "2", "-subj", "/CN=localhost", "-addext",
                        "subjectAltName=DNS:localhost,IP:127.0.0.1", "-keyout", str(key), "-out", str(crt)], check=True, capture_output=True)
    return crt, key


class Gmail:
    """STARTTLS, login with the app password, SIZE like Gmail. Every mail is kept in `letters` and as a file."""

    def __init__(self, folder: Path, port: int = 0, size: int = 35_882_577):
        self.folder, self.letters, self.refuses = Path(folder), [], False
        self.folder.mkdir(parents=True, exist_ok=True)
        crt, key = certificate(self.folder)
        self.crt = crt
        ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        ctx.load_cert_chain(crt, key)
        world = self

        class H(socketserver.StreamRequestHandler):
            def say(self, *lines):
                for i, x in enumerate(lines):
                    self.wfile.write((x if i == len(lines) - 1 else x.replace(" ", "-", 1)).encode() + b"\r\n")
                self.wfile.flush()

            def handle(self):
                self.say("220 localhost ready")
                secure = logged = False
                to: list[str] = []
                while line := self.rfile.readline().decode("utf-8", "replace").strip():
                    word = line.upper()
                    if word.startswith(("EHLO", "HELO")):
                        self.say("250 localhost", f"250 SIZE {size}", "250 AUTH PLAIN LOGIN" if secure else "250 STARTTLS")
                    elif word == "STARTTLS":
                        self.say("220 go ahead")
                        self.request = ctx.wrap_socket(self.request, server_side=True)
                        self.rfile, self.wfile = self.request.makefile("rb"), self.request.makefile("wb")
                        secure = True
                    elif word.startswith("AUTH PLAIN"):
                        given = base64.b64decode(line.split()[2]).split(b"\0")[2].decode()
                        logged = secure and given.replace(" ", "") == PASSWORD
                        self.say("235 ok" if logged else "535 wrong app password")
                    elif word.startswith("MAIL"):
                        to = []
                        self.say("250 ok" if logged and not world.refuses else "530 not now")
                    elif word.startswith("RCPT"):
                        to.append(re.search(r"<(.+?)>", line)[1])
                        self.say("250 ok")
                    elif word == "DATA":
                        self.say("354 go")
                        raw = bytearray()
                        while (part := self.rfile.readline()) != b".\r\n":
                            raw += part[1:] if part.startswith(b"..") else part
                        n = len(world.letters) + 1
                        (world.folder / f"mail-{n}.eml").write_bytes(bytes(raw))
                        world.letters.append((to, message_from_bytes(bytes(raw), policy=policy.default)))
                        self.say("250 kept")
                    elif word == "QUIT":
                        self.say("221 bye")
                        return
                    else:
                        self.say("250 ok")

        class S(socketserver.ThreadingTCPServer):
            daemon_threads = allow_reuse_address = True
        self.tcp = S(("127.0.0.1", port), H)
        self.port = self.tcp.server_address[1]
        threading.Thread(target=self.tcp.serve_forever, daemon=True).start()


def text_of(letter) -> str:
    return letter.get_body(preferencelist=("plain",)).get_content()


def video_of(letter) -> bytes:
    return next((a.get_payload(decode=True) for a in letter.iter_attachments()), b"")
