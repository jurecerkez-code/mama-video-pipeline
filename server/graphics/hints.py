"""E22, 21 Dec: the places in her transcript where a graphic belongs, found by code so Hermes never has to discover them.

Hermes still decides what each graphic says (skill, section Graphics); this file only measures where she lists things,
counts steps, says a number, warns or gives advice. The analyze stage writes work/graphics_hints.json and the list goes
into task.md under "Places for graphics". Times are seconds of the transcript (work/tr.json), like every `t` in a graphic.

    python hints.py work/tr.json        print the places of one transcript
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ORDINALS = ("prvo", "prvi", "prva", "drugo", "drugi", "druga", "treće", "treći", "treća", "četvrto", "četvrti",
            "četvrta", "peto", "peti", "peta", "korak", "koraka", "koraku")
WARN = ("hitn", "liječnik", "oprez", "opasn", "alergij", "nikako", "nemojte", "zabranjen")
TIP = ("zapamtite", "savjet", "važno", "preporuč", "najbolje", "pravilo")
MAX_ITEM_WORDS = 4      # "suhomesnatim proizvodima" is an item, "ali i u mnogim namirnicama koje jedemo" is not
JOINERS = ("ali", "a", "pa", "nego", "već", "kao", "te")
LIMIT = 8               # a video has room for 3 graphics; more places than that is noise for Hermes


def words_of(tr: list) -> list[dict]:
    return [w for seg in tr for w in seg.get("words", []) if str(w.get("w", "")).strip()]


def bare(w: str) -> str:
    return re.sub(r"[^\wčćžšđ]", "", w.lower())


def sentences(words: list[dict]) -> list[list[dict]]:
    out, cur = [], []
    for w in words:
        cur.append(w)
        if re.search(r"[.?!]$", w["w"].strip().rstrip("\"“”„")):
            out.append(cur)
            cur = []
    return out + ([cur] if cur else [])


def text(ws: list[dict]) -> str:
    return " ".join(w["w"].strip() for w in ws)


def items_of(sent: list[dict]) -> list[list[dict]]:
    """The parts of a sentence split at commas and at "i" or "ili": an enumeration. "ali i", "a i" and "pa i" join
    a clause, they do not add an item."""
    parts, cur = [], []
    for w in sent:
        if bare(w["w"]) in ("i", "ili") and cur and bare(cur[-1]["w"]) not in JOINERS:
            parts.append(cur)
            cur = []
            continue
        cur.append(w)
        if w["w"].rstrip().endswith(","):
            parts.append(cur)
            cur = []
    if cur:
        parts.append(cur)
    return [p for p in parts if not (len(p) == 1 and bare(p[0]["w"]) in JOINERS)]


def a_list(sent: list[dict]) -> dict | None:
    parts = items_of(sent)
    short = [p for p in parts[1:] if len(p) <= MAX_ITEM_WORDS]
    if len(parts) < 3 or len(short) < 2 or len(short) < len(parts) - 2:
        return None
    # the first part carries the lead in ("Posebno ga ima puno u fermentiranoj hrani"): its item is the last two words;
    # a long later part ("nesvjestica znakovi su ...") starts with its item
    items = [p if len(p) <= MAX_ITEM_WORDS else (p[-2:] if k == 0 else p[:2]) for k, p in enumerate(parts)][:4]
    return {"type": "list", "items": [{"t": round(p[0]["s"], 2), "words": text(p).rstrip(",.")} for p in items]}


def find(tr: list) -> list[dict]:
    words = words_of(tr)
    places: list[dict] = []
    # steps: two or more ordinals ("prvo", "drugi korak") within 90 s
    marks = [w for w in words if bare(w["w"]) in ORDINALS]
    if len(marks) >= 2 and marks[-1]["s"] - marks[0]["s"] <= 90:
        places.append({"type": "steps", "from": marks[0]["s"], "to": marks[-1]["e"],
                       "items": [{"t": round(m["s"], 2), "words": m["w"].strip(",.")} for m in marks[:4]]})
    for sent in sentences(words):
        s, e, said = sent[0]["s"], sent[-1]["e"], text(sent)
        stems = [bare(w["w"]) for w in sent]
        found = a_list(sent)
        if found:
            places.append({**found, "from": s, "to": e, "said": said})
        for k, w in enumerate(sent):
            if re.search(r"\d", w["w"]):
                unit = sent[k + 1]["w"].strip(",.") if k + 1 < len(sent) else ""
                places.append({"type": "number", "from": w["s"], "to": w["e"], "t": round(w["s"], 2),
                               "said": said, "number": f"{w['w'].strip(',.')} {unit}".strip()})
        if any(st.startswith(WARN) for st in stems):
            places.append({"type": "warn", "from": s, "to": e, "t": round(s, 2), "said": said})
        elif any(st.startswith(TIP) for st in stems):
            places.append({"type": "tip", "from": s, "to": e, "t": round(s, 2), "said": said})
    places.sort(key=lambda p: p["from"])
    for p in places:
        p["from"], p["to"] = round(p["from"], 2), round(p["to"], 2)
        if len(p.get("said", "")) > 160:
            p["said"] = p["said"][:157] + "..."
    return places[:LIMIT]


def write(work: Path) -> list[dict]:
    """work/graphics_hints.json from work/tr.json; an empty list when there is no transcript."""
    try:
        tr = json.loads((work / "tr.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    places = find(tr)
    (work / "graphics_hints.json").write_text(json.dumps(places, ensure_ascii=False, indent=1), encoding="utf-8")
    return places


def task_lines(places: list[dict]) -> list[str]:
    """The task.md section. Hermes answers every line with a graphic or a sentence in notes_for_jure."""
    if not places:
        return []
    out = ["", "## Places for graphics (found in the transcript by code)", "",
           "The code only looks for commas, numbers and words like prvo, so not every place is a real list. Each real one gets",
           "a graphic in decision.json and config.json, or one sentence in notes_for_jure saying why not",
           "(skill: Graphics). Times are seconds of work/tr.json; use the exact `s` of the word as `t`.",
           "The hook and her name tag hold the first seconds and the booking card the end, so a place there is usually",
           "left out: then the next place, or the same idea where she repeats it.", ""]
    for p in places:
        head = f"- {p['from']:.2f}-{p['to']:.2f} {p['type']}"
        if p.get("items"):
            head += ": " + "; ".join(f"{i['t']:.2f} {i['words']}" for i in p["items"])
        elif p.get("number"):
            head += f": {p['t']:.2f} {p['number']}"
        out.append(head + (f'  ("{p["said"]}")' if p.get("said") else ""))
    return out


if __name__ == "__main__":
    for line in task_lines(find(json.loads(Path(sys.argv[1]).read_text(encoding="utf-8")))):
        print(line)
