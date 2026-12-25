"""Mom's app from a distance (Block 5.4, ARCHITECTURE section 2 "Report and remote update").

Published client: DATA_DIR/client/latest.json and DATA_DIR/client/MamaUploader-<version>.exe. The app asks
/v1/client/latest at start and every hour, downloads a newer exe over Tailscale, checks its SHA 256 and
switches to it only while idle.

Where the exe comes from:
- `mamactl client sync`: the newest `client-v*` release of the public GitHub repo (no login needed since the
  repo is public; GITHUB_TOKEN is used when set). The release's `MamaUploader.exe.sha256`, when present, must
  match the download.
- `mamactl client publish <exe> --version X`: by hand, for an immediate update.

A new laptop: `mamactl device add mama-laptop` gives a six digit code, and one short line typed on that laptop swaps it for the
program with a token of its own (`invite`, `installer`).

Reports: every device posts its version, waiting packages, free disk and its last log lines; `mamactl devices`
lists them and `mamactl maintenance` sends a Telegram when a device has been silent for 7 days.
"""
from __future__ import annotations

import base64
import datetime as dt
import hashlib
import json
import os
import re
import secrets
import shutil
import tempfile
import urllib.request
from pathlib import Path

from . import db

REPO = "jurecerkez-code/mama-video-pipeline"
EXE = "MamaUploader.exe"
SILENT_DAYS = 7
MAX_REPORT_BYTES = 64_000


INVITE_HOURS, INVITE_TRIES = 24, 10
INSTALL_PS1 = Path(__file__).resolve().parents[2] / "client" / "install.ps1"


def folder(data: Path) -> Path:
    return data / "client"


def invite(con, name: str) -> str:
    """A code short enough to type on the new laptop. It works for a day, only for this name, also twice (a broken download);
    every use makes a new token and ends the one before."""
    code = f"{secrets.randbelow(10 ** 6):06d}"
    until = (dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=INVITE_HOURS)).isoformat(timespec="seconds")
    con.execute("DELETE FROM invites WHERE name=? OR expires_at<?", (name, db.now()))
    con.execute("INSERT INTO invites(code_hash, name, expires_at) VALUES(?,?,?)", (db.hash_token(code), name, until))
    con.commit()
    return code


def installer(con, code: str, server: str) -> str:
    """What the new laptop's PowerShell runs: client/install.ps1 of this very server with a fresh token, or one sentence."""
    row = con.execute("SELECT name FROM invites WHERE code_hash=? AND expires_at>=?", (db.hash_token(code), db.now())).fetchone()
    if row is None:
        con.execute("UPDATE invites SET tries=tries+1")
        con.execute("DELETE FROM invites WHERE tries>=?", (INVITE_TRIES,))
        con.commit()
        return 'Write-Host "Ovaj kod ne vrijedi. Na serveru napravi novi: mamactl device add mama-laptop"'
    script = base64.b64encode(INSTALL_PS1.read_bytes()).decode()
    return (f"$f = Join-Path $env:TEMP 'install-mama.ps1'\n[IO.File]::WriteAllBytes($f, [Convert]::FromBase64String('{script}'))\n"
            f"try {{ powershell -NoProfile -ExecutionPolicy Bypass -File $f -Token '{db.add_device(con, row['name'])}' -Server '{server}' }}\n"
            "finally { Remove-Item $f -ErrorAction SilentlyContinue }\n")


def parse_version(v: str) -> tuple[int, ...]:
    m = re.fullmatch(r"v?(\d+)\.(\d+)\.(\d+)", (v or "").strip())
    if not m:
        raise ValueError(f"not a version: {v!r} (expected 1.2.3)")
    return tuple(int(x) for x in m.groups())


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def latest(data: Path) -> dict | None:
    """What is published for her laptop. None also when a power cut left half of it: then the nightly look at GitHub brings it again."""
    try:
        info = json.loads((folder(data) / "latest.json").read_text(encoding="utf-8"))
        return info if (folder(data) / info["file"]).stat().st_size == info["size"] else None
    except (OSError, ValueError, KeyError):
        return None


def exe_path(data: Path, version: str) -> Path | None:
    """The published exe of this version (the newest, or the one before it that a client may fall back to)."""
    parse_version(version)
    p = folder(data) / f"MamaUploader-{version}.exe"
    return p if p.exists() else None


def publish(data: Path, exe: Path, version: str, source: str = "by hand", expected_sha: str | None = None) -> dict:
    """Make `exe` the version every client updates to. The previous exe stays for a client that falls back."""
    parse_version(version)
    if not exe.is_file() or exe.stat().st_size < 1024:
        raise ValueError(f"{exe} is not an exe")
    digest = sha256_file(exe)
    if expected_sha and digest.lower() != expected_sha.strip().lower():
        raise ValueError(f"SHA 256 of {exe.name} does not match the release ({digest[:12]} vs {expected_sha[:12]})")
    d = folder(data)
    d.mkdir(parents=True, exist_ok=True)
    name = f"MamaUploader-{version}.exe"
    tmp = d / (name + ".part")
    shutil.copyfile(exe, tmp)
    os.replace(tmp, d / name)
    info = {"version": version, "sha256": digest, "size": (d / name).stat().st_size, "file": name,
            "published_at": db.now(), "source": source}
    db.put(d / "latest.json", json.dumps(info, indent=1))
    # keep the published exe and the one before it; older ones only take space
    keep = {name, (_previous(d, version) or "")}
    for old in d.glob("MamaUploader-*.exe"):
        if old.name not in keep:
            old.unlink()
    return info


def _previous(d: Path, version: str) -> str | None:
    vs = []
    for p in d.glob("MamaUploader-*.exe"):
        try:
            v = parse_version(p.stem.split("-", 1)[1])
        except ValueError:
            continue
        if v < parse_version(version):
            vs.append((v, p.name))
    return max(vs)[1] if vs else None


# ---------------------------------------------------------------- GitHub
def _get(url: str, token: str | None = None, timeout: int = 60):
    req = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json", "User-Agent": "mamactl"})
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    return urllib.request.urlopen(req, timeout=timeout)


def newest_release(releases: list[dict]) -> dict | None:
    """The newest non draft `client-v*` release that has the exe attached."""
    best = None
    for r in releases:
        tag = r.get("tag_name", "")
        if r.get("draft") or not tag.startswith("client-v"):
            continue
        try:
            v = parse_version(tag[len("client-v"):])
        except ValueError:
            continue
        if not any(a.get("name") == EXE for a in r.get("assets", [])):
            continue
        if best is None or v > best[0]:
            best = (v, r)
    return best[1] if best else None


def sync(data: Path, token: str | None = None, opener=_get) -> dict | None:
    """Publish the newest client release when it is newer than the published one. Returns its info or None."""
    with opener(f"https://api.github.com/repos/{REPO}/releases?per_page=30", token) as r:
        releases = json.loads(r.read().decode("utf-8"))
    rel = newest_release(releases)
    if rel is None:
        return None
    version = rel["tag_name"][len("client-v"):]
    cur = latest(data)
    if cur and parse_version(cur["version"]) >= parse_version(version):
        return None
    assets = {a["name"]: a["browser_download_url"] for a in rel["assets"]}
    expected = None
    if EXE + ".sha256" in assets:
        with opener(assets[EXE + ".sha256"], token) as r:
            expected = r.read().decode("utf-8").split()[0]
    with tempfile.TemporaryDirectory() as tmp:
        dest = Path(tmp) / EXE
        with opener(assets[EXE], token, 600) as r, open(dest, "wb") as f:
            shutil.copyfileobj(r, f, 1 << 20)
        return publish(data, dest, version, source=f"GitHub release {rel['tag_name']}", expected_sha=expected)


# ---------------------------------------------------------------- reports
def store_report(con, device: str, report: dict) -> list[str]:
    """Keep the laptop's report. Returns the problems it did not have the last time."""
    before = next((d.get("problems") or [] for d in devices(con) if d["name"] == device), [])
    clean = {k: report.get(k) for k in ("client_version", "pending", "problems", "raw_gb", "free_gb", "windows", "update", "log_tail")}
    text = json.dumps(clean, ensure_ascii=False)
    if len(text.encode("utf-8")) > MAX_REPORT_BYTES:
        clean["log_tail"] = (clean.get("log_tail") or [])[-20:]
        text = json.dumps(clean, ensure_ascii=False)[:MAX_REPORT_BYTES]
    con.execute("UPDATE devices SET last_report_at=?, last_report_json=? WHERE name=?", (db.now(), text, device))
    con.commit()
    now = clean.get("problems")
    return [str(x)[:200] for x in now if x not in before] if isinstance(now, list) else []


def devices(con) -> list[dict]:
    out = []
    for r in con.execute("SELECT name, created_at, last_report_at, last_report_json FROM devices ORDER BY name"):
        rep = {}
        if r["last_report_json"]:
            try:
                rep = json.loads(r["last_report_json"])
            except ValueError:
                rep = {}
        out.append({"name": r["name"], "created_at": r["created_at"], "reported_at": r["last_report_at"], **rep})
    return out


def silent(con, days: int = SILENT_DAYS, now: dt.datetime | None = None) -> list[dict]:
    """Devices that have not reported in the last `days` days; one that never did counts from the day it was added, because a
    laptop with a wrong token looks exactly like one that is switched off."""
    now = now or dt.datetime.now(dt.timezone.utc)
    out = []
    for d in devices(con):
        since = d["reported_at"] or d["created_at"]
        if not since or d["name"] == "selftest":
            continue
        age = now - dt.datetime.fromisoformat(since)
        if age > dt.timedelta(days=days):
            out.append({**d, "days": age.days})
    return out
