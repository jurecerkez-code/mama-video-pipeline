"""Retention (ARCHITECTURE section 10; features/06_runs_by_itself.feature "Old uploads are cleaned up"; D21, D22).

What goes, and when. The finished video (`out*.mp4`, `versions/`), the decisions, the transcript, the manifest,
the scripts and her attachments are never touched here.

| What | Job state | When |
|---|---|---|
| raw clips, in `inbox/<id>/` and `jobs/<id>/package/` | done | DAYS (7) after the mail |
| `src.mp4`, the joined clips | done | SRC_DAYS (30), when the correction link in the mail ends |
| both, of a series package | parts | DAYS (7) after every part of it is done; the parts keep their own clips by this table |
| both | held, failed | STUCK_DAYS (30), and only WARN_DAYS (7) after Jure got a Telegram about it |

A done job loses nothing unless its finished video is there, and when an archive disk is set, only after the
video was copied to it. Only clips listed in the manifest and the joined source are ever deleted, and
`mamactl maintenance` only lists them unless it is run with `--apply`.
"""
from __future__ import annotations

import datetime as dt
import json
from pathlib import Path

DAYS = 7
SRC_DAYS = 30      # the same as review.MAIL_LINK_DAYS: a correction needs the source (test_retention checks it)
STUCK_DAYS = 30
WARN_DAYS = 7
SOURCES = ("src.mp4", "src.part.mp4", "src_ext.mp4")


def _parse(ts: str | None) -> dt.datetime | None:
    try:
        t = dt.datetime.fromisoformat(ts or "")
    except ValueError:
        return None
    return t if t.tzinfo else t.replace(tzinfo=dt.timezone.utc)


def due(con, days: int = DAYS, now: dt.datetime | None = None, states=("done",)) -> list[str]:
    """Ids of jobs in these states that were last changed more than `days` days ago, oldest first."""
    now = now or dt.datetime.now(dt.timezone.utc)
    marks = ",".join("?" * len(states))
    out = []
    for r in con.execute(f"SELECT id, updated_at FROM jobs WHERE state IN ({marks}) ORDER BY updated_at", states):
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


def source_files(data: Path, job_id: str) -> list[Path]:
    return [p for p in (data / "jobs" / job_id / n for n in SOURCES) if p.is_file()]


def finals(job: Path) -> list[Path]:
    return [p for p in sorted(job.glob("out*.mp4")) if p.is_file() and p.stat().st_size > 0]


def not_safe_yet(job: Path, archive: Path | None) -> str:
    """Why this done job must keep its clips; empty when its finished video is safe."""
    videos = finals(job)
    if not videos:
        return "nema gotovog videa"
    if archive is None:
        return ""
    for v in videos:
        copy = archive / "videi" / job.name / v.name
        if not copy.is_file() or copy.stat().st_size != v.stat().st_size:
            return f"{v.name} još nije na arhivskom disku"
    return ""


def warnings(data: Path, con, now: dt.datetime | None = None) -> dict:
    """{job id: when Jure was told}, kept in data/retention_warned.json."""
    try:
        return json.loads((data / "retention_warned.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def stuck_to_warn(data: Path, con, now: dt.datetime | None = None) -> list[str]:
    """Held and failed jobs whose clips go within WARN_DAYS and that Jure has not been told about."""
    told = warnings(data, con)
    return [j for j in due(con, STUCK_DAYS - WARN_DAYS, now, ("held", "failed"))
            if j not in told and (raw_files(data, j) or source_files(data, j))]


def mark_warned(data: Path, ids: list[str], now: dt.datetime | None = None) -> None:
    told = warnings(data, None)
    stamp = (now or dt.datetime.now(dt.timezone.utc)).isoformat(timespec="seconds")
    told.update({j: stamp for j in ids})
    (data / "retention_warned.json").write_text(json.dumps(told, indent=1), encoding="utf-8")


def _plan(data: Path, con, days: int, now: dt.datetime, archive: Path | None) -> list[tuple[str, list[Path], str]]:
    """(job, files, why it must wait) for every job with something due."""
    plan: dict[str, list[Path]] = {}
    for j in due(con, days, now):
        plan[j] = raw_files(data, j)
    for j in due(con, max(days, SRC_DAYS), now):
        if raw_files(data, j) or (data / "jobs" / j / "package" / "manifest.json").is_file():
            plan[j] = plan.get(j, []) + source_files(data, j)
    out = [(j, files, not_safe_yet(data / "jobs" / j, archive)) for j, files in plan.items() if files]
    for j in due(con, days, now, ("parts",)):
        kids = con.execute("SELECT state, updated_at FROM jobs WHERE package_id=? AND video_index>0", (j,)).fetchall()
        rested = [(_parse(k["updated_at"]), k["state"]) for k in kids]
        files = raw_files(data, j) + source_files(data, j)
        if files and rested and all(s == "done" and t and now - t > dt.timedelta(days=days) for t, s in rested):
            out.append((j, files, ""))
    told = warnings(data, con)
    for j in due(con, STUCK_DAYS, now, ("held", "failed")):
        t = _parse(told.get(j))
        files = raw_files(data, j)
        if t is None or now - t < dt.timedelta(days=WARN_DAYS) or not (data / "jobs" / j / "package" / "manifest.json").is_file():
            continue
        files = files + source_files(data, j)
        if files:
            out.append((j, files, ""))
    return out


def run(data: Path, con, days: int = DAYS, apply: bool = False, now: dt.datetime | None = None,
        archive: Path | None = None) -> list[dict]:
    """[{job, files, bytes, problems}] for every job with files due. With apply the files are deleted and
    `package/RETENTION.json` records what went and when; a file that cannot be deleted is reported and left,
    the rest still go. A job whose video is not safe yet is reported with the reason and keeps everything."""
    now = now or dt.datetime.now(dt.timezone.utc)
    report = []
    for job_id, files, wait in _plan(data, con, days, now, archive):
        if wait:
            report.append({"job": job_id, "files": [], "bytes": 0, "problems": [wait]})
            continue
        entry = {"job": job_id, "files": [str(p) for p in files], "bytes": sum(p.stat().st_size for p in files),
                 "problems": []}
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
        history.append({"deleted_at": now.isoformat(timespec="seconds"), "days": days, "bytes": freed, "files": gone})
        note.write_text(json.dumps(history, indent=1), encoding="utf-8")
    return report
