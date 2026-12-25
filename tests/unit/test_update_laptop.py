"""tools/update_laptop.py: a failed step is named and the others still run."""
import hashlib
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


def test_the_hermes_test_leaves_no_big_files(tmp_path):
    import try_hermes

    def old(name, report):
        job = tmp_path / name / "jobs" / "TEST"
        (job / "package").mkdir(parents=True)
        for f in ("package/a.mp4", "src.mp4", "zoomed.mkv", "decision.json"):
            (job / f).write_bytes(b"x")
        (tmp_path / name / "video.mp4").write_bytes(b"x")
        (tmp_path / name / "izvjestaj.txt").write_text(report, encoding="utf-8")
        return tmp_path / name

    done = old("2026-12-16_10-00-00", "GOTOVO")
    stopped = old("2026-12-16_17-47-05", "prepare: 171 s")
    hers = old("mamine snimke", "")
    try_hermes.clean_old(tmp_path)
    assert not stopped.exists()
    assert sorted(p.name for p in done.rglob("*") if p.is_file()) == ["decision.json", "izvjestaj.txt", "video.mp4"]
    assert (hers / "jobs/TEST/package/a.mp4").exists(), "a folder that is not a test is never touched"


def test_the_copy_of_the_skill_never_stops_the_update():
    """24 Dec: Jure's repo stood at PR #19 with a changed server/hermes/profile, and git pull refuses to write over that."""
    lines = (ROOT / "tools" / "update_laptop.cmd").read_text(encoding="utf-8").splitlines()
    clean = next(i for i, ln in enumerate(lines) if ln.startswith("git checkout -q -- server/hermes/profile"))
    assert clean < next(i for i, ln in enumerate(lines) if ln.startswith("git pull"))


def test_what_stands_before_the_pull_never_changes():
    """Windows reads a .cmd line by line, and `git pull` puts the new file in the place of the one that runs: it goes on at the same byte of
    the new one. Everything new belongs behind that line, or the double click on a laptop with the old file breaks in the middle."""
    text = (ROOT / "tools" / "update_laptop.cmd").read_text(encoding="utf-8")
    before = text[:text.index("exit /b 1)\n") + len("exit /b 1)\n")]
    assert (len(before), hashlib.sha256(before.encode("utf-8")).hexdigest()[:12]) == (421, "b369b30ccf74")
