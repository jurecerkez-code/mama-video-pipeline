"""Reads the .env: MAMA_ENV if set, else /etc/mama-pipeline/.env on Linux, %LOCALAPPDATA%\\mama-pipeline\\.env on Windows."""
from __future__ import annotations

import os
import sys
from pathlib import Path


# Every setting in .env.example. A key set in the process environment wins over the file, and is
# used even when the file is missing or unreadable (tests/unit/test_config.py keeps this list complete).
KEYS = (
    "PIPELINE_MODE", "DATA_DIR", "INBOX_BIND", "INBOX_PORT",
    "WHISPER_MODEL", "WHISPER_GLOSSARY", "WHISPER_THREADS", "MAMA_BATCH_FRAMES", "MAMA_RENDER_PRESET",
    "NEBIUS_BASE_URL", "NEBIUS_API_KEY", "LLM_TEXT_MODEL", "LLM_VISION_MODEL", "LLM_FALLBACK_MODEL",
    "MAMA_VLM_GATE", "SMTP_HOST", "SMTP_PORT", "SMTP_USER", "SMTP_APP_PASSWORD", "MAIL_MOM", "MAIL_JURE",
    "MAX_MAIL_MB", "MAMA_MUSIC", "TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID", "HEALTHCHECK_URL", "RAW_RETENTION_DAYS",
    "REVIEW_BASE_URL", "GITHUB_TOKEN", "ARCHIVE_DIR", "MAMA_MIN_FREE_GB", "MAMA_GUARD_PCT", "SELFTEST_DIR", "MAMA_MIRROR", "MAMA_GRAPHICS", "HYPERFRAMES_BROWSER_PATH",
)


def env_path() -> Path:
    if os.environ.get("MAMA_ENV"):
        return Path(os.environ["MAMA_ENV"])
    if sys.platform == "win32":
        return Path(os.environ.get("LOCALAPPDATA", Path.home())) / "mama-pipeline" / ".env"
    return Path("/etc/mama-pipeline/.env")


def load(path: Path | None = None) -> dict[str, str]:
    """KEY=VALUE lines; '#' starts a comment at the line start or after a space. Process environment wins."""
    values: dict[str, str] = {}
    p = path or env_path()
    try:
        text = p.read_text(encoding="utf-8-sig")        # Windows may put a mark before the first line
    except (FileNotFoundError, PermissionError, NotADirectoryError):
        # On the server host the .env is root only and systemd passes it in as environment
        # (EnvironmentFile), so a service that cannot read the file still gets every setting.
        text = ""
    if text:
        for raw in text.splitlines():
            line = raw.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, _, val = line.partition("=")
            if " #" in val:
                val = val.split(" #", 1)[0]
            values[key.strip()] = val.strip().strip('"')
    for k in set(values) | set(KEYS):
        if k in os.environ:
            values[k] = os.environ[k]
    return values


def mode(cfg: dict[str, str]) -> str:
    """shadow or auto. `mamactl mode auto` writes DATA_DIR/mode, which wins over PIPELINE_MODE in the .env: on the server the
    .env belongs to root, and a mode that needs an editor and a restart is a mode nobody changes from Berlin."""
    try:
        m = (data_dir(cfg) / "mode").read_text(encoding="utf-8").strip()
        if m in ("shadow", "auto"):
            return m
    except OSError:
        pass
    return "auto" if cfg.get("PIPELINE_MODE") == "auto" else "shadow"


def data_dir(cfg: dict[str, str]) -> Path:
    d = cfg.get("DATA_DIR") or os.environ.get("DATA_DIR")
    if not d:
        d = str(Path(os.environ.get("LOCALAPPDATA", Path.home())) / "mama-pipeline" / "data") if sys.platform == "win32" else "/data"
    return Path(d)
