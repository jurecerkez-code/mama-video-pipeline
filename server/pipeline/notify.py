"""Optional Telegram notices to Jure, centralised so a failure is never invisible.
The missing chat is logged by the caller, never interpreted as success.
"""
from __future__ import annotations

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


def job_notice(env: dict, kind: str, job_id: str, title: str = "", reason: str = "") -> None:
    """Short Croatian message, never the file, transcript or secret content."""
    if kind not in ("done", "held", "failed"):
        raise ValueError(kind)
    state = {"done": "gotov", "held": "parkiran", "failed": "pao"}[kind]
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