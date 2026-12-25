"""The server reads its settings from the .env, or from the environment systemd passes in."""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "server"))

from pipeline import config  # noqa: E402


def test_every_env_example_key_is_known():
    keys = re.findall(r"^([A-Z_]+)=", (ROOT / ".env.example").read_text(encoding="utf-8"), re.M)
    assert set(keys) <= set(config.KEYS), set(keys) - set(config.KEYS)


def test_unreadable_env_falls_back_to_the_environment(tmp_path, monkeypatch):
    """Server host: /etc/mama-pipeline is root only, the service gets the values from EnvironmentFile."""
    missing = tmp_path / "locked" / ".env"
    monkeypatch.setenv("SMTP_USER", "jure@example.com")
    monkeypatch.setenv("DATA_DIR", str(tmp_path / "data"))
    cfg = config.load(missing)
    assert cfg["SMTP_USER"] == "jure@example.com"
    assert config.data_dir(cfg) == tmp_path / "data"


def test_file_values_and_environment_win(tmp_path, monkeypatch):
    env = tmp_path / ".env"
    env.write_text("PIPELINE_MODE=shadow\nMAIL_JURE=a@example.com   # comment\n", encoding="utf-8")
    monkeypatch.delenv("MAIL_JURE", raising=False)
    monkeypatch.setenv("PIPELINE_MODE", "auto")
    cfg = config.load(env)
    assert cfg["PIPELINE_MODE"] == "auto" and cfg["MAIL_JURE"] == "a@example.com"
    env.write_text("SMTP_USER=a@example.com\r\nMAIL_JURE=b@example.com\r\n", encoding="utf-8-sig")       # as Notepad may save it
    assert config.load(env)["SMTP_USER"] == "a@example.com"


def test_these_tests_never_see_the_data_of_the_machine_they_run_on():
    """The night update runs them on the real server; what `mamactl mode` had written there once stopped every update."""
    assert config.data_dir({}).name.startswith("mama-tests-") and not (config.data_dir({}) / "mode").exists()
