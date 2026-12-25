"""What goes, when and why: the one place that deletes what belongs to a video (features/06_runs_by_itself.feature "Old uploads are
cleaned up", features/11_self_healing.feature; decisions D20, D21, D22, D25, D28).

| What, for one video | Why it is there | When it goes |
|---|---|---|
| her clips, `package/*.MP4` | a second copy until the video is good | the night after she took the video, else DAYS (7) after it was done |
| render layers, 2 to 4 GB | her small changes take minutes | the same |
| `src.mp4`, `asm/` | every change is cut from them | SRC_DAYS (30) after the last change |
| the rest of the work: pictures, logs, `retry_*`, the first `out*.mp4` | to look at when something is wrong | the same 30 days |
| `versions/vN/out_hd.mp4`, 100 MB and more | "Preuzmi video" | SRC_DAYS after she took it, else HD_DAYS (90) |
| `versions/vN/out.mp4` (25 MB), the cover, the decision, the words | "Moji videi", and what was learned | never |

| What else | When it goes |
|---|---|
| a video that stopped (held, failed) and has no version | all of it, STUCK_DAYS (30) after it stopped and WARN_DAYS (7) after Jure was told |
| a series package | clips and work, DAYS after it was divided: its parts hold their own copies |
| an upload that never ended | UPLOAD_DAYS (14) after its last byte; her laptop still has the clips and would start again |
| a self test | all but the newest finished one (housekeeping.clean_selftests) |
| `selftest/`: the clips of one short video of hers, SAMPLE_MB (600) at most | never: every Sunday and after every update a real video is made of them |

Older versions go when she downloads a newer one (versions.keep_newest), the layers of a video that stops go at once
(housekeeping.drop_layers), and below 15 % of free disk everything that may go in 7 days goes now (housekeeping.guard). A video is never
touched while its finished file is missing or, with an archive disk, before that file was copied there. `mamactl maintenance` only
says what would go; `--apply` deletes, and `--on 2027-01-30` shows what will have gone by then.
"""
from __future__ import annotations

import datetime as dt
import json
import shutil
from pathlib import Path

from . import versions

DAYS = 7
SRC_DAYS = 30      # the same as review.MAIL_LINK_DAYS: a correction needs the source (test_retention checks it)
HD_DAYS = 90
STUCK_DAYS = 30
WARN_DAYS = 7
UPLOAD_DAYS = 14
KEEP = {"package", "versions", "review", "work", "decision.json", "config.json", "task.md"}      # of a finished video, for good
SAMPLE_MB = 600    # the first clips of a good video this small stay as the self test's (mamactl selftest)


def _parse(ts: str | None) -> dt.datetime | None:
    try:
        t = dt.datetime.fromisoformat(ts or "")
    except ValueError:
        return None
    return t if t.tzinfo else t.replace(tzinfo=dt.timezone.utc)


def _load(p: Path, default):
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def due(con, days: float = DAYS, now: dt.datetime | None = None, states=("done", "checked")) -> list[str]:
    """Ids of jobs in these states that were last changed more than `days` days ago, oldest first."""
    now = now or dt.datetime.now(dt.timezone.utc)
    marks = ",".join("?" * len(states))
    out = []
    for r in con.execute(f"SELECT id, updated_at FROM jobs WHERE state IN ({marks}) ORDER BY updated_at", states):
        t = _parse(r["updated_at"])
        if t is not None and now - t > dt.timedelta(days=days):
            out.append(r["id"])
    return out


# ---------------------------------------------------------------- the files of one job, by what they are for
def raw_files(data: Path, job_id: str) -> list[Path]:
    """The clip files of this job's raw package that still exist on the server."""
    names = [c.get("name", "") for c in _load(data / "jobs" / job_id / "package" / "manifest.json", {}).get("clips", [])]
    out = []        # no manifest, no way to tell clips from anything else: touch nothing
    for name in names:
        if not name or Path(name).name != name or name in (".", ".."):
            continue  # a manifest name must never reach outside its folder
        for folder in (data / "jobs" / job_id / "package", data / "inbox" / job_id):
            p = folder / name
            if p.is_file():
                out.append(p)
    return out


def layer_files(job: Path) -> list[Path]:
    from .housekeeping import layer_files
    return [p for p in layer_files(job) if job / "asm" not in p.parents]


def source_files(data: Path, job_id: str) -> list[Path]:
    job = data / "jobs" / job_id
    return [p for p in [*job.glob("src*.mp4"), *(job / "asm").rglob("*")] if p.is_file()]


def leftovers(job: Path) -> list[Path]:
    """Everything a finished video does not need any more: whatever is not on the KEEP list, and in work/ all but the small
    json files. A list of what stays, not of what goes, so a file nobody thought of does not stay for ever."""
    out = [p for top in job.iterdir() if top.name not in KEEP for p in ([top] if top.is_file() else top.rglob("*")) if p.is_file()]
    out += [p for p in (job / "work").rglob("*") if p.is_file() and p.suffix != ".json"]
    if not versions.latest(job):        # a video from before the versions (D16): its only copy is out.mp4
        out = [p for p in out if not (p.parent == job and p.name.startswith("out"))]
    return out


def hd_files(job: Path) -> list[Path]:
    return [p for p in versions.root(job).glob("v*/out_hd.mp4") if (p.parent / "out.mp4").is_file()]


def finals(job: Path) -> list[Path]:
    """The finished video: the newest version, or out.mp4 of a video from before the versions."""
    n = versions.latest(job)
    have = [versions.root(job) / f"v{n}" / "out.mp4"] if n else sorted(job.glob("out*.mp4"))
    return [p for p in have if p.is_file() and p.stat().st_size > 0]


def not_safe_yet(job: Path, archive: Path | None) -> str:
    """Why this done job must keep everything; empty when its finished video is safe."""
    videos = finals(job)
    if not videos:
        return "nema gotovog videa"
    for v in videos if archive is not None else []:
        copy = archive / "videi" / job.name / v.relative_to(job)
        if not copy.is_file() or copy.stat().st_size != v.stat().st_size:
            return f"{v.relative_to(job).as_posix()} još nije na arhivskom disku"
    return ""


# ---------------------------------------------------------------- jobs that stopped: Jure hears it first
def warnings(data: Path) -> dict:
    """{job id: when Jure was told}, kept in data/retention_warned.json."""
    return _load(data / "retention_warned.json", {})


def stuck_to_warn(data: Path, con, now: dt.datetime | None = None) -> list[str]:
    """Held and failed jobs that go within WARN_DAYS and that Jure has not been told about."""
    told = warnings(data)
    return [j for j in due(con, STUCK_DAYS - WARN_DAYS, now, ("held", "failed"))
            if j not in told and not versions.latest(data / "jobs" / j) and (data / "jobs" / j).is_dir()]


def mark_warned(data: Path, ids: list[str], now: dt.datetime | None = None) -> None:
    told = warnings(data)
    told.update({j: (now or dt.datetime.now(dt.timezone.utc)).isoformat(timespec="seconds") for j in ids})
    (data / "retention_warned.json").write_text(json.dumps(told, indent=1), encoding="utf-8")


def remove(data: Path, con, job_id: str) -> None:
    """The whole job is gone: its folder, what is left of its upload, and its lines in the queue. The parts of a series go with it."""
    for r in con.execute("SELECT id FROM jobs WHERE package_id=? AND id<>? AND video_index>0", (job_id, job_id)).fetchall():
        remove(data, con, r["id"])
    row = con.execute("SELECT package_id FROM jobs WHERE id=?", (job_id,)).fetchone()
    for d in (data / "jobs" / job_id, data / "inbox" / job_id):
        if d.is_dir():
            shutil.rmtree(d, ignore_errors=True)
    con.execute("DELETE FROM jobs WHERE id=?", (job_id,))
    con.execute("DELETE FROM stage_runs WHERE job_id=?", (job_id,))
    pid = row["package_id"] if row else job_id
    if not con.execute("SELECT 1 FROM jobs WHERE package_id=?", (pid,)).fetchone():
        con.execute("DELETE FROM packages WHERE id=?", (pid,))      # the same clips may come again as a new video
    con.commit()
    told = warnings(data)
    if told.pop(job_id, None):
        (data / "retention_warned.json").write_text(json.dumps(told, indent=1), encoding="utf-8")


# ---------------------------------------------------------------- what is due today
def _plan(data: Path, con, days: float, now: dt.datetime, archive: Path | None) -> list[dict]:
    """[{job, what, files, wait, whole}] for every job with something due."""
    out, told = [], warnings(data)
    for r in con.execute("SELECT id, state, updated_at FROM jobs WHERE state IN ('done','checked','held','failed','parts') ORDER BY updated_at").fetchall():
        job, t = data / "jobs" / r["id"], _parse(r["updated_at"])
        if t is None or not (job / "package" / "manifest.json").is_file():
            continue        # without its manifest nobody can say what is what
        idle, what, files = (now - t).total_seconds() / 86400, [], []

        def add(name: str, found: list[Path]) -> None:
            if found:
                what.append(name)
                files.extend(p for p in found if p not in files)

        if r["state"] == "parts":
            if idle > days and con.execute("SELECT 1 FROM jobs WHERE package_id=? AND video_index>0", (r["id"],)).fetchone():
                add("snimke", raw_files(data, r["id"]) + source_files(data, r["id"]))
                add("ostalo", leftovers(job))
        elif r["state"] in ("held", "failed") and not versions.latest(job):
            w = _parse(told.get(r["id"]))
            if idle > STUCK_DAYS and w is not None and now - w > dt.timedelta(days=WARN_DAYS):
                out.append({"job": r["id"], "what": ["cijeli posao"], "files": [p for p in job.rglob("*") if p.is_file()], "wait": "", "whole": True})
            continue
        else:
            taken = versions.taken_at(job)
            has_it = (now - taken).total_seconds() / 86400 if taken else -1
            if taken or idle > days:
                add("snimke", raw_files(data, r["id"]))
                add("slojevi", layer_files(job))
            if idle > SRC_DAYS:
                add("izvor", source_files(data, r["id"]))
                add("ostalo", leftovers(job))
            if has_it > SRC_DAYS or idle > HD_DAYS:
                add("puna kvaliteta", hd_files(job))
        if files:
            out.append({"job": r["id"], "what": what, "files": files, "whole": False,
                        "wait": "" if r["state"] == "parts" else not_safe_yet(job, archive)})
    return out


def _sample(data: Path, job: Path, files: list[Path]) -> None:
    """The first good small video leaves its clips for the self test: a night update is then tried on a real recording of hers,
    and nobody has to prepare one (SELFTEST_DIR in the .env still wins)."""
    home, m = data / "selftest", _load(job / "package" / "manifest.json", {})
    clips = [p for p in files if p.parent == job / "package" and p.suffix.lower() in (".mp4", ".mov", ".m4v")]
    if home.exists() or m.get("kind") != "single" or m.get("device") == "selftest" or not 0 < sum(p.stat().st_size for p in clips) <= SAMPLE_MB * 1e6:
        return
    home.mkdir()
    for p in clips:
        shutil.move(str(p), str(home / p.name))


def _tidy(job: Path) -> None:
    """Folders that are empty now (asm, retry_..., work/gfx)."""
    for d in sorted((p for p in job.rglob("*") if p.is_dir()), key=lambda p: len(p.parts), reverse=True):
        if d.name not in KEEP and not any(d.iterdir()):
            try:
                d.rmdir()
            except OSError:
                pass


def run(data: Path, con, days: float = DAYS, apply: bool = False, now: dt.datetime | None = None,
        archive: Path | None = None) -> list[dict]:
    """[{job, what, files, bytes, problems}] for every job with something due. With apply it is deleted, and
    `package/RETENTION.json` records what went and when; a file that cannot be deleted is reported and left,
    the rest still go. A job whose video is not safe yet is reported with the reason and keeps everything."""
    now = now or dt.datetime.now(dt.timezone.utc)
    report = []
    for d in _plan(data, con, days, now, archive):
        job = data / "jobs" / d["job"]
        if d["wait"]:
            report.append({"job": d["job"], "what": [], "files": [], "bytes": 0, "problems": [d["wait"]]})
            continue
        entry = {"job": d["job"], "what": d["what"], "files": [str(p) for p in d["files"]],
                 "bytes": sum(p.stat().st_size for p in d["files"]), "problems": []}
        report.append(entry)
        if not apply:
            continue
        if d["whole"]:
            remove(data, con, d["job"])
            continue
        gone, freed = [], 0
        if "snimke" in d["what"]:
            _sample(data, job, d["files"])
        for p in d["files"]:
            try:
                n = p.stat().st_size if p.exists() else 0
                p.unlink(missing_ok=True)
            except OSError as e:
                entry["problems"].append(f"{p.name}: {e}")
                continue
            gone.append(p.relative_to(data).as_posix())
            freed += n
        _tidy(job)
        if not gone:
            continue
        note = job / "package" / "RETENTION.json"
        history = _load(note, [])
        history.append({"deleted_at": now.isoformat(timespec="seconds"), "what": d["what"], "bytes": freed, "files": len(gone)})
        note.write_text(json.dumps(history, ensure_ascii=False, indent=1), encoding="utf-8")
    return report


def clean_uploads(data: Path, con, apply: bool = False, now: dt.datetime | None = None) -> list[str]:
    """What is left in inbox/: an upload without a byte for UPLOAD_DAYS, and folders of uploads that ended long ago."""
    now, gone = now or dt.datetime.now(dt.timezone.utc), []
    for d in sorted((data / "inbox").glob("*")):
        if not d.is_dir():
            continue
        last = max([p.stat().st_mtime for p in d.rglob("*")] + [d.stat().st_mtime])
        quiet = now.timestamp() - last
        row = con.execute("SELECT receipt_json FROM packages WHERE id=?", (d.name,)).fetchone()
        ended = row is not None and bool(row["receipt_json"])
        if quiet < (1 if ended else UPLOAD_DAYS) * 86400:
            continue
        gone.append(d.name)
        if apply:
            shutil.rmtree(d, ignore_errors=True)
            if row is not None and not ended:
                con.execute("DELETE FROM packages WHERE id=?", (d.name,))       # her laptop starts it again from the first byte
                con.commit()
    return gone
