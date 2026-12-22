"""What is where in one version of a video (Block 7.2, decision D23): the map mom's "Moji videi" screen reads.

The editor already writes every time the screen needs: plan.json (where the hook ends, where the booking card
starts, the length), captions.json (every word with its output time), graphics.json (which graphics were drawn and
when, E22) and config.json (title, overlays). This module only reads them from versions/vN/ and turns them into
zones in output seconds, so the screen offers "Naslov" only while the title is on screen, "Grafika" only while a
graphic is, and the sentence she is saying when she pauses, instead of every button everywhere.

    zones(job, n) -> {"duration", "zones": [{"kind", "from", "to", ...}], "words": [...]}
    here(m, t)    -> the zones at second t, most specific first
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from . import versions

NAME_TAG_S = 5.0       # the editor shows her name tag for 5 s after the hook (E13)
SENTENCE_PAD = (0.15, 0.35)  # a sentence zone starts a little before its first word and ends after its last
ORDER = ("title", "graphic", "image", "card", "name", "sentence")  # most specific first in here()


def _load(p: Path, default):
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def sentences(words: list[dict]) -> list[dict]:
    """Her words grouped into sentences by their final punctuation; a sentence keeps its word indexes."""
    out, cur = [], []
    for i, w in enumerate(words):
        cur.append(i)
        if re.search(r"[.?!…]$", str(w.get("w", "")).strip().rstrip("\"“”„")):
            out.append(cur)
            cur = []
    if cur:
        out.append(cur)
    res = []
    for idx in out:
        a, b = words[idx[0]], words[idx[-1]]
        res.append({"kind": "sentence", "from": round(max(0.0, a["s"] - SENTENCE_PAD[0]), 2),
                    "to": round(b["e"] + SENTENCE_PAD[1], 2), "text": " ".join(words[i]["w"] for i in idx),
                    "words": [idx[0], idx[-1]]})
    return res


def _graphic_text(g: dict) -> str:
    if g.get("kind") in ("list", "steps"):
        return ", ".join(str(i.get("text", "")) for i in g.get("items", []))
    if g.get("kind") == "compare":
        return f"{g.get('left', {}).get('big', '')} {g.get('sign', '')} {g.get('right', {}).get('big', '')}".strip()
    if g.get("kind") == "number":
        return f"{g.get('big', '')} {g.get('unit', '')} {g.get('text', '')}".strip()
    return str(g.get("text", ""))


def zones(job: Path, n: int | None = None) -> dict:
    """The map of version n (the latest when None). Missing files give fewer zones, never an error: a version
    from before E22 has no graphics.json, so it simply offers no graphic."""
    n = n or versions.latest(job)
    d = versions.root(job) / f"v{n}"
    cfg = _load(d / "config.json", {})
    plan = _load(d / "plan.json", {})
    words = _load(d / "captions.json", [])
    drawn = _load(d / "graphics.json", {}).get("drawn", [])
    dur = float(plan.get("duration") or 0)
    z: list[dict] = []
    intro_end = plan.get("intro_end")
    if cfg.get("title") and intro_end:
        z.append({"kind": "title", "from": 0.0, "to": round(float(intro_end), 2), "text": cfg.get("title", ""),
                  "sub": cfg.get("subtitle", "")})
    if intro_end is not None and cfg.get("name_tag", True) is not False:
        z.append({"kind": "name", "from": round(float(intro_end), 2), "to": round(float(intro_end) + NAME_TAG_S, 2)})
    specs = cfg.get("graphics") or []
    for g in drawn:
        k = int(g.get("graphic", 0))
        spec = specs[k - 1] if 0 < k <= len(specs) else {}
        z.append({"kind": "graphic", "from": round(float(g["t0"]), 2), "to": round(float(g["t0"]) + float(g["dur"]), 2),
                  "n": k, "type": g.get("kind", spec.get("kind")), "text": _graphic_text(spec)})
    for i, o in enumerate(cfg.get("overlays") or []):
        if "t0" in o and "dur" in o:
            z.append({"kind": "image", "from": round(float(o["t0"]), 2), "to": round(float(o["t0"]) + float(o["dur"]), 2),
                      "n": i + 1})
    if plan.get("card") is not None and dur:
        z.append({"kind": "card", "from": round(float(plan["card"]), 2), "to": round(dur, 2)})
    z += sentences(words)
    return {"version": n, "duration": dur, "zones": z, "words": words}


def here(m: dict, t: float) -> list[dict]:
    """The zones under second t, most specific first (a graphic before the sentence she is saying under it)."""
    at = [z for z in m.get("zones", []) if z["from"] <= t <= z["to"]]
    return sorted(at, key=lambda z: ORDER.index(z["kind"]) if z["kind"] in ORDER else len(ORDER))
