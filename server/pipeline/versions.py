"""Versions of one job's video (decision D16): every video that passed the gate is kept as versions/vN/.

A version holds what made it and what came out: config.json and decision.json (the timeline and the
decisions), work/plan.json and work/captions.json (the timeline as data, editor change E4), out.mp4, and
meta.json with when, who and why. Any earlier cut can be watched again and compared with the next one until mom
downloads the newest one: that is her yes, and then the older ones go (`keep_newest`, decision D25). What made them
(config.json, decision.json, meta.json, a few kB) stays in versions/history/vN/, so what she corrected can still be
learned from. The big full quality copy out_hd.mp4 of older versions goes even earlier (E28). When she took it is written in
versions/taken.json: from then on the server needs much less of this video (retention.py).
"""
from __future__ import annotations

import datetime as dt
import json
import os
import shutil
from pathlib import Path

# work/graphics.json and work/audio.json since 21 Dec (D23): mom's screen reads where each graphic was drawn, and the
# health report reads how clean the voice was
FILES = ("config.json", "decision.json", "work/plan.json", "work/captions.json", "work/first_frame.png", "out.mp4",
         "work/graphics.json", "work/audio.json", "out_hd.mp4")
HD_KEEP = 2   # the full quality file (E28, about 100 MB) stays for the newest versions only; out.mp4 stays for all


def root(job: Path) -> Path:
    return job / "versions"


def numbers(job: Path) -> list[int]:
    r = root(job)
    if not r.is_dir():
        return []
    return sorted(int(p.name[1:]) for p in r.iterdir() if p.is_dir() and p.name[1:].isdigit() and p.name[0] == "v")


def latest(job: Path) -> int:
    n = numbers(job)
    return n[-1] if n else 0


def good(job: Path) -> int:
    """The newest finished version. A video the gate stopped is kept as a version too, once Jure pins a correction to it, so that the
    correction has something to point at; mom never sees that one, and it does not keep a stopped job alive (retention.py)."""
    return max((n for n in numbers(job) if not meta(job, n).get("held")), default=0)


def held_back(job: Path, state: str | None) -> bool:
    """out.mp4 is a video the gate stopped and no version holds yet: only the review page shows it."""
    out, prev = job / "out.mp4", root(job) / f"v{latest(job)}" / "out.mp4"
    return state == "held" and out.is_file() and not (prev.is_file() and prev.stat().st_size == out.stat().st_size and _same(prev, out))


def meta(job: Path, n: int) -> dict:
    p = root(job) / f"v{n}" / "meta.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {"n": n}


def _place(src: Path, dest: Path) -> None:
    """Always a real copy, never a hard link: Hermes rewrites config.json in place, which would silently change a linked
    version too. Only the full quality file moves: nothing reads it outside its version, and it is 100 MB and more."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    if src.name == "out_hd.mp4":
        os.replace(src, dest)
    else:
        shutil.copy2(src, dest)


def save(job: Path, note: str, by: str = "hermes", feedback: list[str] | None = None, held: bool = False) -> int:
    """Keep the current out.mp4 and what made it as the next version. Returns its number.

    Saving the same out.mp4 twice (a repeated submit) returns the existing version instead of a copy. A held one that Jure approves
    after all is an ordinary version from then on."""
    out = job / "out.mp4"
    if not out.exists():
        raise FileNotFoundError(f"{out} does not exist")
    last = latest(job)
    if last:
        prev = root(job) / f"v{last}" / "out.mp4"
        if prev.exists() and prev.stat().st_size == out.stat().st_size and _same(prev, out):
            (job / "out_hd.mp4").unlink(missing_ok=True)
            m = meta(job, last)
            if m.pop("held", False) and not held:
                (root(job) / f"v{last}" / "meta.json").write_text(json.dumps({**m, "note": note, "by": by}, ensure_ascii=False, indent=1), encoding="utf-8")
            return last
    n = last + 1
    d = root(job) / f"v{n}"
    tmp = root(job) / f".v{n}.part"
    if tmp.exists():
        shutil.rmtree(tmp)
    for rel in FILES:
        src = job / rel
        if src.exists():
            _place(src, tmp / Path(rel).name)
    plan = _load(job / "work" / "plan.json")
    (tmp / "meta.json").write_text(json.dumps({
        "n": n,
        "created": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "by": by,
        "note": note,
        "feedback": feedback or [],
        "duration": plan.get("duration"),
        "cuts": plan.get("cuts"),
        **({"held": True} if held else {}),
    }, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(tmp, d)
    for old in numbers(job)[:-HD_KEEP]:
        (root(job) / f"v{old}" / "out_hd.mp4").unlink(missing_ok=True)
    return n


HISTORY = ("config.json", "decision.json", "meta.json")


def take(job: Path, n: int) -> None:
    """She has version n on her laptop."""
    if n == latest(job):
        (root(job) / "taken.json").write_text(json.dumps({"n": n, "at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")}), encoding="utf-8")


def taken_at(job: Path) -> dt.datetime | None:
    """When she took the newest version; None while she has not, also when a newer one came after her download."""
    try:
        d = json.loads((root(job) / "taken.json").read_text(encoding="utf-8"))
        return dt.datetime.fromisoformat(d["at"]) if d["n"] == latest(job) else None
    except (OSError, ValueError, KeyError, TypeError):
        return None


def keep_newest(job: Path, n: int) -> list[int]:
    """Mom downloaded version n, the newest one: the older ones go (D25). Returns the numbers that are gone.

    Nothing goes unless version n's video is really there, and a file that Windows still holds open only waits for
    the next download. The small files that say how a version was made move to versions/history/vN/ first."""
    if n != latest(job) or not best_file(job, n).is_file():
        return []
    gone = []
    for k in numbers(job)[:-1]:
        d, h = root(job) / f"v{k}", root(job) / "history" / f"v{k}"
        try:
            h.mkdir(parents=True, exist_ok=True)
            for name in HISTORY:
                if (d / name).is_file():
                    shutil.copy2(d / name, h / name)
            shutil.rmtree(d)
            gone.append(k)
        except OSError:
            continue
    return gone


def best_file(job: Path, n: int) -> Path:
    """What "Preuzmi video" gives her: the full quality file, or the mailed one where there is none (E28)."""
    d = root(job) / f"v{n}"
    return d / "out_hd.mp4" if (d / "out_hd.mp4").exists() else d / "out.mp4"


def release(job: Path) -> None:
    """Jure lets mom see this video in shadow mode (D24). It covers her later versions of the same video too."""
    root(job).mkdir(parents=True, exist_ok=True)
    (root(job) / "released.json").write_text(json.dumps(
        {"at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")}), encoding="utf-8")


def for_mom(job: Path, mode: str | None) -> bool:
    """In auto every finished video is hers at once; in shadow (D5) only after Jure released it."""
    return mode == "auto" or (root(job) / "released.json").exists()


def _same(a: Path, b: Path) -> bool:
    with open(a, "rb") as fa, open(b, "rb") as fb:
        while True:
            x, y = fa.read(1 << 20), fb.read(1 << 20)
            if x != y:
                return False
            if not x:
                return True


def _load(p: Path) -> dict | list:
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def to_source(job: Path, n: int, t: float) -> dict:
    """Where second t of version n's output comes from: source second, and the words spoken around it.

    This is what turns Jure's "at 0:23 this is wrong" into something Hermes can change in config.json."""
    d = root(job) / f"v{n}"
    plan = _load(d / "plan.json") or {}
    words = _load(d / "captions.json") or []
    src = None
    for seg in plan.get("segments", []):
        if seg["out_s"] <= t <= seg["out_e"]:
            src = round(seg["src_s"] + (t - seg["out_s"]), 2)
            break
    near = [w["w"] for w in words if w["e"] >= t - 1.5 and w["s"] <= t + 1.5]
    return {"src": src, "words": " ".join(near)}
