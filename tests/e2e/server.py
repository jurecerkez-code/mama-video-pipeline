"""Jure's server, in two shapes with the same words: `Here` (this computer: its own settings, inbox, worker, mamactl) and
`Machine` (a whole Ubuntu that server/deploy/setup.sh made: systemd, the real Hermes, the real Whisper), driven through docker exec."""
from __future__ import annotations

import json
import os
import re
import shlex
import shutil
import signal
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

import world

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


NIGHT = """
import datetime as dt, sys
sys.path.insert(0, {root!r})
from pipeline import clients, config, db, housekeeping
clients.sync = lambda *a, **k: None          # no download from GitHub in a test
cfg = config.load(); data = config.data_dir(cfg)
print("\\n".join(housekeeping.night(data, db.connect(data), cfg, apply=True, now=dt.datetime.now(dt.timezone.utc) + dt.timedelta(days={days}))))
"""


class Broken(AssertionError):
    pass


def check(ok, what: str) -> None:
    if not ok:
        raise Broken(what)


def wait(what: str, cond, seconds: float, every: float = 0.25):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        got = cond()
        if got:
            return got
        time.sleep(every)
    raise Broken(f"waited {seconds:.0f} s for: {what}")


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class Server:
    """What both have in common: everything is asked the way Jure asks it, with mamactl, or read from the data folder."""
    url: str
    slow = 1            # how much longer things may take

    def ctl(self, *args: str, ok=(0,)) -> str:
        r = self.run(*args)
        check(r.returncode in ok, f"mamactl {' '.join(args)} ended with {r.returncode}: {(r.stdout + r.stderr)[-1500:]}")
        return r.stdout

    def answers(self) -> bool:
        try:
            with urllib.request.urlopen(self.url + "/v1/health", timeout=2) as r:
                return r.status == 200
        except OSError:
            return False

    def jobs(self) -> dict[str, str]:
        rows = [json.loads(x) for x in self.ctl("jobs", "--last", "50").splitlines() if x.startswith("{")]
        return {r["id"]: r["state"] for r in reversed(rows)}

    def install_line(self) -> str:
        """What Jure types on the new laptop."""
        said = self.ctl("device", "add", "mama-laptop")
        line = re.search(r"irm (http\S+)/novi/\d{6} \| iex", said)
        check(line and line[1] == self.url, f"the line for the new laptop does not carry the server's address: {said}")
        return line[0]

    def token(self) -> tuple[str, str]:
        """(token, address) as that line brings them, for a laptop without PowerShell."""
        line = re.search(r"/novi/(\d{6})", self.install_line())
        with urllib.request.urlopen(f"{self.url}/novi/{line[1]}", timeout=10) as r:
            script = r.read().decode()
        got = re.search(r"-Token '([\w-]+)' -Server '([^']+)'", script)
        check(got and got[2] == self.url, f"the installer has no token or a wrong address: {script[-300:]}")
        return got[1], got[2]

    def versions(self, job: str) -> list[str]:
        return [n for n in self.names(f"jobs/{job}/versions") if n[1:].isdigit()]


class Here(Server):
    def __init__(self, work: Path, gmail: world.Gmail, nebius: world.Nebius):
        self.work, self.data = work / "server", work / "server" / "data"
        self.data.mkdir(parents=True)
        self.port, self.procs = free_port(), {}
        self.url = f"http://127.0.0.1:{self.port}"
        music = self.work / "music.mp3"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "sine=f=220:d=60", "-af", "tremolo=f=2:d=0.5", str(music)], check=True)
        stand = HERE / "stand_ins"
        nt = os.name == "nt"
        editor = self.work / ("editor-python.cmd" if nt else "editor-python")
        hermes = self.work / ("hermes.cmd" if nt else "hermes")
        py = os.environ.get("MAMA_EDITOR_PY") or sys.executable
        if nt:
            editor.write_text(f'@set "PYTHONPATH={stand}"\r\n@"{py}" %*\r\n', encoding="utf-8")
            hermes.write_text(f'@"{sys.executable}" "{stand / "hermes.py"}" %*\r\n', encoding="utf-8")
        else:
            editor.write_text(f'#!/bin/sh\nPYTHONPATH="{stand}" exec "{py}" "$@"\n', encoding="utf-8")
            hermes.write_text(f'#!/bin/sh\nexec "{sys.executable}" "{stand / "hermes.py"}" "$@"\n', encoding="utf-8")
            editor.chmod(0o755), hermes.chmod(0o755)
        env_file = self.work / "mama.env"
        env_file.write_text("\n".join([
            f"DATA_DIR={self.data}", "PIPELINE_MODE=shadow", "INBOX_BIND=127.0.0.1", f"INBOX_PORT={self.port}", f"REVIEW_BASE_URL={self.url}",
            f"NEBIUS_BASE_URL={nebius.url}", "NEBIUS_API_KEY=test-key", "MAMA_VLM_GATE=1", "SMTP_HOST=localhost", f"SMTP_PORT={gmail.port}",
            "SMTP_USER=jure@example.com", f"SMTP_APP_PASSWORD={world.PASSWORD}", "MAIL_JURE=jure@example.com", "MAIL_MOM=mama@example.com",
            f"MAMA_MUSIC={music}", "MAMA_RENDER_PRESET=ultrafast", "MAMA_MIN_FREE_GB=1", "MAMA_GUARD_PCT=0.5", "MAMA_MIRROR=0"]) + "\n", encoding="utf-8")
        self.env = {**os.environ, "MAMA_ENV": str(env_file), "MAMA_EDITOR_PY": str(editor), "MAMA_HERMES": str(hermes),
                    "SSL_CERT_FILE": str(gmail.crt), "PYTHONUTF8": "1"}

    def run(self, *args: str) -> subprocess.CompletedProcess:
        return subprocess.run([sys.executable, str(ROOT / "server" / "mamactl.py"), *args], env=self.env, capture_output=True, text=True, encoding="utf-8")

    def start(self, name: str) -> None:
        log = open(self.work / f"{name}.log", "ab")
        self.procs[name] = subprocess.Popen([sys.executable, str(ROOT / "server" / "mamactl.py"), {"inbox": "dev"}.get(name, name)],
                                            env={**self.env, "PYTHONUNBUFFERED": "1"}, stdout=log, stderr=subprocess.STDOUT, start_new_session=os.name != "nt")
        if name == "inbox":
            wait("the inbox answers", self.answers, 30)

    def stop(self, name: str) -> None:
        """A power cut: the process and everything it started are gone at once."""
        p = self.procs.pop(name, None)
        if p is None:
            return
        if os.name == "nt":
            subprocess.run(["taskkill", "/f", "/t", "/pid", str(p.pid)], capture_output=True)
        else:
            try:
                os.killpg(p.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
        p.wait(10)

    def off(self) -> None:
        for name in list(self.procs):
            self.stop(name)

    def night(self, days: int) -> str:
        r = subprocess.run([sys.executable, "-c", NIGHT.format(root=str(ROOT / "server"), days=days)], env=self.env, capture_output=True, text=True, encoding="utf-8")
        check(r.returncode == 0, r.stderr[-800:])
        return r.stdout

    def names(self, rel: str) -> list[str]:
        d = self.data / rel
        return sorted(p.name for p in d.iterdir()) if d.is_dir() else []

    def read(self, rel: str) -> bytes:
        return (self.data / rel).read_bytes()

    def mb(self, rel: str = ".") -> float:
        return sum(p.stat().st_size for p in (self.data / rel).rglob("*") if p.is_file()) / 1e6

    def tail(self, name: str, n: int = 40) -> str:
        p = self.work / f"{name}.log"
        return "\n".join(p.read_text(encoding="utf-8", errors="replace").splitlines()[-n:]) if p.exists() else ""


class Machine(Server):
    """The server that setup.sh installed in the container `name`. Its settings point to the Nebius and the Gmail of world.py."""
    slow = 6

    def __init__(self, name: str, url: str, user: str = "jure"):
        self.name, self.url, self.user = name, url, user

    def sh(self, line: str, user: str | None = None) -> subprocess.CompletedProcess:
        return subprocess.run(["docker", "exec", self.name, "su", "-", user or self.user, "-c", line], capture_output=True, text=True, encoding="utf-8", errors="replace")

    def run(self, *args: str) -> subprocess.CompletedProcess:
        return self.sh("mamactl " + " ".join(shlex.quote(a) for a in args))

    def start(self, name: str) -> None:
        check(self.sh(f"systemctl start mama-{name}", "root").returncode == 0, f"mama-{name} does not start")
        if name == "inbox":
            wait("the inbox answers", self.answers, 60)

    def stop(self, name: str) -> None:
        self.sh(f"systemctl kill -s SIGKILL mama-{name}; systemctl stop mama-{name}", "root")

    def off(self) -> None:
        pass

    def night(self, days: int) -> str:
        repo = f"/home/{self.user}/mama-video-pipeline/server"
        r = subprocess.run(["docker", "exec", "-i", self.name, "su", "-", self.user, "-c", f"{repo}/.venv/bin/python -"], input=NIGHT.format(root=repo, days=days),
                           capture_output=True, text=True, encoding="utf-8")
        check(r.returncode == 0, r.stderr[-800:])
        return r.stdout

    def names(self, rel: str) -> list[str]:
        return sorted(self.sh(f"ls -1 /data/{shlex.quote(rel)} 2>/dev/null").stdout.splitlines())

    def read(self, rel: str) -> bytes:
        return subprocess.run(["docker", "exec", self.name, "cat", f"/data/{rel}"], capture_output=True).stdout

    def mb(self, rel: str = ".") -> float:
        return int((self.sh(f"du -sk /data/{rel} 2>/dev/null").stdout.split() or ["0"])[0]) / 1e3

    def tail(self, name: str, n: int = 40) -> str:
        return self.sh(f"journalctl -u mama-{name} -n {n} --no-pager", "root").stdout
