"""Review: timed corrections on a version, and asking for the next version (decision D16).

Comments live in the job folder, review/comments.json, next to the versions they point at:
  {"id": "c3", "version": 1, "t": 23.4, "text": "makni ovaj dio", "created": "...", "status": "open"}
A comment is "open" until Jure asks for a new version; then every open comment of that job becomes "sent"
with the number of the version it went into, and the job moves to state `revise`, which the worker hands to a
new Hermes session with the comments in task.md (stages.write_task).

Login to the review page: `link()` makes a code that the page swaps for a session cookie (30 days).
`mamactl review-link` prints a one time code for Jure (10 minutes); `gate.mail` puts a code at the end of every
video mail that lives MAIL_LINK_DAYS and survives being opened, so mom can pin a correction herself when she
reads the mail, hours later and on her phone. Only hashes of codes and sessions are stored. The page is served by the inbox and so only over
Tailscale (ARCHITECTURE section 10).
"""
from __future__ import annotations

import datetime as dt
import json
import secrets
from pathlib import Path

from . import db, versions

CODE_MINUTES = 10
SESSION_DAYS = 30
REVISABLE = ("done", "checked", "held")  # a job that is still being worked on gets no new request
MAX_TEXT = 1000


def _now() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc)


def _iso(t: dt.datetime) -> str:
    return t.isoformat(timespec="seconds")


# ---------------------------------------------------------------- login
def new_code(con, minutes: int | None = None, one_time: bool = True) -> str:
    """A code for the review page. Jure's own links are one time and short; the one in the mail is not.

    Mom opens her mail hours later and often on another device, so the mailed code stays valid for weeks
    and survives being used: a ten minute one time code in a mail is a link that mostly does not work.
    """
    code = secrets.token_urlsafe(16)
    for table in ("review_codes", "review_sessions"):
        con.execute(f"DELETE FROM {table} WHERE expires_at < ?", (_iso(_now()),))
    ttl = CODE_MINUTES if minutes is None else minutes
    con.execute("INSERT INTO review_codes(code_hash, expires_at, one_time) VALUES(?,?,?)",
                (db.hash_token(code), _iso(_now() + dt.timedelta(minutes=ttl)), 1 if one_time else 0))
    con.commit()
    return code


def redeem(con, code: str) -> str | None:
    """A valid code becomes a session token; an old or unknown code gives None."""
    h = db.hash_token(code or "")
    row = con.execute("SELECT expires_at, one_time FROM review_codes WHERE code_hash=?", (h,)).fetchone()
    if row and row["one_time"]:
        con.execute("DELETE FROM review_codes WHERE code_hash=?", (h,))
        con.commit()
    if not row or row["expires_at"] < _iso(_now()):
        return None
    token = secrets.token_urlsafe(32)
    con.execute("INSERT INTO review_sessions(token_hash, created_at, expires_at) VALUES(?,?,?)",
                (db.hash_token(token), _iso(_now()), _iso(_now() + dt.timedelta(days=SESSION_DAYS))))
    con.commit()
    return token


def session_ok(con, token: str | None) -> bool:
    if not token:
        return False
    row = con.execute("SELECT expires_at FROM review_sessions WHERE token_hash=?", (db.hash_token(token),)).fetchone()
    return bool(row) and row["expires_at"] >= _iso(_now())


# ---------------------------------------------------------------- comments
def base(env: dict) -> str:
    """Where the review page answers: REVIEW_BASE_URL if set, else the inbox address."""
    return (env.get("REVIEW_BASE_URL")
            or f"http://{env.get('INBOX_BIND', '127.0.0.1')}:{env.get('INBOX_PORT', '8787')}").rstrip("/")


def link(con, env: dict, minutes: int | None = None, one_time: bool = True, job: str = "") -> str:
    """Link into the review page (D16): no password to remember, one browser, straight to that video."""
    return f"{base(env)}/review/login?code={new_code(con, minutes, one_time)}" + (f"&job={job}" if job else "")


MAIL_LINK_DAYS = 30  # the one that goes by mail: she reads it later, and often on her phone


def _path(job: Path) -> Path:
    return job / "review" / "comments.json"


def comments(job: Path) -> list[dict]:
    try:
        return json.loads(_path(job).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []


def _write(job: Path, items: list[dict]) -> None:
    p = _path(job)
    p.parent.mkdir(parents=True, exist_ok=True)
    db.put(p, json.dumps(items, ensure_ascii=False, indent=1))


def add(job: Path, version: int, t: float, text: str) -> dict:
    text = (text or "").strip()
    if not text:
        raise ValueError("prazan komentar")
    if version not in versions.numbers(job):
        raise ValueError(f"verzija v{version} ne postoji")
    items = comments(job)
    c = {"id": f"c{max([int(x['id'][1:]) for x in items] or [0]) + 1}", "version": int(version),
         "t": round(max(0.0, float(t)), 2), "text": text[:MAX_TEXT], "created": _iso(_now()), "status": "open"}
    items.append(c)
    _write(job, items)
    return c


def remove(job: Path, cid: str) -> bool:
    """Only an open comment can be taken back; one that went into a version stays in the history."""
    items = comments(job)
    keep = [c for c in items if not (c["id"] == cid and c["status"] == "open")]
    if len(keep) == len(items):
        return False
    _write(job, keep)
    return True


def drop(job: Path, after: int) -> None:
    """Version `after` stands. Open comments on what came later go, and what was asked for it is not asked again (changes.submit)."""
    items = [c for c in comments(job) if not (c["status"] == "open" and c["version"] > after)]
    for c in items:
        if c["status"] == "sent" and c.get("into", 0) > after:
            c["status"] = "dropped"
    if items:
        _write(job, items)


def open_items(job: Path) -> list[dict]:
    return [c for c in comments(job) if c["status"] == "open"]


def request_revision(job: Path, con) -> int:
    """Send the open comments to Hermes as the next version. Returns the number that version will get."""
    state = (db.get_job(con, job.name) or {}).get("state")
    if state not in REVISABLE:
        raise ValueError(f"posao je u stanju {state}; nova verzija tek kad je gotov, provjeren ili zadržan")
    items = comments(job)
    todo = [c for c in items if c["status"] == "open"]
    if not todo:
        raise ValueError("nema otvorenih komentara")
    if not (job / "src.mp4").exists():
        raise ValueError("snimka za ovaj video više nije na serveru, pa se ne može napraviti nova verzija; "
                         "pošalji snimku ponovno iz aplikacije")
    target = versions.latest(job) + 1
    from . import corrections
    for c in todo:
        corrections.add(job.parents[1], c["text"], "review", job.name, c["version"], c["t"])
    for c in todo:
        c["status"] = "sent"
        c["into"] = target
    _write(job, items)
    db.set_state(con, job.name, "revise", hold_reason=None, attempts=0, next_try_at=None)
    return target


def sent_for(job: Path, target: int) -> list[dict]:
    """The comments that went into version `target`, in timeline order (for task.md and the version note)."""
    return sorted((c for c in comments(job) if c.get("into") == target), key=lambda c: (c["version"], c["t"]))


def clock(t: float) -> str:
    m, s = divmod(max(0.0, t), 60)
    return f"{int(m)}:{s:04.1f}"


def task_lines(job: Path, target: int) -> list[str]:
    """The corrections block for task.md: each comment with the source second and the words spoken there."""
    lines = []
    for c in sent_for(job, target):
        if c.get("kind") == "general":   # her general box in "Moji videi": about the whole video, no second
            lines.append(f"- v{c['version']} whole video: [general] {c['text']}")
            continue
        where = versions.to_source(job, c["version"], c["t"])
        src = f"source {where['src']:.2f} s" if where["src"] is not None else "source unknown"
        words = f', words: "{where["words"]}"' if where["words"] else ""
        kind = ""
        if c.get("kind"):
            what = [c["kind"]] + ([f"no. {c['n']}"] if c.get("n") else []) + ([c["choice"]] if c.get("choice") else [])
            kind = f"[{' '.join(map(str, what))}] "
        done = " (already changed by code in config.json: keep it)" if c.get("done_by") == "code" else ""
        lines.append(f"- v{c['version']} at {clock(c['t'])} ({src}{words}): {kind}{c.get('line') or c['text']}{done}")
    return lines
