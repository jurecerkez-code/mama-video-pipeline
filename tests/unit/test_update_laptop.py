"""tools/update_laptop.py: a failed step is named and the others still run."""
import sys
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import update_laptop  # noqa: E402


def test_one_failed_step_is_named_and_the_rest_still_runs(capsys):
    seen = []

    def run(cmd, cwd):
        seen.append(cmd)
        return SimpleNamespace(returncode=1 if "gfx.py" in " ".join(cmd) else 0)

    assert update_laptop.main(run) == 1
    assert len(seen) == len(update_laptop.STEPS)
    assert "NIJE USPJELO: grafike" in capsys.readouterr().out
    for cmd in seen:
        for part in cmd:
            if part.endswith((".py", ".txt")):
                assert Path(part).exists(), part


def test_the_hermes_test_can_reach_nobody(tmp_path, monkeypatch):
    import os
    import try_hermes
    monkeypatch.setattr(os, "environ", dict(os.environ))
    try_hermes.settings(tmp_path)
    assert os.environ["PIPELINE_MODE"] == "shadow" and os.environ["DATA_DIR"] == str(tmp_path)
    assert os.environ["MAMA_HERMES_PROFILE"] != "mama"
    for key in ("MAIL_MOM", "MAIL_JURE", "SMTP_HOST"):
        assert os.environ[key].endswith(".invalid")
