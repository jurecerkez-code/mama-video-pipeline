"""The same facts live in several files (plan, build guide, architecture, setup, env example,
skills, schemas). These tests fail when one copy changes and another does not, so the
instructions Jure follows never drift away from each other.
"""
import json
import py_compile
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import next as nextstep  # noqa: E402

DOCS = ROOT / "docs"
read = lambda p: (ROOT / p).read_text(encoding="utf-8")
# Third party docs are not ours to fix: skip every installed environment, not only git.
_VENDORED = {".git", ".venv", "venv", "site-packages", "node_modules", ".mypy_cache", "build", "dist"}
MD_FILES = sorted(p for p in ROOT.rglob("*.md") if not (_VENDORED & set(p.parts)))


def test_every_plan_block_has_a_build_guide_section():
    guide = read("docs/BUILD_GUIDE.md")
    for phase in nextstep.parse():
        assert f"## Phase {phase['id']}: " in guide, f"guide lacks Phase {phase['id']}"
        for b in phase["blocks"]:
            assert f"### Block {b['id']}: {b['title']}\n" in guide, f"guide lacks '### Block {b['id']}: {b['title']}'"
            assert b["done_when"], f"Block {b['id']} has no 'Done when' line"
            assert b["tasks"], f"Block {b['id']} has no tasks"


def test_blocks_have_at_most_three_tasks():
    for phase in nextstep.parse():
        for b in phase["blocks"]:
            assert len(b["tasks"]) <= 3, f"Block {b['id']} has {len(b['tasks'])} tasks; split it (max 3)"


def test_guide_blocks_are_in_the_plan():
    plan_ids = {b["id"] for p in nextstep.parse() for b in p["blocks"]}
    guide_ids = set(re.findall(r"^### Block (\d+\.\d+): ", read("docs/BUILD_GUIDE.md"), re.M))
    assert guide_ids == plan_ids, f"only in guide: {guide_ids - plan_ids}, only in plan: {plan_ids - guide_ids}"


def test_next_tool_finds_a_block_with_a_guide_link():
    blocks = [b for p in nextstep.parse() for b in p["blocks"]]
    assert blocks and all(b["guide"].startswith("docs/BUILD_GUIDE.md#block-") for b in blocks)


def test_port_server_name_and_mail_limit_agree():
    arch, setup, env = read("docs/ARCHITECTURE.md"), read("docs/SETUP.md"), read(".env.example")
    assert "INBOX_PORT=8787" in env
    assert "8787" in arch and "tcp:8787" in setup
    for name, text in (("architecture", arch), ("setup", setup), ("build guide", read("docs/BUILD_GUIDE.md"))):
        assert "video-server" in text, f"{name} must use the tailnet name video-server"
    assert "MAX_MAIL_MB=25" in env
    assert "25 MB" in arch and "25 MB" in read("docs/DECISIONS.md") and "17 MB" not in arch


def test_cli_commands_in_guide_exist_in_architecture():
    arch = read("docs/ARCHITECTURE.md")
    used = set(re.findall(r"mamactl ([a-z][a-z\-]+)", read("docs/BUILD_GUIDE.md") + read("docs/TROUBLESHOOTING.md")
                           + read("skills/mama-pipeline-ops/SKILL.md")))
    for cmd in used:
        assert re.search(rf"^mamactl [^\n]*\b{re.escape(cmd)}\b", arch, re.M), f"mamactl {cmd} is used but not specified in ARCHITECTURE"


def test_schemas_are_valid_json_and_skill_covers_required_fields():
    manifest = json.loads(read("contracts/manifest.schema.json"))
    decision = json.loads(read("contracts/edit_decision.schema.json"))
    assert manifest["type"] == decision["type"] == "object"
    skill = read("skills/mama-video-auto/SKILL.md")
    for field in decision["required"]:
        if field not in ("notes_for_jure",):
            assert f"**{field}**" in skill or f"`{field}`" in skill, f"skill does not explain decision field {field}"


def test_ux_screens_referenced_exist():
    ux = read("docs/UX_COPY_HR.md")
    refs = set(re.findall(r"\bE([1-6][a-c]?)\b", read("docs/ARCHITECTURE.md") + read("docs/RISKS.md") + read("docs/BUILD_GUIDE.md")))
    for r in refs:
        assert f"## E{r} " in ux, f"screen E{r} referenced but missing in UX_COPY_HR.md"


def test_editor_compiles():
    py_compile.compile(str(ROOT / "server/editor/mama_video.py"), doraise=True)


def test_no_em_or_en_dashes_in_docs():
    for p in MD_FILES:
        text = p.read_text(encoding="utf-8")
        assert "—" not in text and "–" not in text, f"{p.relative_to(ROOT)} contains an em or en dash"


def _anchors(md_text):
    out = set()
    for h in re.findall(r"^#{1,6} (.+)$", md_text, re.M):
        a = re.sub(r"[^\w\- ]", "", h.strip().lower()).replace(" ", "-")
        out.add(a)
    return out


def test_relative_links_and_anchors_resolve():
    bad = []
    for p in MD_FILES:
        text = re.sub(r"```.*?```", "", p.read_text(encoding="utf-8"), flags=re.S)
        for target in re.findall(r"\]\(([^)\s]+)\)", text):
            if target.startswith(("http://", "https://", "mailto:")):
                continue
            path, _, frag = target.partition("#")
            dest = (p.parent / path).resolve() if path else p
            if not dest.exists():
                bad.append(f"{p.relative_to(ROOT)} -> {target} (missing file)")
                continue
            if frag and dest.suffix == ".md" and frag not in _anchors(dest.read_text(encoding="utf-8")):
                bad.append(f"{p.relative_to(ROOT)} -> {target} (missing anchor)")
    assert not bad, "\n".join(bad)


def test_readme_status_table_lists_every_phase():
    readme = read("README.md")
    for p in nextstep.parse():
        assert re.search(rf"^\| {p['id']} · {re.escape(p['title'])} \|.*\| (⬜|🔨|✅) \|$", readme, re.M), \
            f"README build status lacks a row for Phase {p['id']}: {p['title']}"


def test_feature_tags_point_to_real_blocks_and_every_block_has_scenarios():
    blocks = {b["id"]: p["id"] for p in nextstep.parse() for b in p["blocks"]}
    scs = nextstep.scenarios()
    assert scs, "no scenarios found in features/"
    tagged = set()
    for sc in scs:
        ids = [t[len("@block-"):] for t in sc["tags"] if t.startswith("@block-")]
        assert ids, f"{sc['file']}: scenario '{sc['name']}' has no @block tag"
        for i in ids:
            assert i in blocks, f"{sc['file']}: @block-{i} is not a block in the plan"
            tagged.add(i)
    for bid in blocks:
        assert bid in tagged, f"Block {bid} has no acceptance scenario in features/"


def test_texts_mom_sees_match_the_ux_copy():
    ux = read("docs/UX_COPY_HR.md")
    for f in sorted((ROOT / "features").glob("*.feature")):
        for line in f.read_text(encoding="utf-8").splitlines():
            for quoted in re.findall(r'(?:clicks|sees|email|she sees|subject of the mail is) "([^"]+)"', line):
                assert quoted in ux, f"{f.name}: \"{quoted}\" is not in UX_COPY_HR.md"


def test_feature_files_use_english_keywords_only():
    allowed = ("Feature:", "Background:", "Scenario:", "Scenario Outline:", "Examples:",
               "Given ", "When ", "Then ", "And ", "But ", "|", "@", "#")
    for f in sorted((ROOT / "features").glob("*.feature")):
        lines = f.read_text(encoding="utf-8").splitlines()
        in_desc = False
        for n, line in enumerate(lines, 1):
            s = line.strip()
            if not s:
                continue
            if s.startswith("Feature:"):
                in_desc = True
                continue
            if s.startswith(allowed):
                in_desc = False if not s.startswith(("@", "#")) else in_desc
                continue
            assert in_desc, f"{f.name}:{n}: unexpected line '{s}'"


def test_readme_success_scenario_is_copied_exactly():
    block = re.search(r"```gherkin\n(.*?)```", read("README.md"), re.S).group(1)
    feature = read("features/00_success.feature")
    for line in block.strip().splitlines():
        assert line.strip() in feature, f"README success scenario differs from 00_success.feature: {line.strip()}"


def test_roadmap_route_card_matches_the_plan():
    roadmap = read("docs/ROADMAP.md")
    blocks = [b for p in nextstep.parse() for b in p["blocks"]]
    for b in blocks:
        row = f"| {b['step']} | [{b['id']} {b['title']}](BUILD_GUIDE.md#{b['guide'].split('#')[1]}) |"
        assert re.search("^" + re.escape(row), roadmap, re.M), f"ROADMAP route card lacks or misnumbers: {row}"
    guide = read("docs/BUILD_GUIDE.md")
    for b in blocks:
        assert f"| Step | **{b['step']} of {len(blocks)}** |" in guide, f"BUILD_GUIDE step number wrong for Block {b['id']}"


def test_figures_are_up_to_date():
    import importlib.util
    spec = importlib.util.spec_from_file_location("figs", ROOT / "docs/images/make_figures.py")
    figs = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(figs)
    for name in ("roadmap", "setup_map", "test_map", "mama_card"):
        on_disk = read(f"docs/images/{name}.svg")
        assert getattr(figs, name)() == on_disk, f"docs/images/{name}.svg is stale: run python docs/images/make_figures.py"


def test_hermes_can_only_send_through_the_gate():
    arch, skill = read("docs/ARCHITECTURE.md"), read("skills/mama-video-auto/SKILL.md")
    assert "mamactl submit" in skill and "Send mail or messages in any other way" in skill
    assert re.search(r"^mamactl submit ", arch, re.M) and re.search(r"^mamactl hold ", arch, re.M)


def test_autoinstall_is_valid_and_holds_no_password():
    import yaml
    text = read("server/deploy/autoinstall.yaml")
    data = yaml.safe_load(text)["autoinstall"]
    assert data["version"] == 1
    assert "identity" in data["interactive-sections"]
    code = [l for l in text.splitlines() if not l.strip().startswith("#")]
    assert "identity" not in data and not any("password" in l for l in code)
    assert data["storage"]["layout"]["name"] == "direct"
