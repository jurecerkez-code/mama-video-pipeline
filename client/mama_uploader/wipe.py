"""Brisanje snimaka s kamere, i to samo onih koje je server potvrdio (odluka D2).

Briše se tek kad potvrda servera imenuje svaku datoteku hashom koji je laptop izračunao.
Briše se samo ono što smo poslali, po imenu i veličini, pa ako se datoteka u međuvremenu
promijenila, ostaje na kartici. Klip koji je ostao na kameri iz paketa koji je server
potvrdio kasnije (paket je čekao na laptopu) briše se kod sljedećeg spajanja, ali tek kad
se njegov SHA 256 na kartici poklopi s onim u potvrđenom paketu.
"""
from __future__ import annotations

import hashlib
import json
import logging
from pathlib import Path

log = logging.getLogger(__name__)


def sent(clips) -> list:
    """Every file we promised the server for these clips: the clips and their sidecars."""
    out = []
    for c in clips:
        out.append(c.path)
        out.extend(c.sidecars)
    return out


def wipe(clips) -> tuple[int, list[str]]:
    """Returns (deleted, problems). Never raises: a card that cannot be written must not fail the job.

    `clips` are detect.Clip objects (path, size, sidecars), never the dicts the window shows.
    """
    deleted, problems = 0, []
    for c in clips:
        try:
            files = [Path(c.path), *[Path(s) for s in c.sidecars]]
        except (AttributeError, TypeError) as e:  # a wrong object must never become a crash after a good upload
            problems.append(f"not a camera clip, left alone: {e}")
            continue
        for p in files:
            try:
                if not p.exists():
                    continue
                if p == Path(c.path) and p.stat().st_size != c.size:
                    problems.append(f"{p.name} is not the file we sent, left alone")
                    continue
                p.unlink()
                deleted += 1
            except OSError as e:
                problems.append(f"{p.name}: {e}")
    log.info("camera wipe: %d deleted, %d problems", deleted, len(problems))
    for m in problems:
        log.warning("camera wipe: %s", m)
    return deleted, problems


def confirmed(videos_dir: Path) -> dict[str, tuple[int, str]]:
    """{clip name: (size, sha256)} for every clip in a package the server confirmed with a receipt."""
    out: dict[str, tuple[int, str]] = {}
    if not videos_dir.exists():
        return out
    for d in videos_dir.iterdir():
        try:
            state = json.loads((d / "state.json").read_text(encoding="utf-8"))
            manifest = json.loads((d / "manifest.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        receipt = (state.get("receipt") or {}).get("files") or {}
        if state.get("state") != "confirmed":
            continue
        for c in manifest.get("clips", []):
            if receipt.get(c["name"]) == c["sha256"]:
                out[c["name"]] = (int(c["size"]), c["sha256"])
    return out


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def already_sent(clips, sent_before: dict[str, tuple[int, str]]) -> list:
    """The clips on the camera that the server already holds: same name, same size, same SHA 256."""
    out = []
    for c in clips:
        known = sent_before.get(c.name)
        if not known or known[0] != c.size:
            continue
        try:
            if _sha256(c.path) == known[1]:
                out.append(c)
        except OSError as e:
            log.warning("camera wipe: cannot read %s (%s), left alone", c.name, e)
    return out
