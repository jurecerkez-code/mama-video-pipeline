"""One log file Jure can read: %LOCALAPPDATA%\\MamaUploader\\mama_uploader.log (also printed when run from PowerShell)."""
from __future__ import annotations

import logging
import os
import sys
from logging.handlers import RotatingFileHandler
from pathlib import Path

log = logging.getLogger("mama_uploader")


def log_path() -> Path:
    base = os.environ.get("LOCALAPPDATA") or str(Path.home())
    return Path(base) / "MamaUploader" / "mama_uploader.log"


def setup() -> Path:
    p = log_path()
    p.parent.mkdir(parents=True, exist_ok=True)
    if not log.handlers:
        fmt = logging.Formatter("%(asctime)s %(levelname)s %(message)s", "%Y-%m-%d %H:%M:%S")
        fh = RotatingFileHandler(p, maxBytes=1_000_000, backupCount=2, encoding="utf-8")
        handlers = [fh]
        if sys.stderr is not None:  # pythonw (started with Windows) has no console
            handlers.append(logging.StreamHandler())
        for h in handlers:
            h.setFormatter(fmt)
            log.addHandler(h)
        log.setLevel(logging.INFO)
    return p
