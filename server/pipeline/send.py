"""Gate then mail: the only way a finished video reaches Jure (Block 3.2).

`mamactl submit` calls this, and so does the worker once the render is done, so a job the worker
finishes alone and a job somebody submits by hand take exactly the same path: the gate reads the
finished MP4, every reason is written to work/gate_reasons.json, the version is kept, and only then
does the video go to the inbox.
"""
from __future__ import annotations

import json
from pathlib import Path

from . import config, db, gate, review, versions
from .notify import transition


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
        reasons = gate.check(job, cfg, dec, env)
    (job / "work").mkdir(exist_ok=True)
    (job / "work" / "gate_reasons.json").write_text(json.dumps(reasons, ensure_ascii=False, indent=1),
                                                   encoding="utf-8")
    if reasons:
        previous = db.get_job(con, job.name) or {}
        next_state = "held" if previous.get("state") == "needs_fix" else "needs_fix"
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
    transition(con, job.name, "done", title=cfg.get("title"))
    print(f"{job.name}: poslano na {to}", flush=True)
    return 0, []
