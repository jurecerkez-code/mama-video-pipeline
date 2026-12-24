"""A series: one package from mom, N videos (Block 2.5; features/02_script.feature; decision D26).

The package is prepared and transcribed once as one job, like any other. Then this module decides which clips are part 1,
part 2 and so on, and makes one ordinary job per part (`<package>-1`, `<package>-2`, ...). From there every part is its
own video with the path every video has: Hermes, render, gate, versions, mom's changes, retention. The package job itself
ends in state `parts`; mom never sees it.

Who decides, from sure to less sure:
1. One text per part (she linked them, or one text with headings like "Dio 2"): each clip goes to the text it says.
2. No texts and exactly as many talking clips as parts, each about something else: one clip each, in recording order.
3. Everything else, also one long take that holds several parts: the model reads the transcripts and answers with clip or
   sentence numbers. Its answer counts only when it is complete: N parts, nothing twice, nothing silently left out.
When that fails the job is held with what each clip says, and `mamactl split <job> "1,2 3 4"` does it by hand.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
from pathlib import Path

from . import db, llm

WORD = re.compile(r"[a-zčćđšž]{4,}")
SURE = 0.30        # share of a clip's words that must be in its part's text ...
CLEAR = 1.4        # ... and this many times more than in the next best one
SAME = 0.55        # two clips that share this much are takes of the same thing


class CannotSplit(RuntimeError):
    """The recording does not fall into the parts she chose; the text says what was found, for Jure."""


def is_package(job: Path) -> bool:
    """The job that holds the whole series: not one of its parts, and more than one part."""
    try:
        m = json.loads((job / "package" / "manifest.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False
    return m.get("kind") == "series" and not m.get("part") and int(m.get("parts") or 1) > 1


def label(m: dict) -> str:
    """"PROBAVA 2/4", the small sign on every part. Empty for anything that is not a part of a series."""
    if m.get("kind") != "series" or not m.get("part"):
        return ""
    return f"{(m.get('name') or 'dio').strip().upper()} {m['part']}/{m['parts']}"


def put_label(job: Path) -> bool:
    """The label is a fact, not a decision, so code writes it into config.json: above the banner and, for the first
    seconds, above the hook. Returns whether config.json changed."""
    m = json.loads((job / "package" / "manifest.json").read_text(encoding="utf-8"))
    text, p = label(m), job / "config.json"
    if not text or not p.exists():
        return False
    cfg = json.loads(p.read_text(encoding="utf-8"))
    was = json.dumps(cfg, sort_keys=True)
    cfg["series"] = text
    it = cfg.get("intro")
    if isinstance(it, dict):
        other = [t for t in it.get("tags") or [] if not re.search(r"\d+\s*/\s*\d+\s*$", str(t.get("text", "")))]
        it["tags"] = other + [{"text": text, "x": 540, "y": int(it.get("y", 860)) - 110, "color": "black", "size": 40}]
    if json.dumps(cfg, sort_keys=True) == was:
        return False
    p.write_text(json.dumps(cfg, ensure_ascii=False, indent=1), encoding="utf-8")
    return True


# ---------------------------------------------------------------- what was said, and where
def clips_said(job: Path) -> list[dict]:
    """[{n, name, s, e, text}] for every clip in the order they were joined (work/clips.json, written by prepare)."""
    clips = json.loads((job / "work" / "clips.json").read_text(encoding="utf-8"))
    words = [w for seg in json.loads((job / "work" / "tr.json").read_text(encoding="utf-8")) for w in seg["words"]]
    return [{**c, "text": " ".join(w["w"] for w in words if c["s"] <= (w["s"] + w["e"]) / 2 < c["e"])} for c in clips]


def sentences_said(job: Path) -> list[dict]:
    """[{n, s, e, text}]: the transcript as sentences, for a take that holds more than one part."""
    words = [w for seg in json.loads((job / "work" / "tr.json").read_text(encoding="utf-8")) for w in seg["words"]]
    out, cur = [], []
    for i, w in enumerate(words):
        cur.append(w)
        gap = words[i + 1]["s"] - w["e"] if i + 1 < len(words) else 99
        if w["w"].rstrip("\"“")[-1:] in ".?!" or gap > 1.5:
            out.append({"n": len(out) + 1, "s": cur[0]["s"], "e": cur[-1]["e"], "text": " ".join(x["w"] for x in cur)})
            cur = []
    return out


def stems(text: str) -> set[str]:
    """Beginnings of the longer words: Croatian endings change, "crijeva" and "crijevima" are the same word here."""
    return {w[:5] for w in WORD.findall(text.lower())}


def _share(a: set[str], b: set[str]) -> float:
    return len(a & b) / max(1, len(a))


def by_headings(text: str, n: int) -> list[str] | None:
    """One text for all parts, cut at its own headings ("Dio 1", "1. dio", "PRVI DIO", "2)"). None without exactly n."""
    names = {"prvi": 1, "drugi": 2, "treći": 3, "četvrti": 4, "peti": 5, "šesti": 6, "sedmi": 7, "osmi": 8}
    head = re.compile(r"^\s*(?:(?:dio|part|video|epizoda|tekst)\s*(\d)\b|(\d)\s*\.?\s*(?:dio|part|video|epizoda|tekst)\b|"
                      r"(" + "|".join(names) + r")\s+(?:dio|video)\b|(\d)\s*[.):]\s*)", re.I)
    cuts = []
    lines = text.splitlines()
    for i, ln in enumerate(lines):
        m = head.match(ln)
        if m:
            k = names[m[3].lower()] if m[3] else int(m[1] or m[2] or m[4])
            if k == len(cuts) + 1:
                cuts.append((i, ln[m.end():].lstrip(" .:-").rstrip()))
    if len(cuts) != n:
        return None
    ends = [c[0] for c in cuts[1:]] + [len(lines)]
    parts = ["\n".join([rest] + lines[i + 1:e]).strip() for (i, rest), e in zip(cuts, ends)]
    return parts if all(parts) else None


def part_texts(m: dict, prilozi: Path) -> tuple[list[str] | None, str]:
    """(her text for every part, or None; the one text for all parts). Text in an attached file counts like typed text."""
    n = int(m["parts"])
    linked: dict[int, list[str]] = {}
    loose = []
    for a in m.get("attachments") or []:
        p = prilozi / (Path(a["name"]).stem + ".txt")
        if p.exists():
            t = p.read_text(encoding="utf-8", errors="ignore").strip()
            (linked.setdefault(int(a["part"]), []) if a.get("part") else loose).append(t)
    scripts = list(m.get("scripts") or [])
    if m.get("scripts_combined") or len(scripts) != n:
        loose = [s for s in scripts if s.strip()] + loose
    else:
        for i, s in enumerate(scripts, 1):
            if s.strip():
                linked.setdefault(i, []).insert(0, s)
    if len(linked) == n:
        return ["\n\n".join(linked[i]) for i in range(1, n + 1)], ""
    all_text = "\n\n".join(loose + ["\n\n".join(v) for v in linked.values()])
    return by_headings(all_text, n), all_text


# ---------------------------------------------------------------- the decision
def by_texts(clips: list[dict], texts: list[str]) -> list[list[int]] | None:
    """Every talking clip to the part whose text it says; None when one is not clear or a part stays empty."""
    want = [stems(t) for t in texts]
    parts: list[list[int]] = [[] for _ in texts]
    for c in clips:
        have = stems(c["text"])
        if len(have) < 3:
            continue
        score = sorted(((_share(have, w), k) for k, w in enumerate(want)), reverse=True)
        if score[0][0] < SURE or (len(score) > 1 and score[0][0] < CLEAR * score[1][0]):
            return None
        parts[score[0][1]].append(c["n"])
    return parts if all(parts) else None


def by_count(clips: list[dict], n: int) -> list[list[int]] | None:
    talk = [c for c in clips if len(stems(c["text"])) >= 3]
    if len(talk) != n:
        return None
    s = [stems(c["text"]) for c in talk]
    if any(min(_share(a, b), _share(b, a)) > SAME for i, a in enumerate(s) for b in s[i + 1:]):
        return None      # two takes of the same part
    return [[c["n"]] for c in talk]


PROMPT = """A Croatian nutritionist recorded a series of {n} short videos in one sitting. Below is what she says, numbered.
Decide which {unit}s make up part 1, part 2, up to part {n}. Every part is about its own topic and is a whole video.
{rule}
{texts}
What she says, in recording order:
{said}

JSON: {{"parts": [[numbers of part 1], [numbers of part 2], ...], "left_out": [numbers in no part, only a test, a false start or a worse take], "problem": "empty, or one Croatian sentence when this does not make {n} parts"}}"""


def by_model(units: list[dict], n: int, unit: str, text: str, env: dict) -> tuple[list[list[int]], list[int]]:
    numbers = {u["n"] for u in units}
    must = {u["n"] for u in units if len(stems(u["text"])) >= 3}

    def valid(d: dict) -> None:
        if str(d.get("problem") or "").strip() and len(d.get("parts") or []) != n:
            return
        parts, out = [[int(x) for x in p] for p in d["parts"]], [int(x) for x in d.get("left_out") or []]
        flat = [x for p in parts for x in p]
        if len(parts) != n or not all(parts):
            raise ValueError(f"there must be exactly {n} parts and none may be empty")
        if len(flat) != len(set(flat)) or not set(flat) <= numbers:
            raise ValueError("a number is used twice or does not exist")
        if must - set(flat) - set(out):
            raise ValueError(f"these are in no part and not in left_out: {sorted(must - set(flat) - set(out))}")
        if unit == "sentence" and any(p != list(range(p[0], p[-1] + 1)) for p in parts):
            raise ValueError("a part must be one run of sentences without a hole")

    rule = ("A part may have several clips; keep recording order inside a part." if unit == "clip" else
            "Each part is one unbroken run of sentences. Greetings that open a topic belong to that topic.")
    said = "\n".join(f"{u['n']}. {u['text'] or '(no speech)'}" for u in units)
    d = llm.ask(PROMPT.format(n=n, unit=unit, rule=rule, said=said,
                              texts=f"Her own text for all parts:\n{text}\n" if text.strip() else ""), env, valid)
    if str(d.get("problem") or "").strip() and len(d.get("parts") or []) != n:
        raise CannotSplit(str(d["problem"])[:300])
    return [[int(x) for x in p] for p in d["parts"]], [int(x) for x in d.get("left_out") or []]


def found(clips: list[dict]) -> str:
    return "; ".join(f"snimka {c['n']}: \"{' '.join(c['text'].split()[:9]) or 'bez govora'}\"" for c in clips)


def decide(job: Path, env: dict) -> dict:
    """{"unit": "clip" or "sentence", "parts": [[n, ...], ...], "texts": [...], "how": ..., "left_out": [...]}"""
    m = json.loads((job / "package" / "manifest.json").read_text(encoding="utf-8"))
    n = int(m["parts"])
    clips = clips_said(job)
    texts, all_text = part_texts(m, job / "package" / "prilozi")
    plan = {"unit": "clip", "texts": texts or [""] * n, "left_out": []}
    if texts and (parts := by_texts(clips, texts)):
        return {**plan, "parts": parts, "how": "texts"}
    if not texts and not all_text.strip() and (parts := by_count(clips, n)):
        return {**plan, "parts": parts, "how": "count"}
    talk = [c for c in clips if len(stems(c["text"])) >= 3]
    unit = "clip" if len(talk) >= n else "sentence"
    units = clips if unit == "clip" else sentences_said(job)
    text = "\n\n".join(f"Part {i}: {t}" for i, t in enumerate(texts, 1)) if texts else all_text
    if len(units) < n:
        raise CannotSplit(f"serijal ima {n} dijela, a u snimci je premalo govora. {found(clips)}")
    try:
        parts, out = by_model(units, n, unit, text, env)
    except llm.ModelUnavailable as exc:
        raise CannotSplit(f"ne znam koja snimka ide u koji dio ({exc}). {found(clips)}") from exc
    except CannotSplit as exc:
        raise CannotSplit(f"{exc} {found(clips)}") from exc
    if not texts and all_text.strip():
        plan["texts"] = _paragraphs_for(units, parts, all_text)
    return {**plan, "unit": unit, "parts": parts, "left_out": out, "how": "model"}


def _paragraphs_for(units: list[dict], parts: list[list[int]], text: str) -> list[str]:
    """One text without headings: every paragraph goes to the part that says most of it."""
    said = [stems(" ".join(u["text"] for u in units if u["n"] in p)) for p in parts]
    out: list[list[str]] = [[] for _ in parts]
    for para in [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]:
        s = stems(para)
        best = max(range(len(parts)), key=lambda k: _share(s, said[k]))
        if _share(s, said[best]) >= SURE:
            out[best].append(para)
    return ["\n\n".join(p) for p in out]


# ---------------------------------------------------------------- the parts become jobs
def _give(src: Path, dest: Path) -> None:
    """The same clip in the part's folder without a second copy on the disk. Clips are only ever read."""
    if dest.exists():
        return
    try:
        os.link(src, dest)
    except OSError:
        shutil.copy2(src, dest)


def _with_silent_neighbours(clips: list[dict], parts: list[list[int]], left_out: list[int]) -> list[list[int]]:
    """A clip without speech (hands, a plate) goes with the clip recorded before it, so no picture is lost."""
    where = {x: k for k, p in enumerate(parts) for x in p}
    last = where.get(min(where), 0)
    for c in clips:
        if c["n"] in where:
            last = where[c["n"]]
        elif c["n"] not in left_out and len(stems(c["text"])) < 3:
            where[c["n"]] = last
    return [sorted(x for x, k in where.items() if k == i) for i in range(len(parts))]


def make_parts(job: Path, con, plan: dict) -> list[str]:
    """One job per part, in state `received`. Safe to repeat: a part that is there is left alone."""
    m = json.loads((job / "package" / "manifest.json").read_text(encoding="utf-8"))
    pkg, row = job / "package", db.get_job(con, job.name) or {}
    made, clips = [], clips_said(job)
    parts = _with_silent_neighbours(clips, plan["parts"], plan.get("left_out") or []) if plan["unit"] == "clip" else plan["parts"]
    sent = {u["n"]: u for u in sentences_said(job)} if plan["unit"] == "sentence" else {}
    for k, numbers in enumerate(parts, 1):
        pid = f"{job.name}-{k}"
        home, tmp = job.parent / pid, job.parent / f".{pid}.part"
        if not (home / "package" / "manifest.json").exists():
            shutil.rmtree(tmp, ignore_errors=True)
            (tmp / "package").mkdir(parents=True)
            if plan["unit"] == "clip":
                mine = [next(x for x in m["clips"] if x["name"] == clips[i - 1]["name"]) for i in numbers]
                for c in mine:
                    _give(pkg / c["name"], tmp / "package" / c["name"])
            else:
                mine = [_cut_take(job, tmp / "package" / f"dio_{k}.mp4", sent, numbers)]
            child = {x: v for x, v in m.items() if x not in ("scripts_combined", "attachments", "clips", "scripts")}
            # Typed text is her script, and the gate measures how much of it she says. Text from a file is not: it may hold
            # notes too, so it goes where files go and Hermes reads it like any attachment.
            filed = bool(m.get("attachments"))
            child.update(package_id=pid, part=k, scripts=["" if filed else plan["texts"][k - 1]], clips=mine)
            if filed and plan["texts"][k - 1]:
                (tmp / "package" / "prilozi").mkdir()
                (tmp / "package" / "prilozi" / f"dio_{k}.txt").write_text(plan["texts"][k - 1], encoding="utf-8")
            (tmp / "package" / "manifest.json").write_text(json.dumps(child, ensure_ascii=False, indent=2), encoding="utf-8")
            (tmp / "package" / "skripta.txt").write_text(child["scripts"][0], encoding="utf-8")
            shutil.rmtree(home, ignore_errors=True)
            os.replace(tmp, home)
        con.execute("INSERT OR IGNORE INTO jobs(id, package_id, video_index, state, mode, created_at, updated_at) "
                    "VALUES(?,?,?,?,?,?,?)", (pid, row.get("package_id") or job.name, k, "received", row.get("mode") or "shadow",
                                              db.now(), db.now()))
        made.append(pid)
    con.commit()
    return made


def _cut_take(job: Path, dest: Path, sent: dict[int, dict], numbers: list[int]) -> dict:
    """Part of one long take as its own clip: from the middle of the pause before its first sentence to the middle of the
    pause after its last one, at most 1.5 s of air on each side."""
    s, e = sent[numbers[0]]["s"], sent[numbers[-1]]["e"]
    before, after = sent.get(numbers[0] - 1), sent.get(numbers[-1] + 1)
    a = max(0.0, s - 1.5, (before["e"] + s) / 2 if before else 0.0)
    b = min(e + 1.5, (after["s"] + e) / 2) if after else e + 1.5
    r = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-ss", f"{a:.3f}", "-t", f"{b - a:.3f}", "-i", str(job / "src.mp4"),
                        "-c:v", "libx264", "-crf", "14", "-preset", "veryfast", "-c:a", "aac", "-aac_pns", "0", "-aac_tns", "0",
                        "-b:a", "256k", str(dest)], capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError("ne mogu izrezati dio serijala: " + r.stderr[-300:])
    return {"name": dest.name, "size": dest.stat().st_size, "sha256": "", "recorded_at": "", "from_take": True}


def by_hand(job: Path, text: str) -> dict:
    """`mamactl split <job> "1,2 3 4"`: clip numbers of part 1, part 2 and part 3."""
    m = json.loads((job / "package" / "manifest.json").read_text(encoding="utf-8"))
    n, clips = int(m["parts"]), clips_said(job)
    try:
        parts = [[int(x) for x in p.split(",") if x] for p in text.split()]
    except ValueError as exc:
        raise CannotSplit("napiši brojeve snimaka, npr. \"1,2 3 4,5\"") from exc
    flat = [x for p in parts for x in p]
    if len(parts) != n or not all(parts) or len(flat) != len(set(flat)) or not set(flat) <= {c["n"] for c in clips}:
        raise CannotSplit(f"trebam {n} dijela, svaki s barem jednom snimkom od 1 do {len(clips)}, nijednu dvaput. {found(clips)}")
    texts, _ = part_texts(m, job / "package" / "prilozi")
    return {"unit": "clip", "parts": parts, "texts": texts or [""] * n, "left_out": [], "how": "hand"}


def children(con, job_id: str) -> list[dict]:
    return [dict(r) for r in con.execute("SELECT * FROM jobs WHERE package_id=? AND video_index>0 ORDER BY video_index", (job_id,))]
