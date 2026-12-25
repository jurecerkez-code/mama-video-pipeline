#!/usr/bin/env python3
"""One real recording through Hermes with the code of THIS folder, next to the running pipeline and without touching it.

Its own Hermes profile (mama-test), its own data folder, no database, no mail and no Telegram. tools/try_hermes.cmd
fetches the code into a folder of its own and starts this. The result, with everything Hermes wrote, lands in
<golden>/hermes-test/<time>/: video.mp4, izvjestaj.txt and, under jobs/TEST, decision.json, config.json and the logs.

It leaves no big files: the copies of the clips and everything the render makes go when the test ends, also when it
fails. A window closed in the middle cannot clean up after itself, so the next start deletes what such a test left.

    python tools/try_hermes.py [folder with clips] [folder for the result]
"""
import datetime as dt
import json
import os
import re
import shutil
import subprocess
import sys
import time
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HOME_REPO = Path(os.environ.get("MAMA_REPO") or Path.home() / "mama-video-pipeline")
GOLDEN = Path.home() / "golden"


BIG = (".mp4", ".mov", ".mkv", ".wav", ".f32", ".part", ".mp3")


def clean(out: Path) -> None:
    """Every sound and video file under jobs/ goes; video.mp4, the report, the decision, pictures and logs stay."""
    for p in (out / "jobs").rglob("*"):
        if p.is_file() and p.suffix.lower() in BIG:
            try:
                p.unlink()
            except OSError as exc:
                print(f"ostaje {p.name}: {exc}")


def clean_old(base: Path) -> None:
    """Tests from before: one that finished keeps its small files, one that was interrupted goes whole."""
    for old in base.iterdir():
        if not (old.is_dir() and re.fullmatch(r"\d{4}-\d\d-\d\d_\d\d-\d\d-\d\d", old.name) and (old / "izvjestaj.txt").is_file()):
            continue        # not one of ours: never touch it
        if "GOTOVO" in (old / "izvjestaj.txt").read_text(encoding="utf-8", errors="replace"):
            clean(old)
        else:
            shutil.rmtree(old, ignore_errors=True)
            print(f"obrisan prekinuti test {old.name}")


def python_of(repo: Path) -> str:
    """The editor's Python of the normal installation; this folder has none of its own."""
    for venv in ("server/editor/.venv", "server/.venv"):
        for exe in ("Scripts/python.exe", "bin/python"):
            if (repo / venv / exe).exists():
                return str(repo / venv / exe)
    return sys.executable


def settings(out: Path) -> None:
    """Everything that could reach the outside world or the real queue is switched off before the code is loaded."""
    os.environ.update({"MAMA_HERMES_PROFILE": "mama-test", "DATA_DIR": str(out), "PIPELINE_MODE": "shadow",
                       # real words, not empty ones: Windows drops an empty variable for the programs started from
                       # here, and they would read the true address from the .env
                       "MAIL_MOM": "nobody@example.invalid", "MAIL_JURE": "nobody@example.invalid",
                       "SMTP_HOST": "mail.invalid", "SMTP_USER": "off", "SMTP_APP_PASSWORD": "off",
                       "TELEGRAM_BOT_TOKEN": "off", "TELEGRAM_CHAT_ID": "off"})
    os.environ.setdefault("MAMA_EDITOR_PY", python_of(HOME_REPO))
    os.environ.pop("PYTHONPATH", None)


def prepare_tools(say) -> None:
    py = os.environ["MAMA_EDITOR_PY"]
    for name, cmd in (
            ("paketi", [py, "-m", "pip", "install", "-q", "nodejs-wheel==24.19.0", "pyclipper", "shapely", "six", "pyyaml"]),
            ("čitač teksta", [py, "-m", "pip", "install", "-q", "--no-deps", "-r", str(ROOT / "server/editor/requirements-nodeps.txt")]),
            ("grafike", [py, str(ROOT / "server/graphics/gfx.py"), "install"]),
            ("titlovi točno na glasu", [py, str(ROOT / "server/editor/word_times.py"), "fetch"]),
            ("Hermes profil mama-test", [sys.executable, str(ROOT / "tools/profile.py")])):
        ok = subprocess.run(cmd, cwd=ROOT).returncode == 0
        say(f"{name}: {'ok' if ok else 'NIJE USPJELO'}")
        if not ok and "Hermes" in name:
            raise RuntimeError("Hermes profil nije instaliran")


def run(clips: Path, out: Path, say) -> bool:
    sys.path.insert(0, str(ROOT / "server"))
    from pipeline import config, gate, stages
    job = out / "jobs" / "TEST"
    (job / "package").mkdir(parents=True)
    (job / "work").mkdir()
    names = sorted(p.name for p in clips.iterdir() if p.suffix.lower() in (".mp4", ".mov"))
    if not names:
        raise RuntimeError(f"nema snimki u {clips}")
    for n in names:
        shutil.copy2(clips / n, job / "package" / n)
    (job / "package/manifest.json").write_text(json.dumps(
        {"kind": "single", "mode": "shadow", "clips": [{"name": n} for n in names], "scripts": []}), encoding="utf-8")

    def stage(name: str) -> None:
        t = time.time()
        getattr(stages, name)(job)
        say(f"{name}: {time.time() - t:.0f} s")

    def verdict() -> list[str]:
        read = lambda n: json.loads((job / n).read_text(encoding="utf-8"))
        return gate.check(job, read("config.json"), read("decision.json"), {**config.load(), "scripts": []})

    for name in ("prepare", "analyze", "candidates", "hermes"):
        stage(name)
    if json.loads((job / "decision.json").read_text(encoding="utf-8")).get("hold"):
        say("Hermes je zaustavio posao, razlog je u decision.json")
        return False
    stage("render")
    reasons = verdict()
    if reasons:     # the same single repair a real job gets
        say("provjera traži popravak: " + "; ".join(reasons))
        stages.write_task(job, "\n".join(reasons))
        stage("hermes")
        stage("render")
        reasons = verdict()
    say("provjera: " + ("prošla" if not reasons else "; ".join(reasons)))
    shutil.copy2(job / "out.mp4", out / "video.mp4")
    return not reasons


def main() -> int:
    clips = Path(sys.argv[1]) if len(sys.argv) > 1 else GOLDEN / "1" / "clips"
    base = Path(sys.argv[2]) if len(sys.argv) > 2 else GOLDEN / "hermes-test"
    base.mkdir(parents=True, exist_ok=True)
    sys.path.insert(0, str(ROOT / "server"))
    from pipeline.lock import WorkerLock
    lock = WorkerLock(base)
    if not lock.take():
        print("Jedan test već radi. Pričekaj da završi ili zatvori njegov prozor.")
        return 1
    clean_old(base)
    out = base / f"{dt.datetime.now():%Y-%m-%d_%H-%M-%S}"
    out.mkdir()

    def say(line: str) -> None:
        print(line, flush=True)
        with open(out / "izvjestaj.txt", "a", encoding="utf-8") as f:
            f.write(f"{dt.datetime.now():%H:%M:%S} {line}\n")

    settings(out)
    say(f"snimke: {clips}")
    try:
        prepare_tools(say)
        ok = run(clips, out, say)
    except Exception:  # noqa: BLE001 - the report must say what happened, whatever it was
        say("STALO:\n" + traceback.format_exc())
        ok = False
    finally:
        clean(out)
    say("GOTOVO" if ok else "GOTOVO, ali pogledaj razloge iznad")
    print(f"\nRezultat: {out}")
    return 0 if ok else 1


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
