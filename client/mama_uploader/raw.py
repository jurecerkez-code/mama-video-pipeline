"""Raw clips on her laptop go away by themselves, 30 days after she took the finished video (decision D27).

Videos\\Nutricentar holds a copy of everything she ever sent, about 1 GB for every ten minutes, and nobody ever emptied it.
A clip is deleted only when all of this is true:
- the server confirmed the package, and its receipt names this clip with the hash this laptop computed;
- she pressed "Preuzmi video" for the newest version of that video, or of every part of that series, KEEP_DAYS ago or more
  (`keep_raw_days` in client.toml, 0 keeps everything); or she never did, because the video came by mail: then THREE times as
  long after she sent it, and only when the server says that the video, or every part, is finished (decision D28);
- the file still has the size it was sent with.
Never touched: finished videos, her texts, manifest.json and state.json, and any file this app did not write down itself.
"""
from __future__ import annotations

import datetime as dt
import json
from pathlib import Path

from .log import log

KEEP_DAYS = 30
THREE = 3
TAKEN = "taken.json"        # next to the exe: {job id: day she last downloaded its newest version}


def _load(p: Path) -> dict:
    try:
        d = json.loads(p.read_text(encoding="utf-8"))
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def taken(app_dir: Path, job: str, day: dt.date | None = None) -> None:
    """She has the newest version of this video. A later version she downloads starts the 30 days again."""
    p = Path(app_dir) / TAKEN
    d = _load(p)
    d[job] = (day or dt.date.today()).isoformat()
    p.write_text(json.dumps(d, indent=1), encoding="utf-8")


def videos_of(manifest: dict, state: dict) -> list[str]:
    """The jobs this package became: itself, or one per part of a series. A package sent twice points at the first one."""
    pid = (state.get("receipt") or {}).get("duplicate_of") or manifest.get("package_id") or ""
    n = int(manifest.get("parts") or 1)
    return [f"{pid}-{k}" for k in range(1, n + 1)] if manifest.get("kind") == "series" and n > 1 else [pid]


def _go(d: Path, manifest: dict, state: dict, have: dict, days: int, today: dt.date, has_video) -> bool:
    jobs = videos_of(manifest, state)
    try:
        if all(j in have for j in jobs):
            return (today - max(dt.date.fromisoformat(have[j]) for j in jobs)).days >= days
        return (today - dt.date.fromisoformat(d.name[:10])).days >= THREE * days and all(has_video(j) for j in jobs)
    except ValueError:
        return False


def due(videos_dir: Path, app_dir: Path, days: int = KEEP_DAYS, today: dt.date | None = None,
        has_video=lambda job: False) -> list[tuple[Path, list[Path]]]:
    """(package folder, its clips that may go), oldest first."""
    out = []
    if days <= 0 or not Path(videos_dir).is_dir():
        return out
    today, have = today or dt.date.today(), _load(Path(app_dir) / TAKEN)
    for d in sorted(p for p in Path(videos_dir).iterdir() if p.is_dir()):
        state, manifest = _load(d / "state.json"), _load(d / "manifest.json")
        if state.get("state") != "confirmed" or not manifest:
            continue
        receipt = (state.get("receipt") or {}).get("files") or {}
        clips = []
        for c in manifest.get("clips", []):
            p = d / c["name"]
            if Path(c["name"]).name == c["name"] and receipt.get(c["name"]) == c["sha256"] and p.is_file() \
                    and p.stat().st_size == c["size"]:
                clips.append(p)
        if clips and _go(d, manifest, state, have, days, today, has_video):      # the server is asked last, and only about old ones
            out.append((d, clips))
    return out


def clean(videos_dir: Path, app_dir: Path, days: int = KEEP_DAYS, has_video=lambda job: False, today: dt.date | None = None) -> int:
    """Delete what is due. Returns the bytes freed. A file that Windows holds open waits for the next round."""
    freed = 0
    for d, clips in due(videos_dir, app_dir, days, today, has_video):
        gone = 0
        for p in clips:
            try:
                n = p.stat().st_size
                p.unlink()
            except OSError as e:
                log.info("raw clip %s stays for now: %s", p.name, e)
                continue
            freed, gone = freed + n, gone + 1
        if gone:
            state = _load(d / "state.json")
            state["raw_deleted"] = (today or dt.date.today()).isoformat()
            (d / "state.json").write_text(json.dumps(state), encoding="utf-8")
            log.info("%s: %d raw clips deleted, their video is finished", d.name, gone)
    return freed
