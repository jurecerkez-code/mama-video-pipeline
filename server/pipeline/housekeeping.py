"""The server cleans and watches itself (decision D20, Block 3.5).

Every night (`night`, called by `mamactl maintenance --apply`, timer `mama-maintenance.timer`): what belongs to a video goes by the
table in retention.py; then old self tests, Hermes' logs and sessions older than LOG_DAYS (30); the newest release of mom's program
is taken from GitHub; and Jure is told about a laptop that has not reported for a week. Below GUARD_PCT (15 %) of free disk everything
that may go within a week goes now; below MIN_FREE_GB (5 GB) the inbox refuses new uploads with 507 and the app keeps the clips.

Every week (`mamactl health --send`, timer `mama-health.timer`): one message with free disk, disk health, battery, what waits for
him, and the versions of the app and the server, and beside it a mail with the small files a new server would need (backup).
"""
from __future__ import annotations

import datetime as dt
import os
import platform
import re
import shutil
import subprocess
from pathlib import Path


LAYER_DAYS = 7
LOG_DAYS = 30
GUARD_PCT = 15.0
MIN_FREE_GB = 5.0
FINISHED = ("done", "checked", "held", "failed")
LAYER_FILES = ("work/native.mkv", "work/zoomed.mkv", "work/voice_raw.wav", "work/voice.wav", "work/music.wav")
LAYER_GLOBS = ("work/p2*", "asm/*.mov", "work/*.part", "work/gfx/*.mov", "work/gfx/*.part")


def _parse(ts: str | None) -> dt.datetime | None:
    try:
        t = dt.datetime.fromisoformat(ts or "")
    except ValueError:
        return None
    return t if t.tzinfo else t.replace(tzinfo=dt.timezone.utc)


def layer_files(job: Path) -> list[Path]:
    out = [job / rel for rel in LAYER_FILES if (job / rel).is_file()]
    for pattern in LAYER_GLOBS:
        out += [p for p in job.glob(pattern) if p.is_file()]
    for sub in job.glob("retry_*"):   # retried stages keep their own copies of the same layers
        if sub.is_dir():
            out += layer_files(sub) + [p for p in (sub / "src.mp4", sub / "src.part.mp4", sub / "src_ext.mp4") if p.is_file()]
    return sorted(set(out))


def drop_layers(job: Path) -> int:
    """A job that stopped or failed gives back its render layers at once (2 to 3 GB): a retry renders from the start
    anyway. Her clips, the joined recording, the decision and the logs stay, they are needed to go on. Bytes freed."""
    freed = 0
    for p in layer_files(job):
        if p.parent.name == "asm":
            continue        # the assembled source: a retry from the render reads it
        try:
            n = p.stat().st_size
            p.unlink()
        except OSError:
            continue        # still open or not ours: the nightly maintenance takes it
        freed += n
    return freed


def clean_layers(data: Path, con, days: float = LAYER_DAYS, apply: bool = False,
                 now: dt.datetime | None = None, states=FINISHED) -> list[dict]:
    """[{job, files, bytes}] for every finished job older than `days` that still has render layers."""
    now = now or dt.datetime.now(dt.timezone.utc)
    marks = ",".join("?" * len(states))
    out = []
    for r in con.execute(f"SELECT id, updated_at FROM jobs WHERE state IN ({marks}) ORDER BY updated_at", states):
        t = _parse(r["updated_at"])
        if t is None or now - t < dt.timedelta(days=days):
            continue
        job = data / "jobs" / r["id"]
        files = layer_files(job) if job.is_dir() else []
        if not files:
            continue
        size = sum(p.stat().st_size for p in files)
        if apply:
            for p in files:
                p.unlink(missing_ok=True)
        out.append({"job": r["id"], "files": [str(p.relative_to(job)) for p in files], "bytes": size})
    return out


def clean_sessions(apply: bool = False) -> str:
    """Hermes keeps every session of the profile `mama`, with the frames it looked at; older than LOG_DAYS they go. Its line back."""
    exe = os.environ.get("MAMA_HERMES") or shutil.which("hermes")
    if not exe or not apply:
        return ""
    base = [exe, "-p", os.environ.get("MAMA_HERMES_PROFILE") or "mama", "sessions"]
    out = _run([*base, "prune", "--older-than", str(LOG_DAYS), "--yes"], timeout=600)
    _run([*base, "optimize"], timeout=600)
    return out.splitlines()[-1].strip() if out else ""


def clean_logs(roots: list[Path], days: int = LOG_DAYS, apply: bool = False) -> list[Path]:
    """`*.log` files (and rotated ones) under these roots older than `days`."""
    cutoff = dt.datetime.now().timestamp() - days * 86400
    old = []
    for root in roots:
        if not root.is_dir():
            continue
        for p in root.rglob("*.log*"):
            try:
                if p.is_file() and p.stat().st_mtime < cutoff:
                    old.append(p)
            except OSError:
                continue
    if apply:
        for p in old:
            p.unlink(missing_ok=True)
    return old


def clean_selftests(data: Path, con, apply: bool = False) -> list[str]:
    """The weekly self test leaves a whole job each time. The newest finished one stays to look at, the rest go."""
    import json
    from .stages import ACTIVE, SELFTEST
    rows = con.execute("SELECT j.id, j.state FROM jobs j JOIN packages p ON p.id=j.package_id WHERE p.device=? "
                       "ORDER BY j.created_at DESC, j.id DESC", (SELFTEST,)).fetchall()
    gone = []
    for r in [r for r in rows if r["state"] not in ACTIVE][1:]:
        job = data / "jobs" / r["id"]
        try:  # the folder itself must say that it is a self test; the queue alone never deletes a whole job
            ours = json.loads((job / "package" / "manifest.json").read_text(encoding="utf-8")).get("device") == SELFTEST
        except (OSError, ValueError):
            ours = False
        if not ours:
            continue
        gone.append(r["id"])
        if apply:
            from . import retention
            retention.remove(data, con, r["id"])
    return gone


def is_selftest(job: Path) -> bool:
    import json
    from .stages import SELFTEST
    try:
        return json.loads((job / "package" / "manifest.json").read_text(encoding="utf-8")).get("device") == SELFTEST
    except (OSError, ValueError):
        return False


def skill_state(root: Path, homes: list[Path] | None = None) -> str:
    """Does the installed Hermes skill match the repo? It drifted once (BUILD_LOG 14 Dec 2026)."""
    ours = root / "skills" / "mama-video-auto" / "SKILL.md"
    rel = Path("profiles") / "mama" / "skills" / "mama-video-auto" / "SKILL.md"
    local = os.environ.get("LOCALAPPDATA")
    homes = homes or [Path.home() / ".hermes"] + ([Path(local) / "hermes"] if local else [])
    for h in homes:
        try:
            installed = (h / rel).read_text(encoding="utf-8")
        except OSError:
            continue
        same = installed.replace("\r\n", "\n") == ours.read_text(encoding="utf-8").replace("\r\n", "\n")
        return "isti kao u repou" if same else "RAZLIKUJE SE od repoa, pokreni tools/profile.py"
    return ""


def hermes_log_roots() -> list[Path]:
    """Where Hermes keeps its logs."""
    roots = []
    for home in (Path.home(),):
        roots += [home / ".hermes" / "logs", home / ".hermes" / "profiles" / "mama" / "logs"]
    return roots


def disk(data: Path) -> dict:
    target = data if data.exists() else data.parent
    u = shutil.disk_usage(target)
    return {"free_gb": round(u.free / 1e9, 1), "total_gb": round(u.total / 1e9, 1),
            "free_pct": round(100 * u.free / u.total, 1) if u.total else 0.0}


def min_free_gb(env: dict) -> float:
    try:
        return float(env.get("MAMA_MIN_FREE_GB") or MIN_FREE_GB)
    except ValueError:
        return MIN_FREE_GB


def guard(data: Path, con, env: dict, apply: bool = False) -> dict:
    """Below GUARD_PCT free: clean every finished job's layers now, and when that is not enough the clips of finished videos,
    which her laptop still has. Returns the disk state and what it did."""
    from . import retention
    pct = float(env.get("MAMA_GUARD_PCT") or GUARD_PCT)
    state = disk(data)
    state["guard_pct"] = pct
    state["cleaned"] = []
    if state["free_pct"] < pct:
        state["cleaned"] = clean_layers(data, con, days=0, apply=apply)
        if disk(data)["free_pct"] < pct:
            archive = Path(env["ARCHIVE_DIR"]) if env.get("ARCHIVE_DIR") else None
            state["cleaned"] += [r for r in retention.run(data, con, days=0, apply=apply, archive=archive) if r["files"]]
        state["after"] = disk(data) if apply else state
    return state


def night(data: Path, con, env: dict, apply: bool = False, now: dt.datetime | None = None, days: float | None = None) -> list[str]:
    """Everything the server does at night, line by line. Each part stands alone: GitHub that does not answer or a file that
    cannot be deleted never keeps the rest from happening. Without apply nothing changes and nobody is told."""
    from . import clients, db, notify, retention
    out: list[str] = []

    def tell(text: str) -> bool:
        out.append(text)
        return apply and notify.tell(data, env, text)

    def part(name: str, do) -> None:
        try:
            do()
        except Exception as exc:  # noqa: BLE001 - the next part still runs, and Jure hears which one did not
            tell(f"mama-pipeline: noćno čišćenje, dio \"{name}\" nije uspio: {type(exc).__name__}: {exc}")

    def laptops():
        for d in clients.silent(con, now=now):
            tell(f"mama-pipeline: laptop {d['name']} se nije javio {d['days']} dana ({'zadnje ' + db.local(d['reported_at']) if d['reported_at'] else 'nikad'})")

    def program():
        if apply:
            try:
                info = clients.sync(data, env.get("GITHUB_TOKEN") or None)
            except OSError as exc:          # GitHub does not answer tonight: tomorrow it will
                out.append(f"GitHub ne odgovara, nova verzija programa sutra: {type(exc).__name__}")
                return
            if info:
                out.append(f"nova verzija maminog programa: {info['version']}")

    def archived():
        if disk_ := (Path(env["ARCHIVE_DIR"]) if env.get("ARCHIVE_DIR") else None):
            new = archive(data, disk_, apply=apply)
            out.append(f"arhiva: {len(new)} {'kopirano' if apply else 'za kopirati'}")

    def stopped():
        if stuck := retention.stuck_to_warn(data, con, now):
            if tell(f"mama-pipeline: zaustavljeni poslovi čekaju više od {retention.STUCK_DAYS - retention.WARN_DAYS} dana: {', '.join(stuck)}. "
                    f"Za {retention.WARN_DAYS} dana ih brišem. Ako ih trebaš: mamactl show POSAO, pa mamactl retry POSAO"):
                retention.mark_warned(data, stuck, now)       # the clock to deleting starts only when Jure was really told

    def videos():
        rows = retention.run(data, con, days=days or retention.DAYS, apply=apply, now=now, archive=Path(env["ARCHIVE_DIR"]) if env.get("ARCHIVE_DIR") else None)
        out.extend(f"{r['job']}: " + (f"{', '.join(r['what'])}, {r['bytes'] / 1e9:.2f} GB" if r["files"] else "ostaje") + "".join(f"; {p}" for p in r["problems"]) for r in rows)
        total = sum(r["bytes"] for r in rows) / 1e9
        out.append(f"obrisano {total:.2f} GB" if apply else f"probno: obrisalo bi se {total:.2f} GB; ništa nije obrisano, pokreni s --apply")

    def rest():
        for what, n in (("prekinuta slanja", len(retention.clean_uploads(data, con, apply=apply, now=now))),
                        ("stari samotestovi", len(clean_selftests(data, con, apply=apply))),
                        ("stari Hermesovi zapisi", len(clean_logs(hermes_log_roots(), apply=apply)))):
            if n:
                out.append(f"{what}: {n} {'obrisano' if apply else 'za obrisati'}")
        if line := clean_sessions(apply=apply):
            out.append(f"Hermesove sesije: {line}")

    def room():
        g = guard(data, con, env, apply=apply)
        out.append(f"disk: {g['free_gb']} GB slobodno ({g['free_pct']} %)")
        if g["free_pct"] < g["guard_pct"]:
            tell(f"mama-pipeline: disk skoro pun ({g['free_pct']} % slobodno); oslobođeno {sum(r['bytes'] for r in g['cleaned']) / 1e9:.2f} GB")

    def ears():
        if line := second_model(apply):
            out.append(line)

    # The archive before the videos: a done job loses its clips only after its video is on the archive disk.
    for name, do in (("laptopi", laptops), ("program", program), ("arhiva", archived), ("zaustavljeni", stopped), ("videi", videos),
                     ("ostalo", rest), ("disk", room), ("model za titlove", ears)):
        part(name, do)
    return out


def _run(cmd: list[str], timeout: int = 20) -> str:
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return ""


def battery() -> str:
    """Capacity, charge and status from /sys (Linux laptops); empty elsewhere."""
    for b in sorted(Path("/sys/class/power_supply").glob("BAT*")):
        def read(name):
            try:
                return (b / name).read_text(encoding="utf-8").strip()
            except OSError:
                return ""
        full, design = read("energy_full") or read("charge_full"), read("energy_full_design") or read("charge_full_design")
        health = f", zdravlje {100 * int(full) // int(design)} %" if full.isdigit() and design.isdigit() and int(design) else ""
        stop = read("charge_control_end_threshold")
        limit = f", puni do {stop} %" if stop else ", bez ograničenja punjenja"
        return f"{read('capacity')} % ({read('status')}){health}{limit}"
    return ""


def smart(data: Path | None = None) -> str:
    """The disks' own opinion of themselves, one short part for each. Only root may ask them, so mama-health.service writes the
    answer of smartctl to DATA_DIR/disk.txt first (server/deploy/install.sh, mama-disk)."""
    try:
        text = (data / "disk.txt").read_text(encoding="utf-8", errors="replace") if data else ""
    except OSError:
        return ""
    out = []
    for part in re.split(r"(?m)^(?=/dev/)", text):
        said = re.search(r"(?:overall-health[^:\n]*|SMART Health Status): *(\w+)", part)
        if not said:
            continue        # a card reader or a USB stick has no opinion
        line = part.split()[0] + (" zdrav" if said[1] in ("PASSED", "OK") else f" NIJE DOBAR ({said[1]}), vrijeme je za novi disk")
        if (n := re.search(r"Reallocated_Sector_Ct.*?(\d+) *$", part, re.M)) and int(n[1]):
            line += f", zamijenjenih sektora {n[1]}"
        if n := re.search(r"Percentage Used: *(\d+)%", part):
            line += f", istrošen {n[1]} %"
        out.append(line)
    return "; ".join(out)


ROOT = Path(__file__).resolve().parents[2]
# One remedy for whatever is missing: what sets a computer up also repairs it, and does it again as often as one likes.
REPAIR = "dvoklik na tools\\update_laptop.cmd" if os.name == "nt" else f"pokreni: bash {ROOT}/server/deploy/setup.sh"


def second_model(apply: bool) -> str:
    """The model that hears when she says each word (E43) is 1.3 GB from somebody else's server. When it did not come with the update,
    or a power cut left half of it, it is fetched in the night, until it is there. A folder set by hand is left alone."""
    from . import stages
    if os.environ.get("MAMA_ALIGN_MODEL"):
        return ""
    cmd = [stages.editor_python(), str(ROOT / "server" / "editor" / "word_times.py")]
    if "ok" in _run([*cmd, "check"], timeout=300):
        return ""
    if apply:
        _run([*cmd, "fetch"], timeout=2 * 3600)
        if "ok" in _run([*cmd, "check"], timeout=300):
            return "model za titlove: stigao"
    return "model za titlove: nema ga ili je oštećen" + (", probam opet sutra" if apply else "")


def extras_state(env: dict) -> str:
    """The helpers that switch themselves off quietly when something is missing (E21, E22, E43): say so once a week."""
    from . import stages
    off = []
    if (env.get("MAMA_GRAPHICS") or "1") != "0":
        gfx = ROOT / "server" / "graphics" / "gfx.py"
        if "graphics: ok" not in _run([stages.editor_python(), str(gfx), "doctor"], timeout=120):
            off.append("grafike")
    if (env.get("MAMA_MIRROR") or "1") != "0":
        if "ok" not in _run([stages.editor_python(), "-c", "from rapidocr_onnxruntime import RapidOCR; print('ok')"], timeout=60):
            off.append("provjera zrcalne slike")
    if "ok" not in _run([stages.editor_python(), str(ROOT / "server" / "editor" / "word_times.py"), "check"], timeout=120):
        off.append("titlovi točno na glasu")
    return f"NE RADE: {', '.join(off)}. Videi dotad idu bez toga; {REPAIR}" if off else "grafike, provjera zrcalne slike i titlovi točno na glasu rade"


SMALL = ("corrections.jsonl", "known_words.txt", "cameras.json", "mode")       # what the server learned; everything else can be made again


def backup(data: Path, dest: Path) -> Path:
    """The small files a new server needs so that mom's laptop and everything learned go on as if nothing happened: the queue
    (it knows her laptop's token) and the notebooks. A zip of a few hundred kB; `mamactl restore` reads it."""
    import sqlite3
    import tempfile
    import zipfile
    with tempfile.TemporaryDirectory() as tmp:
        copy = Path(tmp) / "queue.sqlite"
        a, b = sqlite3.connect(data / "queue.sqlite"), sqlite3.connect(copy)
        a.backup(b)                     # whole also while the worker writes into it
        for t in ("review_codes", "review_sessions", "invites"):
            b.execute(f"DELETE FROM {t}")
        b.commit(), b.close(), a.close()
        with zipfile.ZipFile(dest, "w", zipfile.ZIP_DEFLATED) as z:
            z.write(copy, "queue.sqlite")
            for name in SMALL:
                if (data / name).is_file():
                    z.write(data / name, name)
    return dest


def restore(data: Path, src: Path) -> list[str]:
    """On a new, empty server. Refuses when this one already has videos of its own. The queue goes into the file that is there, not over
    it: the inbox and the worker keep the one they opened, and the first video after a restore waited for ever (25 Dec 2026)."""
    import sqlite3
    import zipfile
    from . import db
    con = db.connect(data)
    if con.execute("SELECT COUNT(*) FROM jobs").fetchone()[0]:
        raise RuntimeError("ovaj server već ima svoje videe; kopija se vraća samo na prazan server")
    with zipfile.ZipFile(src) as z:
        names = [n for n in z.namelist() if n in ("queue.sqlite", *SMALL)]
        if "queue.sqlite" not in names:
            raise RuntimeError("to nije kopija servera")
        for n in names:
            tmp = data / f".{n}.new"
            tmp.write_bytes(z.read(n))
            if n != "queue.sqlite":
                os.replace(tmp, data / n)
                continue
            old = sqlite3.connect(tmp)
            old.backup(con)
            old.close(), tmp.unlink()
    con.close()
    con = db.connect(data)              # the videos themselves stayed on the old disk: their lines would lead nowhere
    con.execute("DELETE FROM jobs"), con.execute("DELETE FROM packages"), con.execute("DELETE FROM stage_runs")
    con.commit()
    return names


def services() -> str:
    """Services of ours that systemd calls failed; empty when all is well or there is no systemd."""
    return ", ".join(line.split()[0] for line in _run(["systemctl", "--failed", "--no-legend", "--plain", "list-units", "mama-*"]).splitlines() if line.strip())


def key_expiry() -> str:
    """Tailscale ends a machine's key after 180 days unless "Disable key expiry" was clicked: then nobody reaches the server."""
    import json
    try:
        when = json.loads(_run(["tailscale", "status", "--json"]) or "{}")["Self"].get("KeyExpiry") or ""
    except (ValueError, KeyError, TypeError):
        return ""
    return f"UPOZORENJE: Tailscale ključ servera istječe {when[:10]}. U konzoli za server klikni Disable key expiry" if when else ""


def health_text(data: Path, con, root: Path) -> str:
    d = disk(data)
    states = {r["state"]: r["n"] for r in con.execute("SELECT state, COUNT(*) AS n FROM jobs GROUP BY state")}
    from . import clients, db
    from .notify import WORDS
    pub = clients.latest(data)
    version = _run(["git", "-C", str(root), "describe", "--tags", "--always"]) or "?"
    lines = [
        f"mama-pipeline tjedni izvještaj ({platform.node()})",
        f"disk: {d['free_gb']} GB slobodno od {d['total_gb']} GB ({d['free_pct']} %)",
        f"poslovi: " + (", ".join(f"{WORDS.get(k, k)} {v}" for k, v in sorted(states.items())) or "nijedan"),
        f"server: {version}; aplikacija objavljena: {pub['version'] if pub else 'nijedna'}",
    ]
    for dev in clients.devices(con):
        if dev.get("reported_at"):
            lines.append(f"{dev['name']}: verzija {dev.get('client_version')}, čeka {dev.get('pending')}, slobodno {dev.get('free_gb')} GB, "
                         f"njezine snimke {dev.get('raw_gb') or 0} GB, javio se {db.local(dev['reported_at'])}")
            lines += [f"  ne može poslati: {x}" for x in dev.get("problems") or []]
    if s := skill_state(root.parent if root.name == "server" else root):
        lines.append(f"Hermesov skill: {s}")
    from . import config
    lines.append(f"dodaci: {extras_state(config.load())}")
    from . import corrections
    if todo := corrections.load(data, "open"):
        lines.append(f"otvoreni ispravci: {len(todo)}")
        lines += ["  " + corrections.line(c) for c in todo[-5:]]
        lines.append('  Reci Hermesu: "predloži jedno pravilo iz ispravaka"')
    if b := battery():
        lines.append(f"baterija: {b}")
    if s := smart(data):
        lines.append(f"zdravlje diska: {s}")
    waiting = con.execute("SELECT id, state, hold_reason FROM jobs WHERE state IN ('held','failed','checked') ORDER BY updated_at DESC").fetchall()
    if waiting:
        lines.append(f"čekaju tebe ({len(waiting)}):")
        lines += [f"  {r['id']} {r['state']}: {(r['hold_reason'] or '')[:140]}" for r in waiting[:5]]
    if s := services():
        lines.append(f"UPOZORENJE: servisi koji ne rade: {s}")
    if s := key_expiry():
        lines.append(s)
    return "\n".join(lines)


def archive(data: Path, target: Path, apply: bool = False) -> list[str]:
    """Copy every final video and the versions folder to the archive disk (D20). Only when the disk carries the
    marker file `.mama-archive`, so an unplugged disk never fills the folder it was mounted on. Returns what
    is new there; existing copies are left as they are."""
    if not (target / ".mama-archive").exists():
        raise FileNotFoundError(f"{target} has no .mama-archive marker (disk not plugged in or not prepared)")
    new = []
    for job in sorted((data / "jobs").glob("*")):
        if is_selftest(job):
            continue
        files = [p for p in (job / "versions").rglob("*") if p.is_file()] or [p for p in job.glob("out*.mp4") if p.is_file()]
        for src in files:
            dest = target / "videi" / job.name / src.relative_to(job)
            if dest.exists() and dest.stat().st_size == src.stat().st_size:
                continue
            new.append(dest.relative_to(target).as_posix())
            if apply:
                dest.parent.mkdir(parents=True, exist_ok=True)
                tmp = dest.with_name(dest.name + ".part")
                shutil.copy2(src, tmp)
                os.replace(tmp, dest)
    return new
