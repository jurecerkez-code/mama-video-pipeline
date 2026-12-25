"""The notebook of corrections (D22): what Jure or mom said was wrong, kept until it becomes a rule or is dropped.

Nothing here changes the skill, the editor or the gate, with one exception: a caption word that was corrected once
("crjeva" to "crijeva") is known from the next video on (`glossary`: task.md shows it, the gate asks for it). A correction enters by itself when a new version is asked
for on the review page or in mom's app, or by hand with `mamactl correction add`. The weekly health report counts the open ones;
Jure's own Hermes then turns at most one into a pull request (skills/mama-pipeline-ops), and Jure says yes or no.

data/corrections.jsonl, one line per correction:
  {"id": 7, "at": "...", "from": "review", "job": "...", "version": 1, "t": 23.4, "text": "...", "status": "open", "note": ""}
status: open, rule (note says which pull request), dropped.
"""
from __future__ import annotations

import datetime as dt
import json
import os
from pathlib import Path

STATUSES = ("open", "rule", "dropped")


def _file(data: Path) -> Path:
    return data / "corrections.jsonl"


def load(data: Path, status: str | None = None) -> list[dict]:
    out = []
    try:
        lines = _file(data).read_text(encoding="utf-8").splitlines()
    except OSError:
        return []
    for line in lines:
        try:
            c = json.loads(line)
        except ValueError:
            continue  # a line cut off by a crash loses that line, not the notebook
        if isinstance(c, dict) and (status is None or c.get("status") == status):
            out.append(c)
    return out


def _save(data: Path, items: list[dict]) -> None:
    tmp = _file(data).with_suffix(".tmp")
    tmp.write_text("".join(json.dumps(c, ensure_ascii=False) + "\n" for c in items), encoding="utf-8")
    os.replace(tmp, _file(data))


def add(data: Path, text: str, source: str = "jure", job: str = "", version: int | None = None,
        t: float | None = None, heard: str = "", right: str = "") -> dict:
    text = " ".join(text.split())[:1000]
    if not text:
        raise ValueError("prazan ispravak")
    items = load(data)
    c = {"id": max((i["id"] for i in items if isinstance(i.get("id"), int)), default=0) + 1,
         "at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "from": source, "job": job,
         "version": version, "t": t, "text": text, "status": "open", "note": ""}
    if heard and right:
        c.update(heard=heard, right=right)     # one caption word and how it is written: used at once, see glossary()
    _save(data, items + [c])
    return c


def swapped(said: str, wanted: str) -> list[tuple[str, str]]:
    """The words a corrected caption changed: [("crjeva", "crijeva")]. Only when both have as many words, so every pair is
    certain, and only words that sound alike: "crvena" to "zelena" is a change of mind, not a word heard wrong."""
    import difflib
    strip = "\"„“.,:;?!"
    a, b = [w.strip(strip).lower() for w in said.split()], [w.strip(strip).lower() for w in wanted.split()]
    if len(a) != len(b):
        return []
    return [(x, y) for x, y in zip(a, b) if x != y and x and y and difflib.SequenceMatcher(None, x, y).ratio() >= 0.6]


def glossary(data: Path) -> dict[str, str]:
    """{heard: right} from every caption mom or Jure corrected, the newest wins. This is data, not a rule: it needs no pull
    request, and `mamactl correction drop <id>` takes a wrong one out."""
    out: dict[str, str] = {}
    for c in load(data):
        if c.get("heard") and c.get("right") and c.get("status") != "dropped":
            out.pop(c["right"], None)          # corrected back the other way: the newest one is right
            out[c["heard"]] = c["right"]
    return out


def close(data: Path, cid: int, status: str, note: str = "") -> dict:
    if status not in STATUSES:
        raise ValueError(f"status je jedan od: {', '.join(STATUSES)}")
    items = load(data)
    for c in items:
        if c["id"] == cid:
            c["status"], c["note"] = status, note
            _save(data, items)
            return c
    raise ValueError(f"nema ispravka broj {cid}")


def line(c: dict) -> str:
    where = f" ({c['job'][:10]} v{c['version']} {c['t']:.0f} s)" if c.get("job") and c.get("t") is not None else ""
    return f"{c['id']}. {c['text']}{where}"
