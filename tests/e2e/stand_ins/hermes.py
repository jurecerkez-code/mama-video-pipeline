#!/usr/bin/env python3
"""Decides like Hermes, but always the same: reads task.md, writes decision.json and config.json, looks at the cover, ends.

The worker starts it exactly like the real one (`hermes -p mama chat --oneshot -Q --query-file task.md -s mama-video-auto ...`).
What it proves is the way there and back, not the taste: that is what the trials with the real Hermes are for."""
from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path


def checked(words: list[dict]) -> list[str]:
    """A real recording has words Whisper is not sure of. The real Hermes looks at each; this one says yes to all."""
    return sorted({w["w"].strip("\"„“.,:;?!") for w in words})


def her_words(words: list[dict]) -> list[dict]:
    """A real recording (the test with a whole machine): two long words of hers from the middle, one after the other. After the first
    sentence her name stands there for five seconds, and the editor draws nothing over it."""
    free = next(w["e"] for w in words if w["w"][-1] in ".?!") + 6.5
    mid = [w for w in words if len(re.sub(r"\W", "", w["w"])) >= 6 and free < w["s"] < words[-1]["e"] - 12]
    two = mid[:1] + [w for w in mid if mid and w["s"] > mid[0]["s"] + 0.8][:1]
    return [{"kind": "list", "items": [{"t": w["s"], "text": re.sub(r"\W", "", w["w"]).lower()} for w in two]}] if len(two) == 2 else []


def main(argv: list[str]) -> int:
    if "--query-file" not in argv:           # `hermes profile install ...`
        print("stand in:", " ".join(argv))
        return 0
    task = Path(argv[argv.index("--query-file") + 1]).read_text(encoding="utf-8")
    line = lambda key: re.search(rf"(?m)^{key}: (.+)$", task)[1]
    job = Path(line("job_dir"))
    words = [w for seg in json.loads((job / "work" / "tr.json").read_text(encoding="utf-8")) for w in seg["words"]]
    if "## Jure's corrections for version" in task:
        cfg, dec = (json.loads((job / n).read_text(encoding="utf-8")) for n in ("config.json", "decision.json"))
        wish = re.search(r"## Jure's corrections for version v\d+\n(?:.*\n)*?- (.+)", task)
        cfg["subtitle"] = dec["subtitle"] = "Prvo povrće, kruh za kraj"
        cfg["intro"]["sub"] = cfg["subtitle"]
        dec["notes_for_jure"] = "Ispravljeno po mami: " + (wish[1][:80] if wish else "?")
    else:
        at = lambda w: next((x["s"] for x in words if x["w"].startswith(w)), None)
        first = next(x["w"] for x in words if x["w"][-1] in ".?!")
        close = next(words[i + 1]["w"] for i in range(len(words) - 2, -1, -1) if words[i]["w"][-1] in ".?!")
        about = ("KOLIKO VODE TREBAŠ POPITI", "Čaša prije jela smanji glad") if at("vode") else ("ZAŠTO SMO UMORNI POSLIJE RUČKA", "Redoslijed hrane čini razliku")
        dec = {"hold": False, "title": about[0], "subtitle": about[1],
               "start": round(words[0]["s"] - 0.6, 2), "end": round(words[-1]["e"] + 1.1, 2), "until_word": first, "intro_y": 1080,
               "card_from_word": close, "fixes": [], "checked_words": [] if at("povrće") else checked(words), "keep_pauses": [], "segments": [],
               "graphics": [{"kind": "steps", "items": [{"t": at("povrće"), "text": "Prvo povrće"}, {"t": at("meso"), "text": "Zatim meso"},
                                                          {"t": at("ostavite"), "text": "Kruh za kraj"}]}] if at("povrće") else her_words(words),
               "notes_for_jure": "Proba cijelog puta."}
        cfg = {"src": "src.mp4", **{k: dec[k] for k in ("start", "end", "title", "subtitle", "card_from_word", "fixes", "keep_pauses", "graphics")},
               "intro": {"title": dec["title"], "sub": dec["subtitle"], "y": dec["intro_y"], "until_word": first, "tags": []}, "zoom": "punch", "out": "out.mp4"}
    for name, d in (("decision.json", dec), ("config.json", cfg)):
        (job / name).write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    r = subprocess.run([line("editor_python"), line("editor"), "plan", "config.json"], cwd=job, capture_output=True, text=True)
    print((r.stdout + r.stderr)[-1500:])
    return r.returncode


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
