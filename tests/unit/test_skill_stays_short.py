"""Hermes' instructions grew from 146 lines on 4 Dec to 280 on 21 Dec, one remark at a time, until they said "render"
and "do not render" in the same file. Every job reads SKILL.md, so it only holds what every job needs; the rest is
in references/ and the code names what a job reads (stages.read_first). A new remark replaces a line or goes there."""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "server"))
SKILL = ROOT / "skills/mama-video-auto"


def test_the_skill_stays_short():
    text = (SKILL / "SKILL.md").read_text(encoding="utf-8")
    assert len(text.splitlines()) <= 125 and len(text.split()) <= 1900


def test_the_installed_copy_is_the_same_file():
    copy = ROOT / "server/hermes/profile/skills/mama-video-auto/SKILL.md"
    assert copy.read_bytes() == (SKILL / "SKILL.md").read_bytes(), "run: python tools/profile.py --no-install"


def test_a_job_reads_only_its_own_rules_and_every_named_file_exists():
    from pipeline import stages
    assert "Nothing more" in "\n".join(stages.read_first("single", False))
    recipe = "\n".join(stages.read_first("recipe", True))
    assert "kind-recipe.md" in recipe and "corrections.md" in recipe and "kind-series.md" not in recipe
    named = {n for v in stages.READ_FIRST.values() for n in v} | {"corrections.md"}
    for p in [SKILL / "SKILL.md", *(SKILL / "references").glob("*.md")]:
        named |= set(re.findall(r"references/([\w-]+\.md)", p.read_text(encoding="utf-8")))
    assert [n for n in sorted(named) if not (SKILL / "references" / n).exists()] == []
