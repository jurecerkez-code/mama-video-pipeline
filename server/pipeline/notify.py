"""Optional Telegram notices to Jure, centralised so a failure is never invisible.
The missing chat is logged by the caller, never interpreted as success.
"""
from __future__ import annotations

from pathlib import Path

import requests


def telegram(env: dict, text: str) -> bool:
    token = env.get("TELEGRAM_BOT_TOKEN")
    chat = env.get("TELEGRAM_CHAT_ID")
    if not token or not chat:
        return False
    if not env.get("MAMA_NOTIFY", "1") == "1":
        return False
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    response = requests.post(url, json={"chat_id": chat, "text": text}, timeout=20)
    response.raise_for_status()
    return True


TELLS_JURE = {"done": "gotov", "held": "parkiran", "failed": "pao", "checked": "provjeren, ali mail nije poslan"}


def job_notice(env: dict, kind: str, job_id: str, title: str = "", reason: str = "") -> None:
    """Short Croatian message, never the file, transcript or secret content."""
    if kind not in TELLS_JURE:
        raise ValueError(kind)
    state = TELLS_JURE[kind]
    text = f"mama-pipeline: posao {job_id} je {state}."
    if title:
        text += f" {title}."
    if reason:
        text += f" {reason}"
    try:
        telegram(env, text)
    except Exception as exc:
        # Telegram is auxiliary: a held or sent job stays valid if the notice cannot be delivered.
        print(f"Telegram obavijest nije poslana: {exc}")


def transition(con, job_id: str, state: str, **fields) -> None:
    """Every state change that ends or stops a job goes through here, so Jure hears about it on Telegram
    (ARCHITECTURE section 5, Job states) and never from mom first."""
    from . import config, db
    db.set_state(con, job_id, state, **fields)
    if state in ("held", "failed"):
        from . import housekeeping
        queue = con.execute("PRAGMA database_list").fetchone()[2]      # the jobs live next to their queue file
        if queue:
            housekeeping.drop_layers(Path(queue).parent / "jobs" / job_id)
    if state in TELLS_JURE:
        row = db.get_job(con, job_id) or {}
        reason = fields.get("hold_reason") or ("" if state == "done" else row.get("hold_reason") or "")
        hint = f" Pogledaj: mamactl show {job_id}" if state in ("held", "failed", "checked") else ""
        env = config.load()
        if state == "done" and env.get("REVIEW_BASE_URL"):
            hint += f" Pregled i ispravci: {env['REVIEW_BASE_URL'].rstrip('/')}/review/{job_id}"
        job_notice(env, state, job_id, title=row.get("title") or "", reason=(reason[:300] + hint).strip())


def healthcheck(env: dict, timeout: int = 10) -> bool:
    """Ping HEALTHCHECK_URL (Healthchecks.io): when the pings stop, Healthchecks mails Jure (decision D20)."""
    url = (env.get("HEALTHCHECK_URL") or "").strip()
    if not url.startswith("https://"):
        return False
    import urllib.request
    try:
        with urllib.request.urlopen(url, timeout=timeout) as r:
            return r.status == 200
    except Exception:  # noqa: BLE001 - a missed ping is exactly what Healthchecks is there to notice
        return False
