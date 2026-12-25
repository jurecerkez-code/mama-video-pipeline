"""How Jure hears that something needs him (decision D20, D28). Telegram when it is set, else a mail to MAIL_JURE; what neither
takes right now waits in DATA_DIR/unsent.json and goes as soon as one of them works again. Nothing is ever lost silently: on
24 Dec the outage that stopped a video also swallowed the only message about it.
"""
from __future__ import annotations

import json
import textwrap
from pathlib import Path

import requests

UNSENT = "unsent.json"
KEEP_UNSENT = 40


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


def deliver(env: dict, text: str) -> str:
    """"telegram" or "mail", the way it went; empty when nothing took it."""
    try:
        if telegram(env, text):
            return "telegram"
    except Exception as exc:  # noqa: BLE001 - the token stands in requests' error text: print only what kind it was
        print(f"Telegram nije poslan: {type(exc).__name__}", flush=True)
    if env.get("MAMA_NOTIFY", "1") != "1" or not env.get("MAIL_JURE"):
        return ""
    from . import gate
    try:
        gate.send_message(env, textwrap.shorten(text, 90, placeholder=" ..."), text + "\n", env["MAIL_JURE"])
        return "mail"
    except (RuntimeError, OSError) as exc:
        print(f"mail Juri nije poslan: {type(exc).__name__}: {exc}", flush=True)
        return ""


def _waiting(data: Path) -> list[str]:
    try:
        return [str(t) for t in json.loads((data / UNSENT).read_text(encoding="utf-8"))]
    except (OSError, ValueError):
        return []


def tell(data: Path, env: dict, text: str) -> bool:
    """True when Jure has it now. False: it waits, and `flush` sends it later."""
    if env.get("MAMA_NOTIFY", "1") != "1":
        return False
    if deliver(env, text):
        return True
    try:
        (data / UNSENT).write_text(json.dumps([*_waiting(data), text][-KEEP_UNSENT:], ensure_ascii=False, indent=1), encoding="utf-8")
    except OSError as exc:
        print(f"obavijest nije ni zapisana: {exc}: {text}", flush=True)
    return False


def flush(data: Path, env: dict) -> int:
    """What waited, in order, until the first that still does not go. The worker calls it every few minutes."""
    texts, sent = _waiting(data), 0
    while texts and deliver(env, texts[0]):
        texts.pop(0)
        sent += 1
        if texts:
            (data / UNSENT).write_text(json.dumps(texts, ensure_ascii=False, indent=1), encoding="utf-8")
        else:
            (data / UNSENT).unlink(missing_ok=True)
    return sent


# The states of a job the way Jure reads them, everywhere: his notices, `mamactl jobs` and `show`, the review page, KAD_ZAPNE.md
WORDS = {"received": "čeka na red", "prepare": "spajam snimke", "prepared": "spajam snimke", "analyze": "slušam što govori",
         "analyzed": "slušam što govori", "split": "dijelim serijal", "candidates": "tražim naslovnicu", "hermes": "Hermes bira rez i naslov",
         "render": "slažem video", "gate": "provjeravam", "needs_fix": "Hermes popravlja", "revise": "Hermes radi ispravke", "rerender": "slažem izmjenu",
         "done": "gotov", "checked": "gotov, mail nije otišao", "held": "zadržan", "failed": "nije uspio", "parts": "podijeljen na dijelove"}
TELLS_JURE = ("done", "held", "failed", "checked")


def job_notice(env: dict, kind: str, job_id: str, title: str = "", reason: str = "", data: Path | None = None) -> None:
    """Short Croatian message, never the file, transcript or secret content. A finished video is mailed anyway, so "gotov" is
    only a Telegram; the other three need him and take every way there is."""
    if kind not in TELLS_JURE:
        raise ValueError(kind)
    text = f"mama-pipeline: {title or 'video'}, {WORDS[kind]}."
    if reason:
        text += f" {reason}"
    if kind != "done" and data is not None:
        tell(data, env, text)
        return
    try:
        telegram(env, text)
    except Exception as exc:  # noqa: BLE001 - a held or sent job stays valid if the notice cannot be delivered
        print(f"Telegram obavijest nije poslana: {type(exc).__name__}", flush=True)


LATE = ("Video malo kasni", "Bok mama, snimke su stigle, ali video treba još malo. Jure je dobio obavijest i javit će ti se.\n")


def late(env: dict, data: Path | None, job_id: str, row: dict) -> None:
    """Auto mode: nobody but her waits for this video, so she gets one mail (features/04_edit.feature, UX_COPY_HR). In shadow mode she
    does not know yet that it exists, and a change she asked for already says so in her program."""
    from . import config, gate
    if config.mode(env) != "auto" or row.get("mode") != "auto" or not env.get("MAIL_MOM") or data is None:
        return
    told = data / "jobs" / job_id / "work" / "mama_zna.txt"
    if told.exists() or (data / "jobs" / job_id / "versions").is_dir():
        return
    try:
        gate.send_message(env, *LATE, env["MAIL_MOM"])
        told.parent.mkdir(parents=True, exist_ok=True)
        told.write_text("Video malo kasni\n", encoding="utf-8")
    except (RuntimeError, OSError) as exc:      # Jure's notice says what is wrong; this one is only a kindness
        print(f"mail mami nije poslan: {type(exc).__name__}", flush=True)


def data_of(con) -> Path | None:
    """The data folder: the jobs live next to their queue file."""
    queue = con.execute("PRAGMA database_list").fetchone()[2]
    return Path(queue).parent if queue else None


def transition(con, job_id: str, state: str, **fields) -> None:
    """Every state change that ends or stops a job goes through here, so Jure hears about it
    (ARCHITECTURE section 5, Job states) and never from mom first."""
    from . import config, db
    data = data_of(con)
    if state in ("held", "failed") and data:       # first the room: a full disk could not even write down the new state
        from . import housekeeping
        housekeeping.drop_layers(data / "jobs" / job_id)
    if not db.set_state(con, job_id, state, **fields):
        return              # it is somewhere else by now (only_if)
    if state in TELLS_JURE:
        from . import gate
        row = db.get_job(con, job_id) or {}
        trial = bool(data) and gate.manifest(data / "jobs" / job_id).get("device") == "selftest"
        reason = fields.get("hold_reason") or ("" if state == "done" else row.get("hold_reason") or "")
        hint = f" Pogledaj: mamactl show {job_id}" if state in ("held", "failed", "checked") else ""
        env = config.load()
        if state == "held" and not trial and data and (data / "jobs" / job_id / "out.mp4").is_file() and env.get("REVIEW_BASE_URL"):
            from . import review
            hint = " Pogledaj video i odluči: " + review.link(con, env, minutes=review.MAIL_LINK_DAYS * 24 * 60, one_time=False, job=job_id)
        if state == "done" and env.get("REVIEW_BASE_URL"):
            hint += f" Pregled i ispravci: {env['REVIEW_BASE_URL'].rstrip('/')}/review/{job_id}"
        job_notice(env, state, job_id, title="nedjeljna proba" if trial else row.get("title") or "", reason=(reason[:300] + hint).strip(), data=data)
        if state in ("held", "failed"):
            late(env, data, job_id, row)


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
