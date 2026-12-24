"""Mom's laptop: her program as install.ps1 leaves it, the camera, and her clicks in a real browser."""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tomllib
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]

from server import check, wait  # noqa: E402


class Laptop:
    """Mom's laptop: the program as install.ps1 leaves it, the camera, and her clicks."""

    def __init__(self, work: Path, token: str, url: str, browser, shots: Path | None):
        self.home, self.usb, self.app, self.shots = work / "mama" / "home", work / "mama" / "usb" / "E", work / "mama" / "app", shots
        self.window, self.dialog, self.browser = work / "mama" / "window.txt", work / "mama" / "dialog.txt", browser
        self.cable = work / "mama" / "dji_na_kabelu"           # exists: the camera hangs on the cable (detect.dji_on_cable)
        self.home.mkdir(parents=True), self.usb.parent.mkdir(parents=True)
        shutil.copytree(ROOT / "client", self.app, ignore=shutil.ignore_patterns("build", "dist", "__pycache__", "client.toml"))
        (self.app / "client.toml").write_text(f'server_url = "{url}"\ndevice_token = "{token}"\nfinished_dir = \'\'\ndev_mode = false\n'
                                              "wipe_camera = true\n", encoding="utf-8-sig")
        tomllib.loads((self.app / "client.toml").read_text(encoding="utf-8-sig"))
        self.env = {**os.environ, "HOME": str(self.home), "PYTHONPATH": str(HERE / "stand_ins"), "MAMA_DRIVES": str(self.usb), "MAMA_DJI_USB": str(self.cable),
                    "MAMA_E2E_WINDOW": str(self.window), "MAMA_E2E_DIALOG": str(self.dialog), "COMPUTERNAME": "MAMA-LAPTOP", "PYTHONUTF8": "1"}
        self.proc = self.page = None
        self.errors: list[str] = []

    @property
    def raw(self) -> Path: return self.home / "Videos" / "Nutricentar"
    @property
    def finished(self) -> Path: return self.home / "Videos" / "Gotovi videi"

    def turn_on(self) -> None:
        self.window.unlink(missing_ok=True)
        self.proc = subprocess.Popen([sys.executable, "-m", "mama_uploader", "--background"], cwd=self.app, env=self.env,
                                     stdout=open(self.app.parent / "app.out", "ab"), stderr=subprocess.STDOUT)
        self.at = wait("her program starts", lambda: self.window.exists() and self.window.read_text(encoding="utf-8"), 30)
        self.page = self.browser.new_page(viewport={"width": 1366, "height": 728})
        self.page.on("pageerror", lambda e: self.errors.append(str(e)))
        self.page.goto(self.at)

    def turn_off(self) -> None:
        if self.page:
            self.page.close()
        if self.proc:
            self.proc.kill()
            self.proc.wait(10)
        self.proc = self.page = None

    def python(self, code: str) -> str:
        r = subprocess.run([sys.executable, "-c", "import sys; sys.path.insert(0, '.'); " + code], cwd=self.app, env=self.env, capture_output=True, text=True)
        check(r.returncode == 0, r.stderr[-800:])
        return r.stdout.strip()

    def click_icon(self) -> None:
        subprocess.run([sys.executable, "-c", "import sys; sys.path.insert(0, '.'); from mama_uploader import config, videos; "
                                              "videos.leave_signal(config.app_dir())"], cwd=self.app, env=self.env, check=True)

    def visible(self) -> bool:
        with urllib.request.urlopen(self.at + "/state", timeout=5) as r:
            return json.load(r)["visible"]

    def screen(self) -> str:
        return self.page.evaluate("app._state.current")

    def on(self, *names: str, seconds: float = 30) -> str:
        return wait(f"screen {' or '.join(names)}", lambda: self.visible() and self.screen() in names and self.screen(), seconds)

    def shot(self, name: str) -> None:
        if self.shots:
            self.page.wait_for_timeout(300)
            self.page.screenshot(path=str(self.shots / f"{len(list(self.shots.glob('*.png'))) + 1:02d}-{name}.png"))

    def plug_in(self, shelf: Path) -> None:
        shutil.move(str(shelf), str(self.usb))

    def unplug(self) -> None:
        shutil.rmtree(self.usb)

    def camera_clips(self) -> list[str]:
        return sorted(p.name for p in self.usb.rglob("*") if p.is_file())

    def log(self) -> str:
        p = self.app / "mama_uploader.log"
        return p.read_text(encoding="utf-8", errors="replace") if p.exists() else ""
