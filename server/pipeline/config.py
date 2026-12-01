"""Reads the .env: MAMA_ENV if set, else /etc/mama-pipeline/.env on Linux, %LOCALAPPDATA%\\mama-pipeline\\.env on Windows."""
from __future__ import annotations

import os
import sys
from pathlib import Path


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
    if p.exists():
        for raw in p.read_text(encoding="utf-8").splitlines():
            line = raw.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, _, val = line.partition("=")
            if " #" in val:
                val = val.split(" #", 1)[0]
            values[key.strip()] = val.strip().strip('"')
    for k in list(values):
        if k in os.environ:
            values[k] = os.environ[k]
    return values


def data_dir(cfg: dict[str, str]) -> Path:
    d = cfg.get("DATA_DIR") or os.environ.get("DATA_DIR")
    if not d:
        d = str(Path(os.environ.get("LOCALAPPDATA", Path.home())) / "mama-pipeline" / "data") if sys.platform == "win32" else "/data"
    return Path(d)
