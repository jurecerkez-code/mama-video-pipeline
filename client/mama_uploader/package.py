"""Build the package manifest (contracts/manifest.schema.json) from what mom chose.

Copying, verifying and the pending queue are added in Block 5.1; this part is pure and tested.
"""
from __future__ import annotations

import datetime as dt
import errno
import hashlib
import json
import os
import re
import secrets
import shutil
import time
from pathlib import Path

_CROCKFORD = "0123456789ABCDEFGHJKMNPQRSTVWXYZ"


def ulid(now: dt.datetime | None = None) -> str:
    """26 character ULID: 48 bit milliseconds plus 80 random bits, Crockford base32."""
    now = now or dt.datetime.now(dt.timezone.utc)
    value = (int(now.timestamp() * 1000) << 80) | secrets.randbits(80)
    out = []
    for _ in range(26):
        out.append(_CROCKFORD[value & 31])
        value >>= 5
    return "".join(reversed(out))


def sha256_file(path: str | Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def build_manifest(choice: dict, clips: list[dict], device: str, client_version: str,
                   now: dt.datetime | None = None) -> dict:
    """choice comes from the window: kind, name, parts, scripts, scripts_combined, attachments [{path, part?}].

    clips: [{name, size, sha256, recorded_at}] in recording order.
    """
    now = now or dt.datetime.now(dt.timezone.utc)
    kind = choice["kind"]
    if kind not in ("single", "series", "recipe"):
        raise ValueError(f"unknown kind {kind!r}")
    parts = int(choice.get("parts") or 1) if kind == "series" else 1
    scripts = [s.strip() for s in (choice.get("scripts") or [""])]
    combined = bool(choice.get("scripts_combined")) if kind == "series" else False
    if kind == "series" and not combined and len(scripts) != parts:
        raise ValueError("a series linked part by part needs one script per part")
    if kind != "series" or combined:
        scripts = ["\n\n".join(s for s in scripts if s)]
    attachments = []
    for a in choice.get("attachments") or []:
        p = Path(a["path"])
        item = {"name": p.name, "size": p.stat().st_size, "sha256": sha256_file(p)}
        if a.get("part"):
            item["part"] = int(a["part"])
        attachments.append(item)
    m = {
        "package_id": ulid(now),
        "created_at": now.isoformat(timespec="seconds"),
        "device": device,
        "client_version": client_version,
        "kind": kind,
        "name": (choice.get("name") or "").strip() if kind != "single" else "",
        "parts": parts,
        "scripts": scripts,
        "clips": clips,
    }
    if kind == "series":
        m["scripts_combined"] = combined
    if attachments:
        m["attachments"] = attachments
    return m


def device_name() -> str:
    return os.environ.get("COMPUTERNAME", "mama-laptop").lower()


def videos_dir() -> Path:
    """Videos\\Nutricentar on her laptop: the second copy, kept until the server confirmed it (ARCHITECTURE section 2)."""
    return Path.home() / "Videos" / "Nutricentar"


# Room left on her disk after the copy, so Windows and the browser never run out (Block 5.1, screen E6).
FREE_MARGIN_BYTES = 1 << 30


def free_bytes(folder: Path) -> int:
    """Free space on the drive that holds folder; the folder itself may not exist yet."""
    p = Path(folder)
    while not p.exists() and p.parent != p:
        p = p.parent
    return shutil.disk_usage(p).free


def has_room(folder: Path, need: int, margin: int = FREE_MARGIN_BYTES) -> bool:
    """True when need bytes fit on folder's drive and margin bytes stay free after them."""
    return free_bytes(folder) >= need + margin


def is_disk_full(exc: BaseException) -> bool:
    """A write that failed because the disk is full (ENOSPC; Windows ERROR_DISK_FULL 112 or ERROR_HANDLE_DISK_FULL 39)."""
    return isinstance(exc, OSError) and (exc.errno == errno.ENOSPC or getattr(exc, "winerror", None) in (39, 112))


def write_state(d: Path, state: dict) -> None:
    """state.json is what makes a folder a package: written whole or not at all."""
    tmp = Path(d) / "state.json.part"
    tmp.write_text(json.dumps(state), encoding="utf-8")
    os.replace(tmp, Path(d) / "state.json")


def free_name(p: Path) -> Path:
    """p, or "tekst (2).docx" when that name is taken."""
    k, out = 2, p
    while out.exists():
        out, k = p.with_name(f"{p.stem} ({k}){p.suffix}"), k + 1
    return out


FOLDER = re.compile(r"^\d{4}-\d\d-\d\d_\d{6}$")


def clean_broken(videos: Path, older_than_s: float = 86400) -> list[str]:
    """Folders of a copy that never ended (the app was killed, Windows restarted): named by this program, without its state.json,
    and a day old. Her clips are still on the camera, nothing was ever sent from there."""
    gone, now = [], time.time()
    if not Path(videos).is_dir():
        return gone
    for d in Path(videos).iterdir():
        try:
            if d.is_dir() and FOLDER.match(d.name) and not (d / "state.json").exists() and now - d.stat().st_mtime > older_than_s:
                shutil.rmtree(d)
                gone.append(d.name)
        except OSError:
            continue        # still open somewhere: next time
    return gone


def copy_verified(src: Path, dest: Path, on_bytes=lambda n: None) -> str:
    """Copy while hashing the source, then hash the copy again from disk; both must match."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    h = hashlib.sha256()
    with open(src, "rb") as fi, open(dest, "wb") as fo:
        for chunk in iter(lambda: fi.read(1 << 20), b""):
            h.update(chunk)
            fo.write(chunk)
            on_bytes(len(chunk))
    digest = h.hexdigest()
    if sha256_file(dest) != digest:
        raise OSError(f"copy of {src.name} differs from the camera")
    return digest

