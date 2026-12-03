"""Stages that turn a received package into a ready job folder (Block 3.1).

prepare -> analyze -> candidates hand the job to Hermes, which writes decision.json and config.json.
Everything runs inside the job folder; the editor is called as a command line tool (never imported).
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

from . import config, db

ROOT = Path(__file__).resolve().parents[2]
EDITOR = ROOT / "server" / "editor" / "mama_video.py"


def editor_python() -> str:
    """The editor venv (numpy, scipy, pillow, faster-whisper); falls back to this interpreter."""
    override = os.environ.get("MAMA_EDITOR_PY")
    if override:
        return override
    for p in (ROOT / "server" / "editor" / ".venv" / "Scripts" / "python.exe",
              ROOT / "server" / "editor" / ".venv" / "bin" / "python"):
        if p.exists():
            return str(p)
    return sys.executable


def clean_env() -> dict:
    """Child processes must not inherit this laptop's Hermes site-packages (they shadow numpy, PIL)."""
    e = dict(os.environ)
    e.pop("PYTHONPATH", None)
    for key in ("WHISPER_MODEL", "WHISPER_THREADS", "WHISPER_GLOSSARY", "MAMA_RENDER_PRESET", "MAMA_BATCH_FRAMES"):
        value = config.load().get(key)
        if value:
            e[key] = value
    return e


def run_editor(job: Path, *args: str, log: Path | None = None, timeout: int = 1800) -> str:
    cmd = [editor_python(), str(EDITOR), *args]
    line = "$ " + " ".join(cmd) + "\n"
    print(line, flush=True)
    r = subprocess.run(cmd, cwd=job, capture_output=True, text=True, timeout=timeout, env=clean_env())
    out = line + (r.stdout or "") + (r.stderr or "")
    if log:
        with open(log, "a", encoding="utf-8") as f:
            f.write(out)
    if r.returncode != 0:
        raise RuntimeError(f"editor {args[0]} failed ({r.returncode})\n" + out[-2000:])
    return out


def manifest_of(job: Path) -> dict:
    return json.loads((job / "package" / "manifest.json").read_text(encoding="utf-8"))


def mamactl_cmd() -> str:
    """The exact command Hermes must use to submit or hold; task.md is the only source of paths."""
    return os.environ.get("MAMA_MAMACTL") or f"{sys.executable} {ROOT / 'server' / 'mamactl.py'}"


def write_task(job: Path, reasons: str | None = None) -> Path:
    """task.md: the source of truth Hermes reads. Paths are absolute so the profile never guesses."""
    m = manifest_of(job)
    lines = [
        f"# Job {job.name}",
        "",
        f"mode: {m.get('mode', 'shadow')}",
        f"editor: {EDITOR}",
        f"editor_python: {editor_python()}",
        f"mamactl: {mamactl_cmd()}",
        f"job_dir: {job}",
        f"kind: {m.get('kind', 'single')}",
    ]
    if m.get("name"):
        lines.append(f"name: {m['name']}")
    lines.append(f"parts: {m.get('parts', 1)}")
    if m.get("scripts_combined"):
        lines.append("scripts_combined: true")
    lines += ["", "## Scripts (mom's own words)", ""]
    scripts = m.get("scripts") or []
    if len(scripts) <= 1:
        lines += ["script:", scripts[0] if scripts else "(none)"]
    else:
        for i, s in enumerate(scripts, 1):
            lines += [f"script_{i}:", s or "(none)"]
    pril = job / "package" / "prilozi"
    if pril.is_dir():
        files = sorted(p.name for p in pril.iterdir() if p.suffix.lower() in (".txt", ".docx", ".doc"))
        if files:
            lines += ["", "## Attachments in package/prilozi (treat the text like her script)", ""]
            lines += [f"- package/prilozi/{f}" for f in files]
    if reasons:
        lines += ["", "## Gate reasons (second chance, fix exactly these)", "", reasons]
    lines += ["", "## Files", "",
              "- work/tr.json: transcript, words with s, e and p",
              "- work/regions.json: speech regions and pauses",
              "- work/sheet_start.png, work/sheet_end.png: 5 fps contact sheets",
              "- work/candidates.png: face crops labelled with source seconds",
              "", f"Submit only with: mamactl submit {job.name}", ""]
    p = job / "task.md"
    p.write_text("\n".join(lines), encoding="utf-8")
    return p


def docx_text(path: Path) -> str:
    """The text of a .docx without python-docx: it is a zip and the prose is in word/document.xml."""
    import re
    import zipfile
    with zipfile.ZipFile(path) as z:
        xml = z.read("word/document.xml").decode("utf-8", "ignore")
    xml = re.sub(r"</w:p>", "\n", xml)
    return re.sub(r"<[^>]+>", "", xml).strip()


def attachments_text(pkg: Path) -> list[str]:
    """Mom's Word files as plain text next to the originals; the skill reads package/prilozi/*.txt."""
    pril = pkg / "prilozi"
    out: list[str] = []
    if not pril.is_dir():
        return out
    for d in list(pril.glob("*.docx")) + list(pril.glob("*.DOCX")):
        txt = pril / (d.stem + ".txt")
        if not txt.exists():
            txt.write_text(docx_text(d), encoding="utf-8")
    for t in list(pril.glob("*.txt")):
        out.append(t.read_text(encoding="utf-8", errors="ignore"))
    return out


def prepare(job: Path, con=None) -> None:
    """Join the clips into src.mp4 and write task.md."""
    m = manifest_of(job)
    pkg = job / "package"
    clips = [pkg / c["name"] for c in m.get("clips", [])]
    missing = [c.name for c in clips if not c.exists()]
    if missing:
        raise RuntimeError("package is missing clips: " + ", ".join(missing))
    if not clips:
        raise RuntimeError("manifest has no clips")
    (job / "work").mkdir(exist_ok=True)
    attachments_text(pkg)
    run_editor(job, "join", str(job / "src.mp4"), *[str(c) for c in clips], log=job / "work" / "stage.log")
    write_task(job)
    if con is not None:
        db.set_state(con, job.name, "prepared")


def analyze(job: Path, con=None) -> None:
    run_editor(job, "analyze", "src.mp4", log=job / "work" / "stage.log", timeout=7200)
    if con is not None:
        db.set_state(con, job.name, "analyzed")


def candidates(job: Path, con=None) -> None:
    """A provisional config (whole source) so the editor can crop faces before Hermes decides."""
    cfg_path = job / "config.json"
    if not cfg_path.exists():
        reg = json.loads((job / "work" / "regions.json").read_text())
        cfg_path.write_text(json.dumps({"src": "src.mp4", "start": 0, "end": reg["duration"],
                                        "fixes": [], "keep_pauses": [], "card_from_word": "",
                                        "provisional": True},
                                       indent=1, ensure_ascii=False), encoding="utf-8")
    run_editor(job, "candidates", "config.json", log=job / "work" / "stage.log", timeout=3600)
    if con is not None:
        db.set_state(con, job.name, "candidates")


def hermes(job: Path, con=None, timeout: int = 3600, max_turns: int = 120, budget: int = 2700) -> None:
    """Hand the job to a fresh Hermes profile mama session; it writes decision.json and config.json.

    One job, one session: a new `hermes chat --oneshot` process per job, never --continue or
    --resume, so tool limits and context belong to this video only.
    """
    exe = os.environ.get("MAMA_HERMES") or "hermes"
    task = job / "task.md"
    if not task.exists():
        write_task(job)
    cmd = [exe, "chat", "-p", "mama", "--oneshot", "-Q", "--query-file", str(task),
           "--max-turns", str(max_turns), "--run-budget", str(budget)]
    print("$ " + " ".join(cmd), flush=True)
    with open(job / "work" / "hermes.log", "a", encoding="utf-8") as log:
        log.write(f"=== job {job.name} ===\n")
        r = subprocess.run(cmd, cwd=job, stdout=log, stderr=subprocess.STDOUT, timeout=timeout)
        fallback = config.load().get("LLM_FALLBACK_MODEL")
        if r.returncode != 0 and fallback and not (job / "decision.json").exists():
            # Retry this same job as a new session with an independent model when the primary fails.
            # It is one job's retry, never another job's context: a wholly new process and budget.
            log.write(f"\n=== FALLBACK {fallback}: first exit {r.returncode} ===\n")
            r = subprocess.run(cmd + ["-m", fallback], cwd=job, stdout=log, stderr=subprocess.STDOUT, timeout=timeout)
    if r.returncode != 0:
        raise RuntimeError(f"hermes exited {r.returncode}, see work/hermes.log")
    if not (job / "config.json").exists():
        raise RuntimeError("hermes wrote no config.json")
    if con is not None:
        # the session submits itself; never step on the state its submit already set
        state = (db.get_job(con, job.name) or {}).get("state")
        if state not in ("done", "checked", "held"):
            db.set_state(con, job.name, "edited")


def run_stage(name: str, job: Path, con=None) -> None:
    """One stage by name; the worker calls them in order and stops where the job waits for Hermes."""
    fn = {"prepare": prepare, "analyze": analyze, "candidates": candidates, "hermes": hermes}.get(name)
    if fn is None:
        raise SystemExit(f"unknown stage {name}; use prepare, analyze, candidates or hermes")
    if con is not None:
        db.set_state(con, job.name, name)
        db.time_stage(con, job.name, name, lambda _: fn(job, con))
    else:
        fn(job, con)


def open_job(data: Path, job_id: str) -> Path:
    job = data / "jobs" / job_id
    if not (job / "package" / "manifest.json").exists():
        raise SystemExit(f"no package in {job}")
    (job / "work").mkdir(exist_ok=True)
    return job


def next_stage(job: Path) -> str | None:
    """The first stage whose output is missing, chosen from artifacts so a restart never repeats work."""
    if not (job / "src.mp4").exists():
        return "prepare"
    if not (job / "work" / "tr.json").exists() or not (job / "work" / "sheet_start.png").exists():
        return "analyze"
    if not (job / "work" / "candidates.png").exists():
        return "candidates"
    if not (job / "decision.json").exists():
        return "hermes"
    return None


def advance(job: Path, con) -> str | None:
    """Run stages until the job waits for a human decision (after Hermes) or fails."""
    state = (db.get_job(con, job.name) or {}).get("state")
    if state == "needs_fix":
        # Exactly one repair attempt gets the original gate reasons in its task.md.
        reasons_path = job / "work" / "gate_reasons.json"
        reasons = "\n".join(json.loads(reasons_path.read_text(encoding="utf-8"))) if reasons_path.exists() else ""
        try:
            write_task(job, reasons)
            hermes(job, con)
        except Exception as exc:
            db.set_state(con, job.name, "failed", hold_reason=str(exc)[:500])
            return "failed"
        return (db.get_job(con, job.name) or {}).get("state", "edited")
    while True:
        stage = next_stage(job)
        if stage is None:
            db.set_state(con, job.name, "edited")
            return None
        print(f"[{job.name}] {stage}", flush=True)
        try:
            run_stage(stage, job, con)
        except Exception as exc:  # noqa: BLE001 - the worker keeps going for other jobs
            db.set_state(con, job.name, "failed", hold_reason=str(exc)[:500])
            print(f"[{job.name}] failed: {exc}", flush=True)
            return "failed"
        if stage == "hermes":
            return "edited"


def worker(data: Path, con, once: bool = False, every: int = 60) -> None:
    """Advance every job that is not finished yet. --once is one pass, used by tests and by hand."""
    import time
    while True:
        rows = con.execute("SELECT id FROM jobs WHERE state IN ('received','prepared','analyzed','candidates','needs_fix') "
                           "ORDER BY created_at").fetchall()
        progressed = False
        for r in rows:
            job = data / "jobs" / r["id"]
            if not (job / "package" / "manifest.json").exists():
                continue
            before = (db.get_job(con, r["id"]) or {}).get("state")
            if before == "edited":
                continue
            advance(job, con)
            progressed = True
        if once or not progressed:
            if once:
                return
            time.sleep(every)
