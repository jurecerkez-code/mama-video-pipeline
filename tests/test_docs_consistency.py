"""The same facts live in several files (the front page, the setup page, the page for trouble, architecture, settings example,
skills, schemas). These tests fail when one copy changes and another does not, so the instructions Jure and the agents follow
never drift away from the code. docs/arhiva is history: only its links are checked.
"""
import json
import py_compile
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
read = lambda p: (ROOT / p).read_text(encoding="utf-8")
# Third party docs are not ours to fix: skip every installed environment, not only git.
_VENDORED = {".git", ".venv", "venv", "site-packages", "node_modules", ".mypy_cache", "build", "dist"}
MD_FILES = sorted(p for p in ROOT.rglob("*.md") if not (_VENDORED & set(p.parts)))


GUIDES = ("README.md", "POSTAVLJANJE.md", "KAD_ZAPNE.md", "AGENTS.md", "skills/mama-pipeline-ops/SKILL.md", "docs/ARCHITECTURE.md")


def test_every_command_in_a_guide_exists_and_every_command_is_in_the_architecture():
    said = subprocess.run([sys.executable, str(ROOT / "server/mamactl.py"), "--help"], capture_output=True, text=True, encoding="utf-8").stdout
    real = set(re.search(r"\{([\w,\-]+)\}", said)[1].split(","))
    for g in GUIDES:
        for cmd in re.findall(r"mamactl ([a-z][a-z0-9\-]+)", read(g)):
            assert cmd in real, f"{g}: mamactl {cmd} does not exist"
    listed = set(re.findall(r"mamactl ([a-z][a-z0-9\-]+)", read("docs/ARCHITECTURE.md"))) | {"test-telegram", "test-llm"}
    assert real <= listed, f"not in ARCHITECTURE section 12: {real - listed}"


def test_every_file_a_guide_names_exists():
    """`tools\\x.cmd` or `server/deploy/y.sh` in a guide that is not there sends Jure on a hunt."""
    for g in GUIDES:
        for name in re.findall(r"`((?:tools|server|client|tests|docs|skills|contracts|features)[/\\][\w./\\-]+\.\w+)`?", read(g)):
            assert (ROOT / name.replace("\\", "/")).exists(), f"{g} names {name}, which does not exist"


def test_port_server_name_and_mail_limit_agree():
    env, setup = read(".env.example"), read("POSTAVLJANJE.md")
    assert "INBOX_PORT=8787" in env and '"tcp:8787"' in setup and "MAX_MAIL_MB=25" in env
    for g in ("POSTAVLJANJE.md", "KAD_ZAPNE.md", "server/deploy/setup.sh", "client/install.ps1"):
        assert "video-server" in read(g), f"{g} must use the name video-server"


def test_the_tailscale_policy_he_pastes_is_whole():
    """He deletes what stands in the JSON editor and pastes this: half of a file would close his whole network."""
    policy = json.loads(re.sub(r"^\s*//.*$", "", re.search(r"```jsonc\n(.*?)```", read("POSTAVLJANJE.md"), re.S)[1], flags=re.M))
    assert set(policy) == {"tagOwners", "grants", "ssh"} and set(policy["tagOwners"]) == {"tag:video-server", "tag:mama-laptop"}
    his, hers = policy["grants"]
    assert his == {"src": ["autogroup:member"], "dst": ["*"], "ip": ["*"]} and hers == {"src": ["tag:mama-laptop"], "dst": ["tag:video-server"], "ip": ["tcp:8787"]}


def test_every_state_of_a_job_is_explained():
    sys.path.insert(0, str(ROOT / "server"))
    from pipeline.notify import WORDS
    page = read("KAD_ZAPNE.md")
    for state in ("held", "failed", "checked", "parts", "received"):
        assert WORDS[state] in page, f"mamactl jobs says '{WORDS[state]}', and KAD_ZAPNE.md does not say what it means"


def test_the_front_page_says_what_retention_does():
    from importlib import util
    sys.path.insert(0, str(ROOT / "server"))
    from pipeline import retention, review
    spec = util.spec_from_file_location("raw", ROOT / "client/mama_uploader/raw.py")
    src = read("client/mama_uploader/raw.py")
    page = read("README.md")
    keep = int(re.search(r"KEEP_DAYS = (\d+)", src)[1])
    assert spec and f"{keep} dana nakon što preuzme video" in page
    assert f"inače nakon {retention.DAYS} dana" in page and f"{retention.SRC_DAYS} dana nakon videa" in page
    assert f"| neuspjeli pokušaji | {retention.STUCK_DAYS} dana" in page and review.MAIL_LINK_DAYS == retention.SRC_DAYS


def test_schemas_are_valid_json_and_skill_covers_required_fields():
    manifest = json.loads(read("contracts/manifest.schema.json"))
    decision = json.loads(read("contracts/edit_decision.schema.json"))
    assert manifest["type"] == decision["type"] == "object"
    skill = read("skills/mama-video-auto/SKILL.md")
    for field in decision["required"]:
        if field not in ("notes_for_jure",):
            assert f"**{field}**" in skill or f"`{field}`" in skill, f"skill does not explain decision field {field}"


def test_screens_named_anywhere_exist():
    ux = read("docs/UX_COPY_HR.md")
    for name in ("docs/ARCHITECTURE.md", "features/01_camera.feature", "features/03_send.feature"):
        for r in set(re.findall(r"screens? (E\d[a-c]?)|\((E\d[a-c]?)(?:, E\d[a-c]?)*\)", read(name))):
            r = next(x for x in r if x)
            assert f"## {r} " in ux, f"{name}: screen {r} is missing in UX_COPY_HR.md"


def test_moms_card_is_up_to_date():
    import importlib.util
    spec = importlib.util.spec_from_file_location("figs", ROOT / "docs/images/make_figures.py")
    figs = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(figs)
    assert figs.mama_card() == read("docs/images/mama_card.svg"), "run python docs/images/make_figures.py"


def test_hermes_cannot_send_by_itself():
    assert "Send mail or messages in any other way" in read("skills/mama-video-auto/SKILL.md")
    import yaml
    off = yaml.safe_load(read("server/hermes/profile/config.yaml"))["agent"]["disabled_toolsets"]
    assert {"web", "browser", "cronjob"} <= set(off)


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
        old = "arhiva" in p.parts           # history: its files must open, the headings it once pointed to may be gone
        text = re.sub(r"```.*?```", "", p.read_text(encoding="utf-8"), flags=re.S)
        for target in re.findall(r"\]\(([^)\s]+)\)", text):
            if target.startswith(("http://", "https://", "mailto:")):
                continue
            path, _, frag = target.partition("#")
            dest = (p.parent / path).resolve() if path else p
            if not dest.exists():
                bad.append(f"{p.relative_to(ROOT)} -> {target} (missing file)")
                continue
            if frag and not old and dest.suffix == ".md" and frag not in _anchors(dest.read_text(encoding="utf-8")):
                bad.append(f"{p.relative_to(ROOT)} -> {target} (missing anchor)")
    assert not bad, "\n".join(bad)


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


def test_autoinstall_is_valid_and_holds_no_password():
    import yaml
    text = read("server/deploy/autoinstall.yaml")
    data = yaml.safe_load(text)["autoinstall"]
    assert data["version"] == 1
    assert "identity" in data["interactive-sections"]
    code = [l for l in text.splitlines() if not l.strip().startswith("#")]
    assert "identity" not in data and not any("password" in l for l in code)
    assert data["storage"]["layout"]["name"] == "direct"


def test_every_no_she_can_get_is_written_in_her_list_of_texts():
    """A sentence from the code reaches her screen as it is, so it is one from docs/UX_COPY_HR.md (AGENTS.md)."""
    ux = (ROOT / "docs/UX_COPY_HR.md").read_text(encoding="utf-8")
    for name, what in (("client/mama_uploader/videos.py", "VideosError"), ("client/mama_uploader/ui.py", "VideosError"), ("server/pipeline/changes.py", "ChangeError")):
        said = re.findall(rf'raise [\w.]*{what}\(f?"([^"]+)"', (ROOT / name).read_text(encoding="utf-8"))
        assert said, name
        for text in said:
            text = text[:1].upper() + text[1:]           # videos_routes.sentence
            for piece in re.split(r"\{[^}]*\}", text):
                assert piece.strip() in ux, f"{name}: {text}"
