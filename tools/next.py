#!/usr/bin/env python3
"""Where does the build stand, and what is the next step?

Reads docs/IMPLEMENTATION_PLAN.md (the ticked boxes are the truth) and prints
progress per phase plus the next unticked block with its tasks, its "Done when"
test and the link to its section in docs/BUILD_GUIDE.md.

    python tools/next.py          progress + next block
    python tools/next.py --all    every block with its state
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PLAN = ROOT / "docs" / "IMPLEMENTATION_PLAN.md"

PHASE_RE = re.compile(r"^## Phase (\d+): (.+)$")
BLOCK_RE = re.compile(r"^\*\*Block (\d+\.\d+) (.+?)\*\*")
TASK_RE = re.compile(r"^- \[( |x|X)\] (.+)$")
DONE_RE = re.compile(r"^Done when: (.+)$")


def anchor(title):
    """GitHub style heading anchor."""
    a = title.strip().lower()
    a = re.sub(r"[^\w\- ]", "", a)
    return a.replace(" ", "-")


def parse(text=None):
    text = PLAN.read_text(encoding="utf-8") if text is None else text
    phases, phase, block = [], None, None
    for line in text.splitlines():
        if line.startswith("## ") and not PHASE_RE.match(line):
            phase = block = None          # e.g. the v2 backlog: not part of the build
            continue
        m = PHASE_RE.match(line)
        if m:
            phase = {"id": int(m.group(1)), "title": m.group(2), "blocks": []}
            phases.append(phase); block = None
            continue
        m = BLOCK_RE.match(line)
        if m and phase is not None:
            block = {"id": m.group(1), "title": m.group(2), "tasks": [], "done_when": ""}
            phase["blocks"].append(block)
            continue
        if block is None:
            continue
        m = TASK_RE.match(line)
        if m:
            block["tasks"].append((m.group(1).lower() == "x", m.group(2)))
            continue
        m = DONE_RE.match(line)
        if m:
            block["done_when"] = m.group(1)
    for p in phases:
        for b in p["blocks"]:
            b["done"] = bool(b["tasks"]) and all(t[0] for t in b["tasks"])
            b["guide"] = "docs/BUILD_GUIDE.md#" + anchor(f"Block {b['id']}: {b['title']}")
    return phases


def main(argv):
    phases = parse()
    blocks = [b for p in phases for b in p["blocks"]]
    done = sum(b["done"] for b in blocks)
    print(f"Mama Video Pipeline · build status · {done}/{len(blocks)} blocks done\n")
    for p in phases:
        n = sum(b["done"] for b in p["blocks"])
        mark = "✅" if n == len(p["blocks"]) else ("🔨" if n or any(any(t[0] for t in b["tasks"]) for b in p["blocks"]) else "⬜")
        print(f"  {mark} Phase {p['id']}: {p['title']:<44} {n}/{len(p['blocks'])}")
        if "--all" in argv:
            for b in p["blocks"]:
                print(f"       {'[x]' if b['done'] else '[ ]'} Block {b['id']} {b['title']}")
    nxt = next((b for b in blocks if not b["done"]), None)
    print()
    if nxt is None:
        print("All blocks done. The pipeline is live; see 'After go live' in docs/BUILD_GUIDE.md.")
        return 0
    print(f"Next: Block {nxt['id']} {nxt['title']}")
    for ok, t in nxt["tasks"]:
        print(f"  [{'x' if ok else ' '}] {t}")
    print(f"\n  Done when: {nxt['done_when']}")
    print(f"  How:       {nxt['guide']}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
