"""Windows reads and writes text as cp1250 unless it is told otherwise. Hermes writes UTF-8, so an editor that leaves it
to Windows puts "MOĹ˝DA" on the cover instead of "MOŽDA" (found by the first Hermes test on Jure's laptop, 16 Dec)."""
import ast
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "server"))
FILES = [p for d in ("server", "tools") for p in (ROOT / d).rglob("*.py")
         if "node_modules" not in p.parts and ".venv" not in p.parts]


@pytest.mark.parametrize("path", FILES, ids=lambda p: p.relative_to(ROOT).as_posix())
def test_every_text_file_is_opened_as_utf8(path):
    bad = []
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if not isinstance(node, ast.Call) or any(k.arg in ("encoding", None) for k in node.keywords):
            continue
        name = node.func.id if isinstance(node.func, ast.Name) else getattr(node.func, "attr", "")
        if isinstance(node.func, ast.Name) and name == "open":
            mode = node.args[1] if len(node.args) > 1 else next((k.value for k in node.keywords if k.arg == "mode"), None)
            if not (isinstance(mode, ast.Constant) and "b" in str(mode.value)):
                bad.append(node.lineno)
        elif name in ("read_text", "write_text") and len(node.args) < (1 if name == "read_text" else 2):
            bad.append(node.lineno)
    assert bad == [], f"{path.name}: lines {bad} leave the encoding to Windows"


def test_the_editor_is_started_in_utf8(monkeypatch):
    from pipeline import config, stages
    monkeypatch.setattr(config, "load", lambda: {})
    assert stages.clean_env()["PYTHONUTF8"] == "1" and stages.hermes_env()["PYTHONUTF8"] == "1"


def test_broken_letters_stop_the_render_instead_of_reaching_mom():
    sys.path.insert(0, str(ROOT / "server" / "editor"))
    import mama_video
    assert mama_video.broken_letters("MOŽDA NIJE MAMURLUK, đak šećer čaj ćup žlica") == ""
    for word in ("MOŽDA", "otežano", "šećer", "čaj", "ćup", "đak", "NAŠE", "ČAŠA", "ĐAK", "ĆUP"):
        assert mama_video.broken_letters("nije " + word.encode("utf-8").decode("cp1250", "replace")), word
