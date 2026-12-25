"""Gate then mail: the only way a finished video reaches Jure or mom (Block 3.2).

`mamactl submit` calls this, and so does the worker once the render is done, so a job the worker
finishes alone and a job somebody submits by hand take exactly the same path: the gate reads the
finished MP4, every reason is written to work/gate_reasons.json, the version is kept, and only then
does the video go to the inbox.
"""
from __future__ import annotations

import datetime as dt
import json
from pathlib import Path

from . import config, db, gate, llm, review, versions, vision
from .notify import data_of, tell, transition


WAIT = "gate_wait.json"
ASK_AGAIN_MIN = 10
ASK_FOR_H = 12
TELL_AFTER = 6          # tries: an hour of silence is worth a word to Jure, although it goes on by itself


def _waited(job: Path) -> dict:
    try:
        return json.loads((job / "work" / WAIT).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def ask_later(job: Path, con, why: Exception, state: str | None = None) -> tuple[int, list[str]]:
    """The model does not answer: the job stays where it is (a finished video in state `gate`) and is asked about again in 10
    minutes (features/04_edit.feature). Nothing is spent, Hermes' second chance stays; after 12 hours of silence the job is held.
    A refused key or an empty account (llm.Refused, vision.KeyRefused) is told at once, and goes on by itself once it is paid."""
    w, now = _waited(job), (db.get_job(con, job.name) or {}).get("state")
    n = int(w.get("tries", 0)) + 1
    if n > ASK_FOR_H * 60 // ASK_AGAIN_MIN:
        (job / "work" / WAIT).unlink(missing_ok=True)
        transition(con, job.name, "held", hold_reason=f"model ne odgovara već {ASK_FOR_H} sati: {why}"[:500])
        return 1, [str(why)]
    refused = isinstance(why, (llm.Refused, vision.KeyRefused))
    if n == (1 if refused else TELL_AFTER) and (data := data_of(con)):
        tell(data, config.load(), f"mama-pipeline: posao {job.name} čeka. {why}. Pitam ponovno svakih {ASK_AGAIN_MIN} minuta, "
                                  f"idućih {ASK_FOR_H} sati; kad odgovori, ide dalje sam.")
    (job / "work").mkdir(exist_ok=True)
    (job / "work" / WAIT).write_text(json.dumps({"tries": n, "was": w.get("was") or now}), encoding="utf-8")
    when = dt.datetime.now(dt.timezone.utc) + dt.timedelta(minutes=ASK_AGAIN_MIN)
    db.set_state(con, job.name, state or now, hold_reason=str(why)[:300], attempts=0, next_try_at=when.isoformat(timespec="seconds"))
    print(f"{job.name}: model ne odgovara, pitam ponovno za {ASK_AGAIN_MIN} min ({n}. put): {why}", flush=True)
    return 3, [str(why)]


def submit(job: Path, con, env: dict | None = None) -> tuple[int, list[str]]:
    """Run the gate on the job and mail the video. Returns (exit code, reasons); 0 means it went out."""
    manifest = json.loads((job / "package" / "manifest.json").read_text(encoding="utf-8"))
    env = dict(env if env is not None else config.load())
    env["scripts"] = list(manifest.get("scripts") or [])
    cfg: dict = {}
    missing = [n for n in ("decision.json", "config.json") if not (job / n).exists()]
    if missing:
        reasons = [f"{n} ne postoji" for n in missing]
    else:
        try:
            cfg = json.loads((job / "config.json").read_text(encoding="utf-8"))
            dec = json.loads((job / "decision.json").read_text(encoding="utf-8"))
            reasons = gate.check(job, cfg, dec, env)
        except vision.NoAnswer as exc:
            return ask_later(job, con, exc, state="gate")
        except (ValueError, KeyError, TypeError, AttributeError, IndexError) as exc:
            reasons = [f"decision.json ili config.json nije ispravan ({type(exc).__name__}: {exc}); napiši oba ponovno po shemi"]
    (job / "work").mkdir(exist_ok=True)
    (job / "work" / "gate_reasons.json").write_text(json.dumps(reasons, ensure_ascii=False, indent=1),
                                                   encoding="utf-8")
    waited = _waited(job)
    (job / "work" / WAIT).unlink(missing_ok=True)
    if reasons:
        previous = db.get_job(con, job.name) or {}
        next_state = "held" if "needs_fix" in (previous.get("state"), waited.get("was")) else "needs_fix"
        transition(con, job.name, next_state, hold_reason="; ".join(reasons)[:500], attempts=0, next_try_at=None)
        print(f"{job.name}: {next_state}, {len(reasons)} razlog(a):", flush=True)
        for r in reasons:
            print("  -", r, flush=True)
        return 1, reasons
    # Decision D16: every video that passed the gate is kept as the next version before it is mailed.
    target = versions.latest(job) + 1
    fixed = review.sent_for(job, target)
    note = ("Ispravci: " + "; ".join(f"v{c['version']} {review.clock(c['t'])} {c.get('line') or c['text']}" for c in fixed)
            if fixed else "prva montaža")
    by = "code" if fixed and all(c.get("done_by") == "code" for c in fixed) else "hermes"  # D23 fast path
    n = versions.save(job, note, by=by, feedback=[c["id"] for c in fixed])
    print(f"{job.name}: verzija v{n} spremljena", flush=True)
    return _post(job, con, cfg, env)


def approve(job: Path, con, env: dict) -> str:
    """Jure watched a video the gate had stopped, and it is good: it becomes a version, mom sees it in her program and gets the mail.
    Returns who the mail went to, empty when it did not go (then the job waits in `checked`, like any other)."""
    state = (db.get_job(con, job.name) or {}).get("state")
    if state != "held" or not (job / "out.mp4").exists():
        raise ValueError(f"odobriti se može samo zadržan video (stanje: {state})")
    n = versions.save(job, "Jure je odobrio zadržan video", by="jure")
    versions.release(job)
    cfg = json.loads((versions.root(job) / f"v{n}" / "config.json").read_text(encoding="utf-8"))
    try:
        to = gate.mail(job, cfg, env, con, to=env.get("MAIL_MOM") or env.get("MAIL_JURE", ""))
    except (RuntimeError, OSError) as exc:
        transition(con, job.name, "checked", title=cfg.get("title"), hold_reason=f"mail nije poslan: {exc}"[:500], attempts=0, next_try_at=_next_mail(job))
        return ""
    transition(con, job.name, "done", title=cfg.get("title"), hold_reason=None, attempts=0, next_try_at=None)
    return to


MAIL_AGAIN_H = 48       # a mailbox that is full or a password that was changed: Jure has two days


def _post(job: Path, con, cfg: dict, env: dict) -> tuple[int, list[str]]:
    try:
        to = gate.mail(job, cfg, env, con)
    except (RuntimeError, OSError) as exc:  # smtplib errors are OSError subclasses
        row = db.get_job(con, job.name) or {}
        print(f"{job.name}: gate prošao, mail nije poslan: {exc}", flush=True)
        again = dict(title=cfg.get("title"), hold_reason=f"mail nije poslan: {exc}"[:500], attempts=0,
                     next_try_at=_next_mail(job))
        if row.get("state") == "checked":
            db.set_state(con, job.name, "checked", **again)      # Jure heard it the first time
        else:
            transition(con, job.name, "checked", **again)
        return 2, []
    (job / "work" / "mail_since.txt").unlink(missing_ok=True)
    transition(con, job.name, "done", title=cfg.get("title"), hold_reason=None, attempts=0, next_try_at=None)
    print(f"{job.name}: poslano na {to}", flush=True)
    return 0, []


def _next_mail(job: Path) -> str | None:
    """Every half an hour for two days, then only by hand (mamactl resend). None: no more tries."""
    p, now = job / "work" / "mail_since.txt", dt.datetime.now(dt.timezone.utc)
    try:
        since = dt.datetime.fromisoformat(p.read_text(encoding="utf-8").strip())
    except (OSError, ValueError):
        since = now
        p.write_text(now.isoformat(timespec="seconds"), encoding="utf-8")
    if now - since > dt.timedelta(hours=MAIL_AGAIN_H):
        return None
    return (now + dt.timedelta(minutes=30)).isoformat(timespec="seconds")


def mail_again(job: Path, con, env: dict | None = None) -> tuple[int, list[str]]:
    """State `checked`: the video passed and is kept, only its mail did not go. She sees it in her program meanwhile."""
    n = versions.latest(job)
    if not n:
        db.set_state(con, job.name, "checked", next_try_at=None)
        return 2, []
    cfg = json.loads((versions.root(job) / f"v{n}" / "config.json").read_text(encoding="utf-8"))
    return _post(job, con, cfg, dict(env if env is not None else config.load()))
