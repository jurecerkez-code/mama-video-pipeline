"""The notebook of corrections (D22): what Jure or mom said was wrong, kept until it becomes a rule or is dropped.

Nothing here changes the skill, the editor or the gate. A correction enters by itself when a new version is asked
for on the review page, or by hand with `mamactl correction add`. The weekly health report counts the open ones;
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
        if status is None or c.get("status") == status:
            out.append(c)
    return out


def _save(data: Path, items: list[dict]) -> None:
    tmp = _file(data).with_suffix(".tmp")
    tmp.write_text("".join(json.dumps(c, ensure_ascii=False) + "\n" for c in items), encoding="utf-8")
    os.replace(tmp, _file(data))


def add(data: Path, text: str, source: str = "jure", job: str = "", version: int | None = None,
        t: float | None = None) -> dict:
    text = " ".join(text.split())[:1000]
    if not text:
        raise ValueError("prazan ispravak")
    items = load(data)
    c = {"id": max((i["id"] for i in items), default=0) + 1,
         "at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "from": source, "job": job,
         "version": version, "t": t, "text": text, "status": "open", "note": ""}
    _save(data, items + [c])
    return c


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
