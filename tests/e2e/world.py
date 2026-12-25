"""The two companies the pipeline talks to, on this computer: Nebius (the model) and Gmail (the mail).

Both only listen on 127.0.0.1. Nothing the test sends leaves the machine and no real key or password is needed.

    python tests/e2e/world.py <folder>     Gmail on port 2525 and Nebius on 9999, for a server that setup.sh makes (server-install.yml);
                                           the certificate it has to trust is <folder>/mail.crt
"""
from __future__ import annotations

import base64
import json
import re
import socketserver
import ssl
import subprocess
import sys
import threading
import time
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


def session(messages: list[dict]) -> dict:
    """The model behind a real Hermes session (tests with a whole machine): its first answer runs stand_ins/hermes.py in Hermes' own
    terminal, its second ends the session. So Hermes, its profile, its skill and its tools are real, and only the taste is not."""
    text = " ".join(m["content"] if isinstance(m["content"], str) else " ".join(p.get("text", "") for p in m["content"] or [])
                    for m in messages if m["role"] == "user")
    if any(m["role"] == "tool" for m in messages):
        return {"role": "assistant", "content": "Gotovo, decision.json i config.json su zapisani."}
    job, skill = re.search(r"(?m)^job_dir: (.+)$", text), re.search(r"(?m)^skill_dir: (.+)$", text)
    if not job or not skill:
        return {"role": "assistant", "content": "RADI"}
    script = Path(skill[1]).parents[1] / "tests" / "e2e" / "stand_ins" / "hermes.py"
    return {"role": "assistant", "content": None, "tool_calls": [{"index": 0, "id": "call_1", "type": "function", "function": {
        "name": "terminal", "arguments": json.dumps({"command": f"python3 {script.as_posix()} --query-file {job[1]}/task.md"})}}]}


class Nebius:
    def __init__(self, port: int = 0):
        self.asked: list[dict] = []      # {"picture": bytes of it, "text": ...} for every question
        self.sessions: list[dict] = []   # what a real Hermes was told
        self.silent = False              # True: the model does not answer (HTTP 503)
        world = self

        class H(BaseHTTPRequestHandler):
            def log_message(self, *a): pass

            def do_GET(self):
                self.answer(json.dumps({"object": "list", "data": [{"id": "deepseek-ai/DeepSeek-V4.1-Flash-1017", "context_length": 163840}]}).encode())

            def answer(self, out: bytes, kind: str = "application/json"):
                self.send_response(503 if world.silent else 200)
                self.send_header("Content-Type", kind)
                self.send_header("Content-Length", str(len(out)))
                self.end_headers()
                self.wfile.write(out)

            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                if body.get("tools"):                                   # only Hermes brings tools along
                    said = session(body["messages"])
                    world.sessions.append({"tools": [t["function"]["name"] for t in body["tools"]], "said": said})
                    end = "tool_calls" if said.get("tool_calls") else "stop"
                    whole = {"id": "x", "object": "chat.completion", "created": 1, "model": body.get("model"), "usage": {"prompt_tokens": 9, "completion_tokens": 9, "total_tokens": 18}}
                    if not body.get("stream"):
                        return self.answer(json.dumps({**whole, "choices": [{"index": 0, "message": said, "finish_reason": end}]}).encode())
                    parts = [{**whole, "object": "chat.completion.chunk", "usage": None, "choices": [{"index": 0, "delta": said, "finish_reason": None}]},
                             {**whole, "object": "chat.completion.chunk", "choices": [{"index": 0, "delta": {}, "finish_reason": end}]}]
                    return self.answer(("".join(f"data: {json.dumps(p)}\n\n" for p in parts) + "data: [DONE]\n\n").encode(), "text/event-stream")
                content = body["messages"][0]["content"]
                pics = [] if isinstance(content, str) else [p["image_url"]["url"] for p in content if p["type"] == "image_url"]
                world.asked.append({"picture": sum(len(p) for p in pics) * 3 // 4, "text": str(content)[:300], "key": self.headers.get("Authorization", "")})
                self.answer(json.dumps({"choices": [{"message": {"content": reply(body["messages"])}}]}).encode())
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


if __name__ == "__main__":
    gmail, nebius, seen = Gmail(Path(sys.argv[1]), 2525), Nebius(9999), 0
    print("ready", flush=True)
    while True:
        time.sleep(1)
        for to, letter in gmail.letters[seen:]:
            print("mail", to, letter["Subject"], "|", " / ".join(text_of(letter).split("\n"))[:300], flush=True)
            seen += 1
