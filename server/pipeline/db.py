"""SQLite queue (ARCHITECTURE section 4): devices, packages, jobs and the history of every stage run."""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import secrets
import sqlite3
import threading
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS devices (name TEXT PRIMARY KEY, token_hash TEXT NOT NULL, created_at TEXT,
                                    last_report_at TEXT, last_report_json TEXT);
CREATE TABLE IF NOT EXISTS packages (id TEXT PRIMARY KEY, device TEXT, manifest_json TEXT, received_at TEXT,
                                     finalized_at TEXT, receipt_json TEXT);
CREATE TABLE IF NOT EXISTS jobs (id TEXT PRIMARY KEY, package_id TEXT, video_index INTEGER DEFAULT 0, state TEXT,
                                 mode TEXT, title TEXT, hold_reason TEXT, created_at TEXT, updated_at TEXT);
CREATE TABLE IF NOT EXISTS invites (code_hash TEXT PRIMARY KEY, name TEXT, expires_at TEXT, tries INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS review_codes (code_hash TEXT PRIMARY KEY, expires_at TEXT);
CREATE TABLE IF NOT EXISTS review_sessions (token_hash TEXT PRIMARY KEY, created_at TEXT, expires_at TEXT);
CREATE TABLE IF NOT EXISTS stage_runs (id INTEGER PRIMARY KEY AUTOINCREMENT, job_id TEXT, stage TEXT,
                                       started_at TEXT, ended_at TEXT, duration_ms INTEGER,
                                       ok INTEGER, error TEXT);
"""


def now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def put(path: Path, text: str) -> None:
    """The whole file on the disk, or the one from before. Linux keeps what is written in memory for up to half a minute, and a power cut
    in between leaves files of 0 bytes under their right names (tried 25 Dec 2026)."""
    tmp = path.with_name(path.name + ".part")
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(text)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


def local(when: str | None) -> str:
    """A moment from the queue, which keeps UTC, the way Jure reads it: by the clock of the server, 25.12. 09:12."""
    if not when:
        return "?"
    t = dt.datetime.fromisoformat(when)
    return (t if t.tzinfo else t.replace(tzinfo=dt.timezone.utc)).astimezone().strftime("%d.%m. %H:%M")


# Columns added after the first queue.sqlite files existed; connect() adds them to an older file.
LATER_COLUMNS = {"jobs": [("attempts", "INTEGER DEFAULT 0"), ("next_try_at", "TEXT")],
                 "review_codes": [("one_time", "INTEGER DEFAULT 1")]}


def connect(data_dir: Path) -> sqlite3.Connection:
    data_dir.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(data_dir / "queue.sqlite", timeout=30, check_same_thread=False)
    con.row_factory = sqlite3.Row
    con.executescript(SCHEMA)
    for table, cols in LATER_COLUMNS.items():
        have = {r["name"] for r in con.execute(f"PRAGMA table_info({table})")}
        for name, decl in cols:
            if name not in have:
                con.execute(f"ALTER TABLE {table} ADD COLUMN {name} {decl}")
    con.commit()
    return con


class PerThread:
    """A connection of its own for every thread that asks. The inbox answers several requests at the same moment, each in a thread, and
    two of them on one connection got each other's answers: one in ten a 500 or, worse, a 401, and then her program says that this
    laptop is not connected to the server (25 Dec 2026). One could also save half of what the other was still writing."""

    def __init__(self, data_dir: Path):
        self._data, self._mine = data_dir, threading.local()

    def __getattr__(self, name: str):
        if not hasattr(self._mine, "con"):
            self._mine.con = connect(self._data)
        return getattr(self._mine.con, name)


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def add_device(con: sqlite3.Connection, name: str) -> str:
    """New token for a device (replaces an old one). Shown once; only its hash is stored."""
    token = secrets.token_urlsafe(32)
    con.execute("INSERT INTO devices(name, token_hash, created_at) VALUES(?,?,?) "
                "ON CONFLICT(name) DO UPDATE SET token_hash=excluded.token_hash", (name, hash_token(token), now()))
    con.commit()
    return token


def device_for_token(con: sqlite3.Connection, token: str) -> str | None:
    row = con.execute("SELECT name FROM devices WHERE token_hash=?", (hash_token(token),)).fetchone()
    return row["name"] if row else None


def add_job(con: sqlite3.Connection, package_id: str, mode: str) -> None:
    con.execute("INSERT OR IGNORE INTO jobs(id, package_id, state, mode, created_at, updated_at) VALUES(?,?,?,?,?,?)",
                (package_id, package_id, "received", mode, now(), now()))
    con.commit()


def jobs(con: sqlite3.Connection, last: int = 20) -> list[dict]:
    rows = con.execute("SELECT j.*, p.device, p.manifest_json FROM jobs j LEFT JOIN packages p ON p.id=j.package_id "
                       "ORDER BY j.created_at DESC LIMIT ?", (last,)).fetchall()
    out = []
    for r in rows:
        m = json.loads(r["manifest_json"] or "{}")
        out.append({"id": r["id"], "state": r["state"], "title": r["title"], "hold_reason": r["hold_reason"], "device": r["device"],
                    "kind": m.get("kind"), "clips": len(m.get("clips", [])), "created_at": r["created_at"]})
    return out


def set_state(con: sqlite3.Connection, job_id: str, state: str, only_if: str | None = None, **fields) -> bool:
    """Move a job to a new state; title, hold_reason, attempts and next_try_at can change with it. With `only_if` only from that state,
    in one step: of two clicks at the same moment one gets True, and a change she sent meanwhile is not written over.

    Jure hears about done, checked, held and failed through notify.transition, which calls this."""
    con.execute("INSERT OR IGNORE INTO jobs(id, package_id, state, mode, created_at, updated_at) VALUES(?,?,?,?,?,?)",
                (job_id, job_id, state, "shadow", now(), now()))
    sets = ["state=?", "updated_at=?"]
    vals: list = [state, now()]
    for k in ("title", "hold_reason", "attempts", "next_try_at"):
        if k in fields:
            sets.append(f"{k}=?")
            vals.append(fields[k])
    where, more = ("id=?", (job_id,)) if only_if is None else ("id=? AND state=?", (job_id, only_if))
    moved = con.execute(f"UPDATE jobs SET {', '.join(sets)} WHERE {where}", (*vals, *more)).rowcount
    con.commit()
    return moved == 1


def settled(con: sqlite3.Connection, job_id: str) -> None:
    """The step ended well: its tries are forgotten, the state stays."""
    con.execute("UPDATE jobs SET attempts=0, next_try_at=NULL WHERE id=?", (job_id,))
    con.commit()


def get_job(con: sqlite3.Connection, job_id: str) -> dict | None:
    r = con.execute("SELECT * FROM jobs WHERE id=?", (job_id,)).fetchone() or \
        con.execute("SELECT * FROM jobs WHERE id LIKE ? ORDER BY id", (job_id + "%",)).fetchone()
    return dict(r) if r else None


def time_stage(con: sqlite3.Connection, job_id: str, stage: str, fn, on_error=None) -> int:
    """Run one stage and keep its timing even when it throws, so a retry never hides the first attempt."""
    import time
    started = now()
    t0 = time.perf_counter()
    try:
        result = fn(job_id)
    except Exception as exc:
        ms = int((time.perf_counter() - t0) * 1000)
        con.execute("INSERT INTO stage_runs(job_id, stage, started_at, ended_at, duration_ms, ok, error) "
                    "VALUES(?,?,?,?,?,?,?)", (job_id, stage, started, now(), ms, 0, str(exc)[:1000]))
        con.commit()
        if on_error:
            on_error(exc)
        raise
    ms = int((time.perf_counter() - t0) * 1000)
    con.execute("INSERT INTO stage_runs(job_id, stage, started_at, ended_at, duration_ms, ok) "
                "VALUES(?,?,?,?,?,1)", (job_id, stage, started, now(), ms))
    con.commit()
    return result


def stage_history(con: sqlite3.Connection, job_id: str | None = None) -> list[dict]:
    sql = "SELECT * FROM stage_runs"
    params: tuple = ()
    if job_id:
        sql += " WHERE job_id=?"
        params = (job_id,)
    sql += " ORDER BY id"
    return [dict(r) for r in con.execute(sql, params)]
