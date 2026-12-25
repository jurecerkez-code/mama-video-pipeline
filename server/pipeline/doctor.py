"""Is this server ready? `mamactl check` asks every part once and says it in one line each (POSTAVLJANJE.md, end of part 1).

It really uses each thing: the model answers a question and looks at a picture, Hermes says one word, a graphic is drawn, a mail
goes out to Jure. Nothing here is guessed from a setting being filled in. `setup.sh` ends with it, and it is the first thing to
run when something does not work.
"""
from __future__ import annotations

import os
import shutil
import smtplib
import subprocess
import tempfile
from pathlib import Path

OK, BAD, NOTE = "[OK]", "[!!]", "[--]"          # [--]: works without it, but Jure should know
AGAIN = "na svom Windows laptopu ponovi dvoklik na tools\\novi_server.cmd, on to donese"


def machine(data: Path) -> tuple[str, str]:
    d, name, gb = shutil.disk_usage(data), "", 0.0
    try:
        name = next(l.split("=", 1)[1].strip().strip('"') for l in Path("/etc/os-release").read_text(encoding="utf-8").splitlines() if l.startswith("PRETTY_NAME="))
        gb = int(next(l.split()[1] for l in Path("/proc/meminfo").read_text(encoding="utf-8").splitlines() if l.startswith("MemTotal"))) / 1e6
    except (OSError, StopIteration, ValueError):
        pass
    free = d.free / 1e9
    text = f"{name or os.name}, {gb:.0f} GB memorije, {os.cpu_count()} jezgri, {free:.0f} GB slobodno"
    if 0 < gb < 7:
        return BAD, text + ": premalo memorije, treba 16 GB (najmanje 8)"
    if free < 10:
        return BAD, text + ": premalo mjesta, sada odmah oslobodi: mamactl maintenance --apply"
    if free < 30:           # stages.room_for: the longest recipe
        return NOTE, text + ": za kratke videe dosta, za dug recept treba oko 30 GB"
    return OK, text


def network(env: dict) -> tuple[str, str]:
    from . import housekeeping, review
    if env.get("INBOX_BIND", "127.0.0.1") == "127.0.0.1":
        return BAD, f"Tailscale nije u postavkama, mamin laptop ne može doći do servera; {housekeeping.REPAIR}"
    if s := housekeeping.key_expiry():
        return NOTE, s.removeprefix("UPOZORENJE: ")
    if env["INBOX_BIND"] in review.base(env):
        return NOTE, (f"Tailscale, ali server nema ime, samo broj ({review.base(env)}). U Tailscale konzoli pod DNS uključi MagicDNS, pa {housekeeping.REPAIR}. "
                      "S imenom mamin laptop nađe i novi server ako se ovaj pokvari")
    if (name := review.base(env).split("//")[1].split(".")[0]) != "video-server":
        return NOTE, (f"Tailscale zove ovaj server {name}, jer u konzoli stoji još jedan video-server. Obriši onaj stari, ovom kroz tri točkice promijeni ime u "
                      f"video-server, pa {housekeeping.REPAIR}")
    return OK, f"Tailscale, adresa za mamin program: {review.base(env)}"


def mail(env: dict) -> tuple[str, str]:
    from . import gate
    if not env.get("MAIL_JURE"):
        return BAD, "MAIL_JURE nije upisan, nema kome javiti: sudo nano /etc/mama-pipeline/.env"
    try:
        gate.send_message(env, "mama-pipeline: server je spojen", "Ovaj mail je poslao novi server. Ako ga čitaš, slanje videa mailom radi.\n", env["MAIL_JURE"])
    except smtplib.SMTPAuthenticationError:
        return BAD, ("Google ne prima prijavu za mail. SMTP_USER mora biti cijela adresa, a SMTP_APP_PASSWORD lozinka za aplikacije od 16 slova "
                     "(myaccount.google.com/apppasswords), ne obična lozinka")
    if not env.get("MAIL_MOM"):
        return NOTE, "Mail radi. MAIL_MOM je prazan: mama video dobiva samo u programu"
    return OK, f"Mail radi, probni je otišao na {env['MAIL_JURE']}"


def telegram(env: dict) -> tuple[str, str]:
    from . import notify
    if notify.telegram(env, "mama-pipeline: server je spojen"):
        return OK, "Telegram radi, probna poruka je poslana"
    return NOTE, "Telegram nije upisan, obavijesti idu mailom"


def alarm(env: dict) -> tuple[str, str]:
    if env.get("HEALTHCHECK_URL"):
        return OK, "Alarm za ugašen server (healthchecks.io) je upisan"
    return NOTE, "HEALTHCHECK_URL je prazan: ako se cijeli server ugasi, nitko ti ne javi (POSTAVLJANJE.md, dio 1 d)"


def model(env: dict) -> tuple[str, str]:
    from PIL import Image
    from . import llm, vision
    llm.ask('Which word is misspelled: "crjeva" or "crijeva"? JSON: {"word": "..."}', env, lambda d: d["word"])
    with tempfile.TemporaryDirectory() as tmp:
        Image.new("RGB", (64, 64), "red").save(Path(tmp) / "red.png")
        vision.answer(Path(tmp) / "red.png", "Is this picture red?", env)
    return OK, f"Nebius odgovara na tekst i na sliku ({env.get('LLM_TEXT_MODEL', '').split('/')[-1]})"


def hermes(env: dict) -> tuple[str, str]:
    """The same way the worker starts it, with a question that costs nothing."""
    from . import housekeeping, stages
    local = Path.home() / ".local" / "bin" / "hermes"
    exe = os.environ.get("MAMA_HERMES") or shutil.which("hermes") or (str(local) if local.exists() else "")
    if not exe:
        return BAD, f"Hermes nije instaliran, video se ne može montirati; {housekeeping.REPAIR}"
    stages.hermes_key()
    with tempfile.TemporaryDirectory() as tmp:
        q = Path(tmp) / "pitanje.md"
        q.write_text("Answer with the single word RADI. Use no tools.\n", encoding="utf-8")
        r = subprocess.run([exe, "-p", os.environ.get("MAMA_HERMES_PROFILE") or "mama", "chat", "--oneshot", "-Q", "--query-file", str(q), "--max-turns", "2"],
                           cwd=tmp, env=stages.hermes_env(), capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=240)
    if r.returncode or "RADI" not in r.stdout.upper():
        return BAD, "Hermes ne odgovara: " + ((r.stderr or r.stdout).strip().splitlines() or ["bez poruke"])[-1][:200]
    return OK, "Hermes odgovara, profil mama je spreman"


def hearing(env: dict) -> tuple[str, str]:
    from . import stages
    name = env.get("WHISPER_MODEL") or "large-v3"
    if Path(name).is_dir():
        return (OK, "Hrvatski model za slušanje je na serveru") if (Path(name) / "model.bin").is_file() else (BAD, f"U mapi {name} nema modela za slušanje; {AGAIN}")
    code = f"from faster_whisper.utils import download_model; download_model({name!r}, local_files_only=True); print('ok')"
    r = subprocess.run([stages.editor_python(), "-c", code], capture_output=True, text=True, timeout=120)
    if "ok" not in r.stdout:
        return NOTE, f"Model za slušanje {name} još nije skinut, skinut će se uz prvi video"
    return NOTE, f"Sluša opći model {name}. Tvoj hrvatski, s tvog laptopa, griješi manje"


def music(env: dict) -> tuple[str, str]:
    p = env.get("MAMA_MUSIC") or ""
    return (OK, "Glazba je na serveru") if p and Path(p).is_file() else (BAD, f"Glazbe nema, video bi dobio umjetnu koju ne želiš; {AGAIN}")


def extras(env: dict) -> tuple[str, str]:
    from . import housekeeping
    s = housekeeping.extras_state(env)
    return (BAD if s.startswith("NE RADE") else OK), s[0].upper() + s[1:]


def services() -> tuple[str, str]:
    from . import housekeeping
    if not shutil.which("systemctl"):
        return NOTE, "Ovo nije Linux server, servisi se ne provjeravaju"
    units = [("mama-inbox", "active"), ("mama-worker", "active")] + [(f"mama-{t}.timer", "enabled") for t in ("maintenance", "health", "update", "selftest")]
    bad = [u for u, want in units if subprocess.run(["systemctl", "is-active" if want == "active" else "is-enabled", u], capture_output=True, text=True).stdout.strip() != want]
    if bad:
        return BAD, "Ne radi: " + ", ".join(bad) + "; " + housekeeping.REPAIR
    return OK, "Primanje, montaža i noćni poslovi rade i pale se sami"


def battery() -> tuple[str, str] | None:
    from . import housekeeping
    b = housekeeping.battery()
    if not b:
        return None
    return (NOTE if "bez ograničenja" in b else OK), "Baterija " + b + (". Ako se može vaditi, izvadi je" if "bez ograničenja" in b else "")


def laptops(con) -> list[tuple[str, str]]:
    from . import clients, db
    known = [d for d in clients.devices(con) if d["name"] != "selftest"]
    if not known:
        return [(NOTE, "Mamin laptop još nije spojen. Sljedeći korak: mamactl device add mama-laptop")]
    return [(OK, f"{d['name']}: program {d.get('client_version')}, javio se {db.local(d['reported_at'])}") if d.get("reported_at")
            else (NOTE, f"{d['name']}: dodan, još se nije javio") for d in known]


def run(data: Path, con, env: dict) -> list[tuple[str, str]]:
    out = []
    parts = [("računalo", lambda: machine(data)), ("Tailscale", lambda: network(env)), ("servisi", services), ("mail", lambda: mail(env)),
             ("Telegram", lambda: telegram(env)), ("alarm", lambda: alarm(env)), ("Nebius", lambda: model(env)), ("Hermes", lambda: hermes(env)),
             ("slušanje", lambda: hearing(env)), ("glazba", lambda: music(env)), ("dodaci", lambda: extras(env)), ("baterija", battery)]
    for name, ask in parts:
        try:
            got = ask()
        except Exception as exc:  # noqa: BLE001 - one part that breaks must not hide the others
            words = str(exc).strip() if not hasattr(exc, "request") else ""      # a web error's text may carry the bot token
            got = BAD, f"{name}: {type(exc).__name__}" + (f": {words.splitlines()[0][:200]}" if words else "")
        if got:
            out.append(got)
            print(f"{got[0]} {got[1]}", flush=True)
    for got in laptops(con):
        out.append(got)
        print(f"{got[0]} {got[1]}", flush=True)
    return out
