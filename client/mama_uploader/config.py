"""client.toml next to the exe (or next to the package when run from source)."""
from __future__ import annotations

import sys
import tomllib
from dataclasses import dataclass
from pathlib import Path


@dataclass
class Config:
    server_url: str = "http://video-server:8787"
    device_token: str = ""
    dev_mode: bool = False  # also take the fake camera stick of Block 5.1
    # Delete sent clips from the camera after the server's receipt (decision D2). Off unless client.toml says
    # so: install.ps1 turns it on for mom's laptop, so a test stick on Jure's laptop is never emptied by surprise.
    wipe_camera: bool = False
    keep_raw_days: int = 30  # raw clips on this laptop: days after she took the finished video (raw.py, D27); 0: never delete
    finished_dir: str = ""  # where "Preuzmi video" puts videos; empty: Videos\\Gotovi videi (finished.py, D24)


def app_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent


def load(path: Path | None = None) -> Config:
    path = path or app_dir() / "client.toml"
    if not path.exists():
        return Config()
    data = tomllib.loads(path.read_text(encoding="utf-8-sig"))  # PowerShell 5.1 writes UTF-8 with a BOM
    return Config(
        server_url=str(data.get("server_url", Config.server_url)),
        device_token=str(data.get("device_token", "")),
        dev_mode=bool(data.get("dev_mode", False)),
        wipe_camera=bool(data.get("wipe_camera", False)),
        keep_raw_days=int(data.get("keep_raw_days", 30)),
        finished_dir=str(data.get("finished_dir", "")),
    )
