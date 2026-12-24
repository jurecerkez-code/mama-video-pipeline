"""Gate then mail: the only way a finished video reaches Jure (Block 3.2).

`mamactl submit` calls this, and so does the worker once the render is done, so a job the worker
finishes alone and a job somebody submits by hand take exactly the same path: the gate reads the
finished MP4, every reason is written to work/gate_reasons.json, the version is kept, and only then
does the video go to the inbox.
"""
from __future__ import annotations

import datetime as dt
import json
from pathlib import Path

from . import config, db, gate, review, versions, vision
from .notify import transition


WAIT = "gate_wait.json"
ASK_AGAIN_MIN = 10
ASK_FOR_H = 12


def _waited(job: Path) -> dict:
    try:
        return json.loads((job / "work" / WAIT).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _ask_later(job: Path, con, why: str) -> tuple[int, list[str]]:
    """The vision model does not answer: the finished video waits in state `gate` and is judged again in 10 minutes
    (features/04_edit.feature). Hermes' second chance stays; after 12 hours of silence the job is held for Jure."""
    w = _waited(job)
    n = int(w.get("tries", 0)) + 1
    if n > ASK_FOR_H * 60 // ASK_AGAIN_MIN:
        (job / "work" / WAIT).unlink(missing_ok=True)
        transition(con, job.name, "held", hold_reason=f"model za slike ne odgovara već {ASK_FOR_H} sati: {why}"[:500])
        return 1, [why]
    was = w.get("was") or (db.get_job(con, job.name) or {}).get("state")
    (job / "work" / WAIT).write_text(json.dumps({"tries": n, "was": was}), encoding="utf-8")
    when = dt.datetime.now(dt.timezone.utc) + dt.timedelta(minutes=ASK_AGAIN_MIN)
    db.set_state(con, job.name, "gate", hold_reason=why[:300], next_try_at=when.isoformat(timespec="seconds"))
    print(f"{job.name}: model za slike ne odgovara, pitam ponovno za {ASK_AGAIN_MIN} min ({n}. put)", flush=True)
    return 3, [why]


def submit(job: Path, con, env: dict | None = None) -> tuple[int, list[str]]:
    """Run the gate on the job and mail the video. Returns (exit code, reasons); 0 means it went out."""
    manifest = json.loads((job / "package" / "manifest.json").read_text(encoding="utf-8"))
    env = dict(env if env is not None else config.load())
    env["scripts"] = list(manifest.get("scripts") or [])
    missing = [n for n in ("decision.json", "config.json") if not (job / n).exists()]
    if missing:
        reasons = [f"{n} ne postoji" for n in missing]
    else:
        cfg = json.loads((job / "config.json").read_text(encoding="utf-8"))
        dec = json.loads((job / "decision.json").read_text(encoding="utf-8"))
        try:
            reasons = gate.check(job, cfg, dec, env)
        except vision.NoAnswer as exc:
            return _ask_later(job, con, str(exc))
    (job / "work").mkdir(exist_ok=True)
    (job / "work" / "gate_reasons.json").write_text(json.dumps(reasons, ensure_ascii=False, indent=1),
                                                   encoding="utf-8")
    waited = _waited(job)
    (job / "work" / WAIT).unlink(missing_ok=True)
    if reasons:
        previous = db.get_job(con, job.name) or {}
        next_state = "held" if "needs_fix" in (previous.get("state"), waited.get("was")) else "needs_fix"
        transition(con, job.name, next_state, hold_reason="; ".join(reasons)[:500])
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
    try:
        to = gate.mail(job, cfg, env, con)
    except (RuntimeError, OSError) as exc:  # smtplib errors are OSError subclasses
        transition(con, job.name, "checked", hold_reason=f"mail nije poslan: {exc}"[:500])
        print(f"{job.name}: gate prošao, mail nije poslan: {exc}", flush=True)
        return 2, []
    transition(con, job.name, "done", title=cfg.get("title"), hold_reason=None, next_try_at=None)
    print(f"{job.name}: poslano na {to}", flush=True)
    return 0, []
