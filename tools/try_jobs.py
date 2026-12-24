#!/usr/bin/env python3
"""Whole jobs of any kind through the real pipeline with the code of THIS folder, beside the running one and without
touching it: package, series split, Hermes, the check before the render, render, gate, versions. No mail, no Telegram, its own
data folder and its own Hermes profile (mama-test), as in try_hermes.py.

    python tools/try_jobs.py <folder> [name ...]        for example %USERPROFILE%\\golden\\proba
    python tools/try_jobs.py <folder> --nastavi         goes on with the last, interrupted try and the code as it is now: a
                                                        rendered video is measured and judged again, nothing is made twice

Every subfolder with a posao.json is one job, in the order of their names (or of the names given):
    {"kind": "series", "name": "Probava", "parts": 4, "script": "...", "clips": ["../../series-1/clips/a.mp4", ...],
     "files": [{"path": "../../series-1/skripta_1.docx", "part": 1}], "stop_after": 1}
Paths are relative to the folder of posao.json; clips are only read. stop_after: of a series, take only so many parts all the
way (the others stay divided and untouched). The result: <folder>/rezultat/<time>/ with izvjestaj.txt, one mp4 per video and,
under jobs/, everything Hermes wrote. The big working files go at the end."""
from __future__ import annotations

import datetime as dt
import json
import os
import shutil
import sys
import time
import traceback
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import try_hermes as base  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
LIMIT_S = 8 * 3600


def job_id(name: str) -> str:
    return "PROBA-" + name.upper().replace(" ", "-").replace("_", "-")


def package(home: Path, name: str, con, data: Path) -> str:
    """What the inbox makes of an upload, from files that are already here."""
    from pipeline import db, stages
    want = json.loads((home / "posao.json").read_text(encoding="utf-8"))
    pid = job_id(name)
    pkg = data / "jobs" / pid / "package"
    pkg.mkdir(parents=True)
    clips, files = [], []
    for c in want["clips"]:
        src = (home / c).resolve()
        shutil.copy2(src, pkg / src.name)
        clips.append({"name": src.name, "size": src.stat().st_size, "sha256": "0" * 64, "recorded_at": ""})
    for f in want.get("files") or []:
        src = (home / f["path"]).resolve()
        (pkg / "prilozi").mkdir(exist_ok=True)
        shutil.copy2(src, pkg / "prilozi" / src.name)
        files.append({"name": src.name, "size": src.stat().st_size, "sha256": "0" * 64, **({"part": f["part"]} if f.get("part") else {})})
    kind = want.get("kind", "single")
    m = {"package_id": pid, "created_at": db.now(), "device": "proba", "kind": kind, "name": want.get("name", ""),
         "parts": int(want.get("parts") or 1), "scripts": [want.get("script", "")], "clips": clips}
    if kind == "series":
        m["scripts_combined"] = True
    if files:
        m["attachments"] = files
    (pkg / "manifest.json").write_text(json.dumps(m, ensure_ascii=False, indent=1), encoding="utf-8")
    con.execute("INSERT INTO packages(id, device, manifest_json, received_at) VALUES(?,?,?,?)", (pid, "proba", json.dumps(m), db.now()))
    con.commit()
    db.add_job(con, pid, "shadow")
    stages.open_job(data, pid)
    return pid


def drive(pid: str, con, data: Path, say, stop_after: int = 0) -> None:
    """The worker's loop for this job and its parts, one line in the report for every change of state."""
    from pipeline import db, series, stages
    t0, seen = time.time(), {}
    while time.time() - t0 < LIMIT_S:
        ids = [pid] + [k["id"] for k in series.children(con, pid)][:stop_after or None]
        todo = [i for i in ids if (db.get_job(con, i) or {}).get("state") in stages.ACTIVE]
        if not todo:
            return
        row = db.get_job(con, todo[0])
        if (row["next_try_at"] or "") > db.now():
            time.sleep(20)
            continue
        t = time.time()
        stages.advance(data / "jobs" / todo[0], con)
        row = db.get_job(con, todo[0])
        if seen.get(todo[0]) != row["state"]:
            seen[todo[0]] = row["state"]
            say(f"{todo[0]}: {row['state']}  {(time.time() - t) / 60:.1f} min  {row['hold_reason'] or ''}"[:900])
    say(f"{pid}: prošlo je {LIMIT_S // 3600} sati, prekidam")


def pick_up(con, data: Path, say) -> list[str]:
    """The jobs of an interrupted try. One that has its rendered video goes back to the gate with fresh measurements."""
    from pipeline import db, stages
    roots = [r["id"] for r in con.execute("SELECT id FROM packages ORDER BY received_at")]
    for r in con.execute("SELECT id, state FROM jobs").fetchall():
        job = data / "jobs" / r["id"]
        if r["state"] in ("needs_fix", "held", "gate") and (job / "out.mp4").exists() and (job / "config.json").exists():
            for n in ("gate_reasons.json", "gate_wait.json"):
                (job / "work" / n).unlink(missing_ok=True)
            os.utime(job / "out.mp4")                    # the config may have been touched by a session that was cut off
            stages.measure(job)
            db.set_state(con, r["id"], "gate", hold_reason=None, next_try_at=None)
            say(f"{r['id']}: složen video ide ponovno na provjeru")
    return roots


def clips_back(home: Path, name: str, con, data: Path) -> None:
    """A finished try deletes its big files. Parts that never had their turn get their clips again."""
    want = json.loads((home / name / "posao.json").read_text(encoding="utf-8"))
    there = {Path(c).name: (home / name / c).resolve() for c in want["clips"]}
    for r in con.execute("SELECT id FROM jobs WHERE state='received'").fetchall():
        pkg = data / "jobs" / r["id"] / "package"
        for c in json.loads((pkg / "manifest.json").read_text(encoding="utf-8")).get("clips", []):
            if c["name"] in there and not (pkg / c["name"]).exists():
                shutil.copy2(there[c["name"]], pkg / c["name"])


def results(pid: str, con, data: Path, out: Path, say) -> bool:
    from pipeline import series, versions
    good = True
    plan = data / "jobs" / pid / "work" / "split.json"
    if plan.exists():
        d = json.loads(plan.read_text(encoding="utf-8"))
        say(f"podjela serijala ({d['how']}): {d['parts']}, izostavljeno {d['left_out']}")
    for i in [k["id"] for k in series.children(con, pid)] or [pid]:
        job = data / "jobs" / i
        n = versions.latest(job)
        for r in con.execute("SELECT stage, duration_ms, ok FROM stage_runs WHERE job_id=? ORDER BY id", (i,)):
            say(f"  {i} {r['stage']:10} {r['duration_ms'] / 60000:6.1f} min {'ok' if r['ok'] else 'PAO'}")
        if (job / "work" / "precheck.json").exists():
            say(f"  {i} prije slaganja vraćeno Hermesu: " + "; ".join(json.loads((job / 'work' / 'precheck.json').read_text(encoding='utf-8'))["reasons"]))
        if n:
            c = json.loads((versions.root(job) / f"v{n}" / "config.json").read_text(encoding="utf-8"))
            say(f"  {i}: PROŠAO PROVJERU, naslov {c.get('title')} | {c.get('subtitle')} | {c.get('series', '')}")
            video = versions.root(job) / f"v{n}" / "out.mp4"
            if video.exists():                  # a try that goes on: the finished one was moved here before the clean-up
                shutil.copy2(video, out / f"{i}.mp4")
        elif (job / "out.mp4").exists():
            say(f"  {i}: složen, ali provjera ga nije pustila")
            shutil.copy2(job / "out.mp4", out / f"{i} (nije prosao).mp4")
            good = False
    return good


def main() -> int:
    home = Path(sys.argv[1])
    go_on = "--nastavi" in sys.argv
    names = [a for a in sys.argv[2:] if a != "--nastavi"] or sorted(p.parent.name for p in home.glob("*/posao.json"))
    out = home / "rezultat" / f"{dt.datetime.now():%Y-%m-%d_%H-%M-%S}"
    if go_on:
        out = max(p for p in (home / "rezultat").iterdir() if (p / "queue.sqlite").exists())
    out.mkdir(parents=True, exist_ok=True)

    def say(line: str) -> None:
        print(line, flush=True)
        with open(out / "izvjestaj.txt", "a", encoding="utf-8") as f:
            f.write(f"{dt.datetime.now():%H:%M:%S} {line}\n")

    base.settings(out)
    base.os.environ.update({"MAMA_HD": "0", "MAMA_RENDER_PRESET": "veryfast"})
    ok = True
    try:
        base.prepare_tools(say)
        sys.path.insert(0, str(ROOT / "server"))
        from pipeline import db, words
        say(f"hrvatski rječnik: {'radi' if words.available() else 'nema ga na ovom računalu, na serveru ga ima'}")
        con = db.connect(out)
        there = pick_up(con, out, say) if go_on else []
        for name in names:
            say(f"=== {name}")
            try:
                pid = next((i for i in there if i == job_id(name)), None) or package(home / name, name, con, out)
                if go_on:
                    clips_back(home, name, con, out)
                drive(pid, con, out, say, int(json.loads((home / name / "posao.json").read_text(encoding="utf-8")).get("stop_after") or 0))
                ok = results(pid, con, out, out, say) and ok
            except Exception:  # noqa: BLE001 - the next job still gets its turn
                say("STALO:\n" + traceback.format_exc())
                ok = False
    except Exception:  # noqa: BLE001 - the report must say what happened, whatever it was
        say("STALO:\n" + traceback.format_exc())
        ok = False
    finally:
        base.clean(out)
    say("GOTOVO" if ok else "GOTOVO, ali pogledaj razloge iznad")
    return 0 if ok else 1


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
