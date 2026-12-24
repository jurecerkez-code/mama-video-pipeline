"""Stages that turn a received package into a ready job folder (Block 3.1).

prepare -> analyze -> candidates hand the job to Hermes, which writes decision.json and config.json.
Everything runs inside the job folder; the editor is called as a command line tool (never imported).

Job states (ARCHITECTURE section 5): the worker advances every state in ACTIVE, including the name of a
stage that was running when the worker stopped, so a crash or a restart resumes that stage. Every move
into done, checked, held or failed goes through notify.transition, so Jure hears about it on Telegram.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

from . import config, corrections as notebook, db, review, series, versions
from .notify import transition

ROOT = Path(__file__).resolve().parents[2]
EDITOR = ROOT / "server" / "editor" / "mama_video.py"
SKILL_DIR = ROOT / "skills" / "mama-video-auto"
sys.path.insert(0, str(ROOT / "server" / "graphics"))
import hints  # noqa: E402  E22: places for graphics, plain Python with no dependencies

# States the worker moves on by itself. A stage name means that stage was running and starts again.
ACTIVE = ("received", "prepare", "prepared", "analyze", "analyzed", "split", "candidates", "hermes", "render",
          "gate", "needs_fix", "revise", "rerender")
ORDER = ("prepare", "analyze", "candidates", "hermes", "render")
# Hermes has its own second chance through the gate. A render that dies (the laptop slept, ffmpeg was killed) is
# simply made again; one that is really broken fails the same way three times and then Jure hears about it.
RETRIED = ("prepare", "analyze", "split", "candidates", "render")
BACKOFF_S = (60, 240)  # wait before the second and the third try; after that the job is failed
# What each stage writes; `mamactl retry --from S` moves these aside for S and every later stage.
OUTPUTS = {
    "prepare": ["src.mp4", "src.part.mp4", "task.md"],
    "analyze": ["work/tr.json", "work/regions.json", "work/tr_src.json", "work/regions_src.json", "work/assemble.json", "work/sheet_start.png", "work/sheet_end.png", "work/graphics_hints.json"],
    "candidates": ["work/candidates.png"],
    "hermes": ["decision.json", "config.json", "out.mp4", "task.md", "work/gate_reasons.json",
               "work/first_frame.png", "work/preview.png"],
    "render": ["work/precheck.json", "out.mp4", "out_hd.mp4", "work/subs.ass", "work/first_frame.png", "work/cover.png", "work/preview.png", "work/cuts.json"],
}
# Environment names Hermes never gets (ARCHITECTURE section 6, Isolation). Its own Nebius key is in its profile.
SECRET_PREFIXES = ("SMTP_", "MAIL_", "TELEGRAM_", "HEALTHCHECK")
SECRET_WORDS = ("PASSWORD", "TOKEN", "SECRET", "API_KEY")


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
    e["PYTHONUTF8"] = "1"       # Windows reads and writes cp1250 otherwise, and č, ž and š break between two programs
    for key in ("WHISPER_MODEL", "WHISPER_THREADS", "WHISPER_GLOSSARY", "MAMA_RENDER_PRESET", "MAMA_HD", "MAMA_BATCH_FRAMES", "MAMA_MUSIC",
                "MAMA_GRAPHICS", "HYPERFRAMES_BROWSER_PATH"):
        value = config.load().get(key)
        if value:
            e[key] = value
    return e


def hermes_env() -> dict:
    """The environment Hermes starts with: the editor settings, never the mail password, the Telegram token
    or an API key, even when the service that started the worker had them in its environment."""
    e = clean_env()
    for k in list(e):
        up = k.upper()
        if up.startswith(SECRET_PREFIXES) or any(w in up for w in SECRET_WORDS):
            del e[k]
    return e


def run_editor(job: Path, *args: str, log: Path | None = None, timeout: int = 1800, env: dict | None = None) -> str:
    cmd = [editor_python(), str(EDITOR), *args]
    line = "$ " + " ".join(cmd) + "\n"
    print(line, flush=True)
    r = subprocess.run(cmd, cwd=job, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout,
                       env={**clean_env(), **(env or {})})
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
    return os.environ.get("MAMA_MAMACTL") or f"{Path(sys.executable).as_posix()} {(ROOT / 'server' / 'mamactl.py').as_posix()}"


def _transcript(job: Path) -> str:
    try:
        return " ".join(w["w"] for seg in json.loads((job / "work" / "tr.json").read_text(encoding="utf-8")) for w in seg.get("words", []))
    except (OSError, ValueError, AttributeError, KeyError, TypeError):
        return ""


def _clip_lines(job: Path) -> list[str]:
    """Where every clip starts in src.mp4 and what is said first: she names clips by their time ("1. 194411"), and a recipe is
    built from pieces of them."""
    try:
        clips = series.clips_said(job)
    except (OSError, ValueError, KeyError, TypeError):
        return []
    if len(clips) < 2:
        return []
    return ["", "## Clips in src.mp4 (in recording order; she may ask for another order)", ""] + [
        f"- {c['n']}. {c['name']}: {c['s']:.2f} to {c['e']:.2f} s, \"{' '.join(c['text'].split()[:8]) or 'no speech'}\"" for c in clips]


def _noises(job: Path, limit: int = 25) -> list[tuple[float, float]]:
    """Parts of the recording that are as loud as speech and where nobody says a word: places Whisper is silent about."""
    try:
        regs = json.loads((job / "work" / "regions.json").read_text(encoding="utf-8"))["regions"]
        ws = [(w["s"], w["e"]) for seg in json.loads((job / "work" / "tr.json").read_text(encoding="utf-8")) for w in seg["words"]]
    except (OSError, ValueError, KeyError, TypeError):
        return []
    out = [(a, b) for a, b in regs if b - a >= 0.2 and not any(s < b + 0.1 and e > a - 0.1 for s, e in ws)]
    return sorted(sorted(out, key=lambda r: r[0] - r[1])[:limit])


def write_task(job: Path, reasons: str | None = None) -> Path:
    """task.md: the source of truth Hermes reads. Paths are absolute so the profile never guesses, and use
    forward slashes: Hermes' shell on Windows is Git Bash, which eats backslashes, and native tools accept C:/..."""
    m = manifest_of(job)
    lines = [
        f"# Job {job.name}",
        "",
        f"mode: {m.get('mode', 'shadow')}",
        f"editor: {EDITOR.as_posix()}",
        f"editor_python: {Path(editor_python()).as_posix()}",
        f"mamactl: {mamactl_cmd()}",
        f"job_dir: {job.as_posix()}",
        # The installed profile carries SKILL.md alone (tools/profile.py), so references/ and scripts/ are read
        # from the repo: without this line a session never sees golden-set.md or the style files.
        f"skill_dir: {SKILL_DIR.as_posix()}",
        f"kind: {m.get('kind', 'single')}",
    ]
    try:
        seen = json.loads((job / "work" / "mirror.json").read_text(encoding="utf-8")).get("verdict")
        lines.append(f"mirror: {MIRROR_LINE.get(seen, MIRROR_LINE['unknown'])}")
    except (OSError, ValueError):
        pass  # a job from before E21
    if m.get("name"):
        lines.append(f"name: {m['name']}")
    if series.label(m):
        lines += [f"part: {m['part']} of {m['parts']}", f"series_label: {series.label(m)} (the code writes it on the video)"]
    lines += ["", "## Scripts (mom's own words)", ""]
    scripts = m.get("scripts") or []
    if len(scripts) <= 1:
        lines += ["script:", scripts[0] if scripts else "(none)"]
    else:
        for i, s in enumerate(scripts, 1):
            lines += [f"script_{i}:", s or "(none)"]
    lines += _clip_lines(job)
    pril = job / "package" / "prilozi"
    if pril.is_dir():
        files = sorted(p.name for p in pril.iterdir() if p.suffix.lower() in (".txt", ".docx", ".doc"))
        if files:
            lines += ["", "## Attachments in package/prilozi (treat the text like her script)", ""]
            lines += [f"- package/prilozi/{f}" for f in files]
    try:   # E22: written by the analyze stage; a job before that has no places yet
        lines += hints.task_lines(json.loads((job / "work" / "graphics_hints.json").read_text(encoding="utf-8")))
    except (OSError, ValueError):
        pass
    if noises := _noises(job):
        lines += ["", "## Loud places without a word (a cough, a clatter, somebody else, work in the kitchen)", "",
                  "Seconds of src.mp4. When her text asks for one to go, or it is not part of the video, put it into `drop`.", ""]
        lines += [f"- {a:.2f} to {b:.2f}" for a, b in noises]
    target = versions.latest(job) + 1
    corrections = review.task_lines(job, target) if versions.latest(job) else []
    lines += read_first(m.get("kind", "single"), bool(corrections))
    known = notebook.glossary(job.parents[1])
    said = {w.strip("\"„“.,:;?!").lower() for w in _transcript(job).split()}
    if hit := {k: v for k, v in known.items() if k in said}:
        lines += ["", "## Words mom corrected before (they are in this transcript too: fix them)", ""]
        lines += [f"- {k} -> {v}" for k, v in sorted(hit.items())[:40]]
    if corrections:
        # Decision D16: Jure, or mom through the link in the mail, watched version v{n} on the review page and
        # pinned these to its timeline.
        lines += ["", f"## Jure's corrections for version v{target}", "",
                  f"The current config.json and decision.json made version v{target - 1} "
                  f"(kept in versions/v{target - 1}/). Times below are seconds of that version's output; "
                  "the source second is already worked out for you (seconds of the config's src). "
                  "Change only what these corrections ask, keep every other decision exactly as it is, "
                  "then plan and look as usual and end: the worker renders it, runs the gate and mails it "
                  "as the next version.", ""] + corrections
    if reasons:
        lines += ["", "## Gate reasons (second chance, fix exactly these)", "", reasons]
        from . import gate
        frames = gate.judged_frames(job)
        if frames:
            lines += ["", "The gate judged these frames of out.mp4. Look at each one with your vision tool before you "
                      "change anything, and change only what they show is wrong:", ""] + [f"- {f}" for f in frames]
    lines += ["", "## Files", "",
              "- work/tr.json: transcript, words with s, e and p",
              "- work/regions.json: speech regions and pauses",
              "- work/sheet_start.png, work/sheet_end.png: 5 fps contact sheets",
              "- work/candidates.png: face crops labelled with source seconds",
              "",
              "## When you are done",
              "",
              "Your job ends when decision.json and config.json exist and work/first_frame.png shows the cover.",
              "Do not start a render. It takes about an hour, longer than one session may live, and the worker",
              "renders it, runs the gate and mails the video as soon as you exit. Do not run mamactl submit.",
              f"If you must stop early, hold it: {mamactl_cmd()} hold {job.name} \"reason\"",
              ""]
    p = job / "task.md"
    p.write_text("\n".join(lines), encoding="utf-8")
    return p


READ_FIRST = {"recipe": ("kind-recipe.md", "assemble.md", "style-jetrica.md"), "series": ("kind-series.md", "assemble.md")}


def read_first(kind: str, corrections: bool) -> list[str]:
    """The only skill files this job needs besides SKILL.md. Choosing them here keeps the instructions short: a talking
    video never carries the recipe and series rules, and a session does not spend its attention on them."""
    names = [*READ_FIRST.get(kind, ()), *(["corrections.md"] if corrections else [])]
    return ["", "## Read first", ""] + ([f"- references/{n}" for n in names] or ["Nothing more: SKILL.md is enough for this job."])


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


def mirror(job: Path, video: Path) -> dict:
    """E21: did the camera record mirrored? The answer goes to work/mirror.json and into task.md. The check never
    stops a job: without a clear answer the picture stays as it was recorded. MAMA_MIRROR=0 switches it off."""
    out = {"verdict": "unknown"}
    if (config.load().get("MAMA_MIRROR") or "1") != "0":
        try:
            r = subprocess.run([editor_python(), str(EDITOR.with_name("mirror.py")), str(video)], capture_output=True,
                               text=True, encoding="utf-8", errors="replace", timeout=600, env=clean_env())
            out = json.loads(r.stdout.strip().splitlines()[-1])
        except (OSError, ValueError, IndexError, subprocess.SubprocessError) as exc:
            out["note"] = f"check failed: {exc}"[:200]
    (job / "work" / "mirror.json").write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")
    return out


MIRROR_LINE = {"mirrored": "turned back: the camera recorded mirrored, src.mp4 is already right. Never flip it again",
               "normal": "right way round, checked on text in the frame",
               "mixed": "turned back: only the clips her front camera recorded mirrored, src.mp4 is already right. Never flip it again",
               "unknown": "not checked: no readable text in the frame. If a logo reads backwards, say it in notes_for_jure"}


def camera(clip: Path) -> str:
    """Which camera made a clip: picture size and turn. Her phone writes the front camera with a turn of 90 and the back one
    with -90 (measured 22 Dec 2026, Redmi Note 15 Pro). Empty when it cannot be read."""
    try:
        r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                            "stream=width,height:stream_side_data=rotation", "-of", "csv=p=0", str(clip)],
                           capture_output=True, text=True, timeout=60)
        return " ".join(r.stdout.split())
    except (OSError, subprocess.SubprocessError):
        return ""


# Her phone (Redmi Note 15 Pro): the front camera records mirrored and writes a turn of 90, the back one is right and writes
# -90. What she films says nothing: the cooking of the fruit cake, from above, came from the front camera too (its cup logo
# reads "Caffe" only when turned back). Used only when nothing readable in the frame says it.
FRONT_BACK = {"1920,1080,90": "mirrored", "1920,1080,-90": "normal"}


def known_cameras(data: Path) -> dict:
    """data/cameras.json: {"1920,1080,90": {"normal": 0, "mirrored": 12}}, learned from clips with text in the frame."""
    try:
        return json.loads((data / "cameras.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def mirrored_clips(job: Path, clips: list[Path]) -> list[int]:
    """E32: the places (from 1) of the clips to turn back. Every clip is checked by itself, because she films herself with the
    front camera (mirrored) and the food with the back one (right). A clip without readable text follows the clips of the
    same camera, in this job, then in every earlier one, then FRONT_BACK; else it stays as it was recorded."""
    seen = [mirror(job, c).get("verdict", "unknown") for c in clips]
    cams, read = [camera(c) for c in clips], list(seen)
    for i, v in enumerate(list(seen)):
        same = {seen[k] for k in range(len(clips)) if cams[k] and cams[k] == cams[i]} - {"unknown"}
        if v == "unknown" and len(same) == 1:
            seen[i] = same.pop()
    book = known_cameras(job.parents[1])
    for c, v in zip(cams, read):                       # what the text in the frame proved is remembered per camera
        if c and v in ("normal", "mirrored"):
            book.setdefault(c, {"normal": 0, "mirrored": 0})[v] += 1
    for i, v in enumerate(seen):
        if v == "unknown" and cams[i]:
            b = book.get(cams[i]) or {}
            seen[i] = ("mirrored" if b.get("mirrored") and not b.get("normal") else
                       "normal" if b.get("normal") and not b.get("mirrored") else FRONT_BACK.get(cams[i], "unknown"))
    (job.parents[1] / "cameras.json").write_text(json.dumps(book, indent=1), encoding="utf-8")
    flip = [i + 1 for i, v in enumerate(seen) if v == "mirrored"]
    verdict = ("mirrored" if len(flip) == len(clips) else "mixed" if flip else "normal" if "normal" in seen else "unknown")
    (job / "work" / "mirror.json").write_text(json.dumps(
        {"verdict": verdict, "clips": dict(zip([c.name for c in clips], seen))}, ensure_ascii=False), encoding="utf-8")
    return flip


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
    # Written under a temporary name and renamed when complete: a join cut off by a crash must never
    # look like a finished src.mp4 to next_stage().
    part = job / "src.part.mp4"
    if part.exists():
        part.unlink()
    flip = mirrored_clips(job, clips)   # E21, E32: turned back before anything looks at the picture
    turn = ["--hflip=" + ",".join(map(str, flip))] if flip else []
    said = run_editor(job, "join", *turn, str(part), *[str(c) for c in clips], log=job / "work" / "stage.log")
    # Where every clip lies in src.mp4, as `join` prints it: a series is divided by it (series.py)
    at = [(float(a), float(b)) for a, b in re.findall(r"^\s*([\d.]+)  .*\(([\d.]+)s\)\s*$", said or "", re.M)]
    if len(at) == len(clips):
        (job / "work" / "clips.json").write_text(json.dumps(
            [{"n": i + 1, "name": c.name, "s": a, "e": round(a + d, 3)} for i, (c, (a, d)) in enumerate(zip(clips, at))],
            ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(part, job / "src.mp4")
    write_task(job)
    if con is not None:
        db.set_state(con, job.name, "prepared")


def glossary(job: Path) -> Path:
    """work/glossary.txt: what the transcription may expect to hear. First line: her usual words, for the whole recording.
    Second line, only for a hole that is heard again (editor E38, E39): the longer words of her own text for this video (a
    recipe names pirova krupica and makadamije, which Whisper alone writes as something else), and the right form of words
    mom corrected before. Whisper reads about 220 tokens, so it stays short."""
    m = manifest_of(job)
    try:
        usual = Path(config.load().get("WHISPER_GLOSSARY") or "").read_text(encoding="utf-8").strip()
    except OSError:
        usual = ""
    usual = usual or "Inzulinska rezistencija, prehrana, salo, šećer, nutricentarzg.com"
    pril = job / "package" / "prilozi"
    text = " ".join([*(m.get("scripts") or []), m.get("name") or "", *(p.read_text(encoding="utf-8", errors="ignore") for p in sorted(pril.glob("*.txt")))])
    seen: dict[str, None] = {}
    for w in [*notebook.glossary(job.parents[1]).values(), *re.findall(r"[a-zčćđšž]{5,}", text.lower())]:
        seen.setdefault(w)
    p = job / "work" / "glossary.txt"
    p.write_text(" ".join(usual[:220].split()) + "\n" + ", ".join(list(seen)[:40])[:380] + "\n", encoding="utf-8")
    return p


def analyze(job: Path, con=None) -> None:
    run_editor(job, "analyze", "src.mp4", log=job / "work" / "stage.log", timeout=7200, env={"WHISPER_GLOSSARY": str(glossary(job).resolve())})
    if series.is_package(job):
        return              # its parts are transcribed as their own videos; this transcript only divides them
    hints.write(job / "work")   # E22: where she lists, counts steps, says a number or warns
    write_task(job)
    if con is not None:
        db.set_state(con, job.name, "analyzed")


def candidates(job: Path, con=None) -> None:
    """A provisional config (whole source) so the editor can crop faces before Hermes decides."""
    cfg_path = job / "config.json"
    if not cfg_path.exists():
        reg = json.loads((job / "work" / "regions.json").read_text(encoding="utf-8"))
        cfg_path.write_text(json.dumps({"src": "src.mp4", "start": 0, "end": reg["duration"],
                                        "fixes": [], "keep_pauses": [], "card_from_word": "",
                                        "provisional": True},
                                       indent=1, ensure_ascii=False), encoding="utf-8")
    run_editor(job, "candidates", "config.json", log=job / "work" / "stage.log", timeout=3600)
    if con is not None:
        db.set_state(con, job.name, "candidates")


def split(job: Path, con=None) -> None:
    """A series package becomes one job per part (series.py). When it is not clear what goes where, the job is held with
    what each clip says; nothing is guessed."""
    try:
        plan = series.decide(job, config.load())
    except series.CannotSplit as exc:
        if con is None:
            raise
        transition(con, job.name, "held", hold_reason=f"serijal: {exc}. Rukom: mamactl split {job.name} \"1,2 3 4\""[:900])
        return
    split_as(job, con, plan)


def split_as(job: Path, con, plan: dict) -> list[str]:
    (job / "work" / "split.json").write_text(json.dumps(plan, ensure_ascii=False, indent=1), encoding="utf-8")
    made = series.make_parts(job, con, plan)
    db.set_state(con, job.name, "parts", hold_reason=None, attempts=0, next_try_at=None,
                 title=manifest_of(job).get("name") or None)
    print(f"[{job.name}] serijal podijeljen: {', '.join(made)}", flush=True)
    return made


def _rejected_run_budget(log, log_path: Path, start: int) -> bool:
    """True when Hermes refused --run-budget before doing any work (FACTS H14): argparse in a Hermes older
    than the flag ("unrecognized arguments"), or the gateway transport client ("Unsupported gateway CLI
    options"), both with exit 2."""
    log.flush()
    with open(log_path, "rb") as f:
        f.seek(start)
        out = f.read().decode("utf-8", "replace")
    refused = "unrecognized arguments" in out or "Unsupported gateway CLI options" in out
    return refused and "--run-budget" in out


def hermes(job: Path, con=None, timeout: int = 3600, max_turns: int = 120, budget: int = 2700) -> None:
    """Hand the job to a fresh Hermes profile mama session; it writes decision.json and config.json.

    One job, one session: a new `hermes --oneshot` process per job, never --continue or --resume, so
    tool limits and context belong to this video only. `-p` is a global option and goes before `chat`;
    `-s` preloads the skill (Hermes CLI reference, FACTS H14). The session gets no secret (hermes_env).

    Decision D3: the session decides and stops. `advance()` then renders the config here and mails it, so a
    session that ends with a decision and a real config is a success even though it never submitted. A
    session that ends without a decision, or leaving the provisional config prepare wrote, holds the job
    with what its gate reasons say.
    """
    if budget == 2700 and (job / "package" / "manifest.json").exists() and manifest_of(job).get("kind") == "recipe":
        budget = 3300           # 21 pieces, 28 corrected places and 6 notes took 45 minutes (24 Dec 2026)
    exe = os.environ.get("MAMA_HERMES") or "hermes"
    task = job / "task.md"
    if not task.exists():
        write_task(job)
    cmd = [exe, "-p", os.environ.get("MAMA_HERMES_PROFILE") or "mama", "chat", "--oneshot", "-Q", "--query-file", task.as_posix(),
           "-s", "mama-video-auto", "--max-turns", str(max_turns), "--run-budget", str(budget)]
    print("$ " + " ".join(cmd), flush=True)
    log_path = job / "work" / "hermes.log"
    # What the session must produce: a decision and a real config, both written by THIS session. A revision
    # starts with the previous ones in the folder, so their age is the only honest proof that it worked.
    def stamp(p: Path) -> float | None:
        return p.stat().st_mtime if p.exists() else None

    before = {name: stamp(job / name) for name in ("decision.json", "config.json")}
    try:
        with open(log_path, "a", encoding="utf-8") as log:
            log.write(f"=== job {job.name} ===\n")
            log.flush()
            start = log_path.stat().st_size
            r = subprocess.run(cmd, cwd=job, stdout=log, stderr=subprocess.STDOUT, timeout=timeout, env=hermes_env())
            if r.returncode != 0 and _rejected_run_budget(log, log_path, start):
                # Hermes refused the flag before any work (FACTS H14): run the same job once more without it.
                # --max-turns stays, and timeout= above still caps the wall clock.
                i = cmd.index("--run-budget")
                cmd = cmd[:i] + cmd[i + 2:]
                log.write("\n=== this Hermes has no --run-budget: same job again without it ===\n")
                print("$ " + " ".join(cmd), flush=True)
                r = subprocess.run(cmd, cwd=job, stdout=log, stderr=subprocess.STDOUT, timeout=timeout, env=hermes_env())
            fallback = config.load().get("LLM_FALLBACK_MODEL")
            if r.returncode != 0 and fallback and not (job / "decision.json").exists():
                # Retry this same job as a new session with an independent model when the primary fails.
                # It is one job's retry, never another job's context: a wholly new process and budget.
                log.write(f"\n=== FALLBACK {fallback}: first exit {r.returncode} ===\n")
                r = subprocess.run(cmd + ["-m", fallback], cwd=job, stdout=log, stderr=subprocess.STDOUT,
                                   timeout=timeout, env=hermes_env())
    except subprocess.TimeoutExpired:
        if con is None:
            raise
        transition(con, job.name, "held", hold_reason=f"hermes_timeout: Hermes nije završio u {timeout // 60} minuta")
        return
    if con is None:
        if r.returncode != 0:
            raise RuntimeError(f"hermes exited {r.returncode}, see work/hermes.log")
        return
    state = (db.get_job(con, job.name) or {}).get("state")
    if state in ("done", "checked", "held", "failed"):
        return  # the session ended the job itself (submit or hold): never step on that state
    if state == "needs_fix":
        return  # the gate refused once; advance() starts one new session with the reasons
    if r.returncode != 0:
        raise RuntimeError(f"hermes exited {r.returncode}, see work/hermes.log")
    # Decision D3: the session decides and stops, the worker renders. It did its job when THIS session wrote
    # decision.json and a config that is past the provisional version prepare leaves behind.
    cfg_path = job / "config.json"
    real = False
    if cfg_path.exists():
        try:
            real = not json.loads(cfg_path.read_text(encoding="utf-8")).get("provisional")
        except ValueError:
            real = False
    decided = (job / "decision.json").exists()
    fresh = {name: stamp(job / name) for name in ("decision.json", "config.json")}
    rewritten = all(fresh[n] is not None and fresh[n] != before[n] for n in fresh)
    if decided and real and rewritten:
        return
    reasons = ""
    gate_path = job / "work" / "gate_reasons.json"
    if gate_path.exists():
        try:
            reasons = " Razlozi gatea: " + "; ".join(json.loads(gate_path.read_text(encoding="utf-8")))[:300]
        except ValueError:
            reasons = ""
    if not decided:
        why = "nema decision.json"
    elif not real:
        why = "config.json je još provizoran, rez nije odlučen"
    else:
        why = "ovaj put nije prepisao odluku (stare datoteke su ostale)"
    transition(con, job.name, "held", hold_reason=f"Hermes je završio, ali {why}{reasons}")


def run_stage(name: str, job: Path, con=None) -> None:
    """One stage by name; the worker calls them in order and stops where the job waits for Hermes."""
    fn = {"split": split, "prepare": prepare, "analyze": analyze, "candidates": candidates, "hermes": hermes,
          "render": render}.get(name)
    if fn is None:
        raise SystemExit(f"unknown stage {name}; use prepare, analyze, candidates, hermes or render")
    if con is not None:
        db.set_state(con, job.name, name)
        db.time_stage(con, job.name, name, lambda _: fn(job, con))
    else:
        fn(job, con)


def enqueue(data: Path, con, folder: Path, kind: str = "single", name: str = "", scripts: list[str] | None = None,
            move: bool = False, device: str = "enqueue", parts: int = 1) -> str:
    """Make a job out of a folder of clips, exactly as if the window had uploaded them (Block 3.1).

    CI and Jure use this to test the whole chain without the camera: the worker finds the job in `received`
    and takes it through prepare, analyze, candidates, Hermes, render, gate and mail like any real package.
    """
    import hashlib
    folder = Path(folder)
    clips = sorted(p for p in folder.iterdir()
                   if p.is_file() and p.suffix.lower() in (".mp4", ".mov", ".m4v"))
    if not clips:
        raise RuntimeError(f"nema snimaka u {folder} (tražim .mp4, .mov ili .m4v)")
    pid = "TEST" + dt.datetime.now(dt.timezone.utc).strftime("%y%m%d%H%M%S")
    pkg = data / "jobs" / pid / "package"
    pkg.mkdir(parents=True, exist_ok=False)
    entries = []
    for src in clips:
        dest = pkg / src.name
        if move:
            shutil.move(str(src), str(dest))
        else:
            shutil.copy2(src, dest)
        h = hashlib.sha256()
        with open(dest, "rb") as f:
            for block in iter(lambda: f.read(1 << 20), b""):
                h.update(block)
        entries.append({"name": src.name, "size": dest.stat().st_size, "sha256": h.hexdigest(),
                        "recorded_at": dt.datetime.fromtimestamp(src.stat().st_mtime).isoformat(timespec="seconds")})
    manifest = {"package_id": pid, "created_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
                "device": device, "client_version": "0", "kind": kind, "name": name, "parts": parts,
                "scripts": list(scripts or []), "scripts_combined": kind == "series" and len(scripts or []) != parts,
                "clips": entries}
    (pkg / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")
    if con is not None:
        con.execute("INSERT INTO packages(id, device, manifest_json, received_at) VALUES(?,?,?,?)",
                    (pid, device, json.dumps(manifest, ensure_ascii=False), db.now()))
        con.commit()
        db.add_job(con, pid, mode="shadow")
    print(f"{pid}: {len(entries)} snimaka, čeka radnika", flush=True)
    return pid


SELFTEST = "selftest"   # the device name of a self test package; housekeeping keeps only the newest one


def e2e(data: Path, con, folder: Path, *, kind: str = "single", scripts: list[str] | None = None,
        limit_s: float = 4 * 3600, every: float = 20) -> dict:
    """One folder of clips all the way to a sent video, in one command (Blocks 3.5, 4.2 and 6.2).

    The nightly update runs it after installing a new tag, the weekly timer runs it on Sunday, and Jure runs it
    after a restart: if this returns `done`, the queue, the worker, Hermes, the render, the gate and the mail all
    worked. The mail goes to Jure, never to mom (gate.mail). When the worker service is running it does the work
    and this only waits: two processes on one job would overwrite each other. Otherwise the job is run here,
    through every retry and the one repair a real job gets.
    """
    import time
    from .lock import WorkerLock
    pid = enqueue(data, con, folder, kind=kind, scripts=scripts, device=SELFTEST)
    job = data / "jobs" / pid
    t0 = time.monotonic()
    lock = WorkerLock(data)
    mine = lock.take()
    try:
        while state_of(con, job) in ACTIVE and time.monotonic() - t0 < limit_s:
            wait = (db.get_job(con, pid) or {}).get("next_try_at") or ""
            if mine and wait <= db.now():
                advance(job, con)
            else:
                time.sleep(every)
    finally:
        lock.release()
    row = db.get_job(con, pid) or {}
    runs = db.stage_history(con, pid)
    report = {"job": pid, "state": row.get("state"), "hold_reason": row.get("hold_reason") or "",
              "seconds": round(time.monotonic() - t0, 1),
              "stages": [{"stage": r["stage"], "ms": r["duration_ms"], "ok": bool(r["ok"])} for r in runs]}
    if report["state"] in ACTIVE:
        report["hold_reason"] = f"nije gotov nakon {limit_s / 3600:.0f} h, stoji na: {report['state']}"
    print(f"{pid}: {report['state']} za {report['seconds']} s", flush=True)
    for s in report["stages"]:
        print(f"  {s['stage']:10} {(s['ms'] or 0) / 1000:8.1f} s  {'ok' if s['ok'] else 'FAILED'}", flush=True)
    if report["state"] != "done":
        print(f"  razlog: {report['hold_reason']}", flush=True)
    return report


def open_job(data: Path, job_id: str) -> Path:
    job = data / "jobs" / job_id
    if not (job / "package" / "manifest.json").exists():
        raise SystemExit(f"no package in {job}")
    (job / "work").mkdir(exist_ok=True)
    return job


RENDER_TIMEOUT_S = 3 * 3600  # a long one, with room for a slow disk; measured renders take 40 to 60 minutes


def render(job: Path, con=None) -> None:
    """Render the video the config describes, then measure the lip sync (E15). The session decides, the machine
    renders: a render takes about an hour, longer than one Hermes session may live, so it cannot be part of the
    session. `sync` writes work/sync.json, and the gate refuses a video whose voice runs away from her lips."""
    if not (job / "config.json").exists():
        raise RuntimeError("config.json ne postoji, nema što renderirati")
    series.put_label(job)
    run_editor(job, "render", "config.json", log=job / "work" / "render.log", timeout=RENDER_TIMEOUT_S)
    measure(job)
    if lips_corrected(job):          # the voice runs beside her lips: a fast mix with the measured correction, once
        run_editor(job, "render", "config.json", log=job / "work" / "render.log", timeout=RENDER_TIMEOUT_S)
        _drop_key(job / "config.json", "mix_only")
        measure(job)


def _drop_key(p: Path, key: str) -> None:
    """Take a key out of config.json without making the finished video look older than its config."""
    cfg, st = json.loads(p.read_text(encoding="utf-8")), p.stat()
    if cfg.pop(key, None) is not None:
        p.write_text(json.dumps(cfg, ensure_ascii=False, indent=1), encoding="utf-8")
        os.utime(p, (st.st_atime, st.st_mtime))


def lips_corrected(job: Path) -> bool:
    """`sync` measured the voice off her lips and says which voice_advance puts it right (E15). The recording decides how
    much: 0.050 s fits most, the fruit cake wanted 0.018. Refusing the video for it cost Hermes' one repair."""
    try:
        s = json.loads((job / "work" / "sync.json").read_text(encoding="utf-8"))
        want, med, n = float(s["voice_advance"]), abs(float(s["median_ms"])), len(s["offsets_ms"])
    except (OSError, ValueError, KeyError, TypeError):
        return False
    if med <= 15 or n < 3 or not 0 <= want <= 0.15:
        return False
    p = job / "config.json"
    cfg = json.loads(p.read_text(encoding="utf-8"))
    cfg.update(voice_advance=round(want, 3), mix_only=True)
    p.write_text(json.dumps(cfg, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"[{job.name}] glas pomaknut na usne: voice_advance {want:.3f}", flush=True)
    return True


def measure(job: Path) -> None:
    for extra in (("sheets", "out.mp4"), ("sync", "config.json"), ("cuts", "config.json")):
        try:
            run_editor(job, *extra, log=job / "work" / "render.log", timeout=1800)
        except RuntimeError as exc:  # an older editor without these commands must not fail a good render
            print(f"[{job.name}] {extra[0]} nije izmjeren: {exc}", flush=True)


def next_stage(job: Path) -> str | None:
    """The first stage whose output is missing, chosen from artifacts so a restart never repeats work."""
    if not (job / "src.mp4").exists():
        return "prepare"
    if not (job / "work" / "tr.json").exists() or not (job / "work" / "sheet_start.png").exists():
        return "analyze"
    if series.is_package(job):
        return "split"
    if not (job / "work" / "candidates.png").exists():
        return "candidates"
    if not (job / "decision.json").exists():
        return "hermes"
    cfg, out = job / "config.json", job / "out.mp4"
    if cfg.exists() and (not out.exists() or out.stat().st_mtime < cfg.stat().st_mtime):
        # A render is longer than one Hermes session may live, so the session writes the config and the
        # worker renders it. A config written after the last render (a revision, a repair) renders again.
        return "render"
    return None


def state_of(con, job: Path) -> str | None:
    return (db.get_job(con, job.name) or {}).get("state")


def stage_failed(job: Path, con, stage: str, exc: Exception, again: str | None = None) -> str:
    """A stage that throws is tried again later (RETRIED, with BACKOFF_S), then the job is failed.
    again: the state it goes on from, when that is not the stage itself."""
    attempts = int((db.get_job(con, job.name) or {}).get("attempts") or 0) + 1
    msg = f"{stage}: {exc}"[:500]
    if stage in RETRIED and attempts <= len(BACKOFF_S):
        wait = BACKOFF_S[attempts - 1]
        when = (dt.datetime.now(dt.timezone.utc) + dt.timedelta(seconds=wait)).isoformat(timespec="seconds")
        db.set_state(con, job.name, again or stage, hold_reason=msg, attempts=attempts, next_try_at=when)
        print(f"[{job.name}] {stage} failed ({attempts}. put), novi pokušaj za {wait} s: {exc}", flush=True)
        return "retry"
    transition(con, job.name, "failed", hold_reason=msg, attempts=attempts)
    print(f"[{job.name}] failed: {exc}", flush=True)
    return "failed"


def decision_ok(job: Path, con) -> bool:
    """The gate reads the decision before the render, which takes about an hour: a word that is not Croatian or a missing
    title goes back to Hermes at once (features/04_edit.feature "A wrong decision does not cost a render"). This one
    extra session is not the second chance the finished video has. False: the job was held or is no longer ours."""
    from . import gate
    env = dict(config.load())
    env["scripts"] = list(manifest_of(job).get("scripts") or [])
    marker, target = job / "work" / "precheck.json", versions.latest(job) + 1

    def reasons() -> list[str]:
        cfg, dec = (json.loads((job / n).read_text(encoding="utf-8")) for n in ("config.json", "decision.json"))
        return gate.check_decision(job, cfg, dec, env)

    try:
        asked = json.loads(marker.read_text(encoding="utf-8")).get("version") == target
    except (OSError, ValueError):
        asked = False
    why = reasons()
    if not asked and not any(w.startswith(gate.HOLD) for w in why):
        why += gate.doubts(job, env)        # an opinion of the model: Hermes answers it once, it never holds a video
    if not why:
        return True
    if not asked and not any(w.startswith(gate.HOLD) for w in why):
        print(f"[{job.name}] odluka ide natrag Hermesu prije slaganja: {'; '.join(why)[:400]}", flush=True)
        try:
            write_task(job, "\n".join(why))
            db.set_state(con, job.name, "hermes")
            hermes(job, con)
        except Exception as exc:  # noqa: BLE001 - the worker keeps going for other jobs
            transition(con, job.name, "failed", hold_reason=f"hermes: {exc}"[:500])
            return False
        if state_of(con, job) != "hermes":
            return False                     # it held the job, or wrote nothing new
        marker.write_text(json.dumps({"version": target, "reasons": why}, ensure_ascii=False), encoding="utf-8")
        why = reasons()
        if not why:
            return True
    transition(con, job.name, "held", hold_reason="; ".join(why)[:500])
    return False


def advance(job: Path, con) -> str | None:
    """Run stages until Hermes has ended the job (submit or hold), or the job is held, failed or waits to retry."""
    if state_of(con, job) == "gate":
        # The video is rendered and the vision model did not answer (send.submit): ask again, nothing else is repeated.
        from . import send
        send.submit(job, con)
        return state_of(con, job)
    if state_of(con, job) == "rerender":
        # Mom's changes that code makes exactly (D23, pipeline/changes.py): no Hermes session. Render (the final
        # mix only when config says mix_only), then the gate and the mail as the next version, like any job.
        try:
            run_stage("render", job, con)
        except Exception as exc:  # noqa: BLE001 - the worker keeps going for other jobs
            return stage_failed(job, con, "render", exc, again="rerender")
        cfg_path = job / "config.json"
        cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
        if cfg.pop("mix_only", None) is not None:  # one fast render; the next full one must not reuse old layers
            cfg_path.write_text(json.dumps(cfg, ensure_ascii=False, indent=1), encoding="utf-8")
        from . import send
        send.submit(job, con)
        return state_of(con, job)
    if state_of(con, job) == "revise":
        # A new version was asked for on the review page (D16, from Jure or from mom through the link in the
        # mail): one new session, the corrections in task.md.
        try:
            write_task(job)
            hermes(job, con)
        except Exception as exc:  # noqa: BLE001 - the worker keeps going for other jobs
            transition(con, job.name, "failed", hold_reason=f"hermes (nova verzija): {exc}"[:500])
            return "failed"
        if state_of(con, job) != "revise":
            return state_of(con, job)  # the session held the job, or hermes() did because nothing was rewritten
        # hermes() left `revise` untouched, which means THIS session rewrote decision.json and config.json
        # (decision D3). Leave `revise` now, or the next pass starts yet another session and never renders;
        # the loop below renders the newer config, runs the gate and mails it as the next version.
        db.set_state(con, job.name, "hermes")
    if state_of(con, job) == "needs_fix":
        # Exactly one repair session gets the original gate reasons in its task.md.
        reasons_path = job / "work" / "gate_reasons.json"
        reasons = "\n".join(json.loads(reasons_path.read_text(encoding="utf-8"))) if reasons_path.exists() else ""

        def stamp(p: Path) -> float | None:
            return p.stat().st_mtime if p.exists() else None

        before = {n: stamp(job / n) for n in ("decision.json", "config.json")}
        try:
            write_task(job, reasons)
            hermes(job, con)
        except Exception as exc:  # noqa: BLE001 - the worker keeps going for other jobs
            transition(con, job.name, "failed", hold_reason=f"hermes: {exc}"[:500])
            return "failed"
        if state_of(con, job) != "needs_fix":
            return state_of(con, job)  # the session held the job, or submitted it itself in a chat run
        if not all(stamp(job / n) is not None and stamp(job / n) != before[n] for n in before):
            transition(con, job.name, "held",
                       hold_reason=("druga Hermes sesija nije poslala ispravljen video. Razlozi gatea: " + reasons)[:500])
            return state_of(con, job)
        # Decision D3: the repair session wrote a new decision and config and stopped, it never submits. Holding
        # it as unsent threw every good repair away; render it here and give it to the gate once more. The state
        # stays `needs_fix` for that gate, so a second refusal holds the job instead of starting a third session.
        try:
            run_stage("render", job, con)
        except Exception as exc:  # noqa: BLE001 - the worker keeps going for other jobs
            return stage_failed(job, con, "render", exc)
        db.set_state(con, job.name, "needs_fix")
        from . import send
        send.submit(job, con)
        return state_of(con, job)
    while True:
        stage = next_stage(job)
        if stage is None:
            if (job / "out.mp4").exists() and (job / "config.json").exists():
                # Everything is there and rendered: the worker runs the gate and mails it, so a job
                # finishes without anybody watching.
                from . import send
                send.submit(job, con)
                return state_of(con, job)
            # Hermes' decision is there but the job was never sent: the worker stopped after the session.
            transition(con, job.name, "held",
                       hold_reason="posao je stao nakon Hermesove odluke i nije poslan; pogledaj i pokreni mamactl retry")
            return "held"
        if stage == "render" and not decision_ok(job, con):
            return state_of(con, job)
        print(f"[{job.name}] {stage}", flush=True)
        try:
            run_stage(stage, job, con)
        except Exception as exc:  # noqa: BLE001 - the worker keeps going for other jobs
            return stage_failed(job, con, stage, exc)
        db.set_state(con, job.name, state_of(con, job), attempts=0, next_try_at=None)
        if stage == "split":
            return state_of(con, job)      # its parts are jobs of their own now, or it is held
        if stage == "hermes":
            st = state_of(con, job)
            if st in ("held", "failed", "needs_fix", "done", "checked"):
                return st  # the session stopped the job itself, or the gate needs one repair
            # The session decided and stopped (decision D3): the loop goes on to the render, the gate and
            # the mail, so a job finishes without anybody typing.


def retry(job: Path, con, from_stage: str | None = None) -> tuple[str, list[str]]:
    """`mamactl retry`: run the job again from a stage. Outputs of that stage and every later one are moved
    into retry_<time>/ in the job folder (nothing is deleted), and the worker takes the job from there."""
    stage = from_stage or next_stage(job) or "hermes"
    if stage == "split":      # a series package that was held: decide again, nothing to move aside
        db.set_state(con, job.name, "received", hold_reason=None, attempts=0, next_try_at=None)
        return stage, []
    if stage not in ORDER:
        raise SystemExit(f"unknown stage {stage}; use {', '.join(ORDER)}")
    keep = job / ("retry_" + dt.datetime.now(dt.timezone.utc).strftime("%Y%m%d_%H%M%S"))
    moved: list[str] = []
    for s in ORDER[ORDER.index(stage):]:
        for rel in OUTPUTS[s] + (["config.json"] if s == "candidates" else []):
            src = job / rel
            if src.exists():
                dest = keep / rel
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.move(str(src), str(dest))
                moved.append(rel)
    db.set_state(con, job.name, "received", hold_reason=None, attempts=0, next_try_at=None)
    return stage, moved


PING_EVERY_S = 300
STUCK_AFTER_S = 3 * 3600   # longer than any stage, Hermes included


def _pinger(beat: list) -> None:
    """Decision D20: ping Healthchecks every 5 minutes while the worker loop is alive. A long Hermes session
    keeps pinging; a loop that has not come round for 3 hours stops, and Healthchecks mails Jure."""
    import time
    from .notify import healthcheck
    while True:
        if time.monotonic() - beat[0] < STUCK_AFTER_S:
            healthcheck(config.load())
        time.sleep(PING_EVERY_S)


def worker(data: Path, con, once: bool = False, every: int = 60) -> None:
    """Advance every job that is not finished yet. --once is one pass, used by tests and by hand."""
    import threading
    import time
    from .lock import WorkerLock
    lock = WorkerLock(data)
    if not lock.take():
        print("drugi radnik već radi na ovoj mapi", flush=True)
        if once:
            return
        raise SystemExit(1)   # systemd tries again in 10 s; the lock is free as soon as the other one ends
    beat = [time.monotonic()]
    if not once:
        threading.Thread(target=_pinger, args=(beat,), name="healthcheck", daemon=True).start()
    while True:
        beat[0] = time.monotonic()
        marks = ",".join("?" * len(ACTIVE))
        rows = con.execute(f"SELECT id, next_try_at FROM jobs WHERE state IN ({marks}) ORDER BY created_at",
                           ACTIVE).fetchall()
        progressed = False
        for r in rows:
            job = data / "jobs" / r["id"]
            if not (job / "package" / "manifest.json").exists():
                continue
            if r["next_try_at"] and r["next_try_at"] > db.now():
                continue  # a failed stage waits for its next try
            advance(job, con)
            progressed = True
        if once or not progressed:
            if once:
                lock.release()
                return
            time.sleep(every)
