"""Retention (ARCHITECTURE section 10; features/06_runs_by_itself.feature "Old uploads are cleaned up").

The clips of a raw package are deleted from the server DAYS after its job reached `done`: the uploaded
copy in `inbox/<id>/` and the job's copy in `jobs/<id>/package/`. Everything else is kept: the finished
video (`out.mp4`, `versions/`), `src.mp4` (the review page makes the next version from it, decision D16),
`work/`, the manifest, the scripts and her attachments. Only file names listed as clips in the manifest
are ever touched, and `mamactl maintenance` only lists them unless it is run with `--apply`.
"""
from __future__ import annotations

import datetime as dt
import json
from pathlib import Path

DAYS = 30


def _parse(ts: str | None) -> dt.datetime | None:
    try:
        t = dt.datetime.fromisoformat(ts or "")
    except ValueError:
        return None
    return t if t.tzinfo else t.replace(tzinfo=dt.timezone.utc)


def due(con, days: int = DAYS, now: dt.datetime | None = None) -> list[str]:
    """Ids of jobs that are done and were last changed more than `days` days ago, oldest first."""
    now = now or dt.datetime.now(dt.timezone.utc)
    out = []
    for r in con.execute("SELECT id, updated_at FROM jobs WHERE state='done' ORDER BY updated_at"):
        t = _parse(r["updated_at"])
        if t is not None and now - t > dt.timedelta(days=days):
            out.append(r["id"])
    return out


def raw_files(data: Path, job_id: str) -> list[Path]:
    """The clip files of this job's raw package that still exist on the server."""
    try:
        m = json.loads((data / "jobs" / job_id / "package" / "manifest.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []  # no manifest, no way to tell clips from anything else: touch nothing
    names = [c.get("name", "") for c in m.get("clips", [])]
    out = []
    for name in names:
        if not name or Path(name).name != name or name in (".", ".."):
            continue  # a manifest name must never reach outside its folder
        for folder in (data / "jobs" / job_id / "package", data / "inbox" / job_id):
            p = folder / name
            if p.is_file():
                out.append(p)
    return out


def run(data: Path, con, days: int = DAYS, apply: bool = False, now: dt.datetime | None = None) -> list[dict]:
    """[{job, files, bytes, problems}] for every due job that still has raw clips. With apply the files are
    deleted and `package/RETENTION.json` records what went and when; a file that cannot be deleted is
    reported and left, the rest still go."""
    report = []
    for job_id in due(con, days, now):
        files = raw_files(data, job_id)
        if not files:
            continue
        size = sum(p.stat().st_size for p in files)
        entry = {"job": job_id, "files": [str(p) for p in files], "bytes": size, "problems": []}
        report.append(entry)
        if not apply:
            continue
        gone, freed = [], 0
        for p in files:
            try:
                n = p.stat().st_size
                p.unlink()
            except OSError as e:
                entry["problems"].append(f"{p.name}: {e}")
                continue
            gone.append(p.relative_to(data).as_posix())
            freed += n
        if not gone:
            continue
        note = data / "jobs" / job_id / "package" / "RETENTION.json"
        try:
            history = json.loads(note.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            history = []
        history.append({"deleted_at": (now or dt.datetime.now(dt.timezone.utc)).isoformat(timespec="seconds"),
                        "days": days, "bytes": freed, "files": gone})
        note.write_text(json.dumps(history, indent=1), encoding="utf-8")
    return report
