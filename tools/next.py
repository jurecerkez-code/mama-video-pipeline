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
FEATURES = ROOT / "features"

PHASE_RE = re.compile(r"^## Phase (\d+): (.+)$")
BLOCK_RE = re.compile(r"^\*\*Block (\d+\.\d+) (.+?)\*\*")
TASK_RE = re.compile(r"^- \[( |x|X)\] (.+)$")
DONE_RE = re.compile(r"^Done when: (.+)$")
NOW_RE = re.compile(r"^Now order: (.+)$")   # IMPLEMENTATION_PLAN "Now" section: blocks that come first, in this order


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
    for step, b in enumerate((b for p in phases for b in p["blocks"]), 1):
        b["step"] = step
    return phases


def now_order(text=None):
    """Block ids from the plan's 'Now order:' line (empty when there is none)."""
    text = PLAN.read_text(encoding="utf-8") if text is None else text
    for line in text.splitlines():
        m = NOW_RE.match(line.strip())
        if m:
            return [x.strip() for x in m.group(1).split(",") if x.strip()]
    return []


def pick_next(blocks, order):
    """The first unfinished block of the Now order, else the first unfinished block of the plan."""
    by_id = {b["id"]: b for b in blocks}
    for bid in order:
        b = by_id.get(bid)
        if b is not None and not b["done"]:
            return b
    return next((b for b in blocks if not b["done"]), None)


def scenarios():
    """Every scenario in features/*.feature with its tags (feature tags included)."""
    out = []
    for f in sorted(FEATURES.glob("*.feature")):
        feature_tags, pending, in_feature = set(), set(), False
        for line in f.read_text(encoding="utf-8").splitlines():
            s = line.strip()
            if s.startswith("@"):
                pending |= set(s.split())
            elif s.startswith("Feature:"):
                feature_tags, pending, in_feature = pending, set(), True
            elif s.startswith(("Scenario:", "Scenario Outline:")) and in_feature:
                out.append({"file": f.name, "name": s.split(":", 1)[1].strip(), "tags": feature_tags | pending})
                pending = set()
            elif s.startswith("Background:"):
                pending = set()
    return out


def main(argv):
    phases = parse()
    blocks = [b for p in phases for b in p["blocks"]]
    done = sum(b["done"] for b in blocks)
    print(f"Mama Video Pipeline · build status · {done}/{len(blocks)} blocks done\n")
    for p in phases:
        n = sum(b["done"] for b in p["blocks"])
        mark = "✅" if n == len(p["blocks"]) else ("🔨" if n or any(any(t[0] for t in b["tasks"]) for b in p["blocks"]) else "⬜")
        print(f"  {mark} Phase {p['id']}: {p['title']:<60} {n}/{len(p['blocks'])}")
        if "--all" in argv:
            for b in p["blocks"]:
                print(f"       {'[x]' if b['done'] else '[ ]'} {b['step']:>2}. Block {b['id']} {b['title']}")
    order = now_order()
    nxt = pick_next(blocks, order)
    print()
    if order:
        left = [bid for bid in order if any(b["id"] == bid and not b["done"] for b in blocks)]
        if left:
            print(f"Now, before everything else: Block {', '.join(left)} (IMPLEMENTATION_PLAN, section Now)")
    if nxt is None:
        print("All blocks done. The pipeline is live; see 'After go live' in docs/BUILD_GUIDE.md.")
        return 0
    print(f"Next: step {nxt['step']} of {len(blocks)} · Block {nxt['id']} {nxt['title']}")
    for ok, t in nxt["tasks"]:
        print(f"  [{'x' if ok else ' '}] {t}")
    print(f"\n  Done when: {nxt['done_when']}")
    acc = [sc for sc in scenarios() if f"@block-{nxt['id']}" in sc["tags"]]
    if acc:
        print("  Acceptance (features/):")
        for sc in acc:
            print(f"    {'[manual] ' if '@manual' in sc['tags'] else ''}{sc['file']}: {sc['name']}")
    print(f"  How:       {nxt['guide']}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
