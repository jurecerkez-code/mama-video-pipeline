"""Mom's laptop: her program as install.ps1 leaves it, the camera, and her clicks in a real browser."""
from __future__ import annotations

import atexit
import json
import os
import shutil
import subprocess
import sys
import time
import tomllib
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]

from server import Broken, check, wait  # noqa: E402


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

    def put_away(self) -> None:
        self.page.locator("#videos-back").click()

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
        time.sleep(3)           # her program looks at the drives every two seconds, and no hand plugs in the next one sooner

    def camera_clips(self) -> list[str]:
        return sorted(p.name for p in self.usb.rglob("*") if p.is_file())

    def last_look(self) -> None:
        self.shot("stalo")

    def log(self) -> str:
        p = self.app / "mama_uploader.log"
        return p.read_text(encoding="utf-8", errors="replace") if p.exists() else ""


class Installed(Laptop):
    """The real thing on Windows: MamaUploader.exe, put there by the line `mamactl device add` prints, in its own WebView2 window. Playwright
    reaches that window over the port WebView2 opens when this test asks for it. The camera is a folder under a drive letter."""
    DRIVE, PORT = "X:", 9333

    def __init__(self, work: Path, line: str, exe: Path, playwright, shots: Path | None):
        self.shots, self.browsers, self.line, self.dialog = shots, playwright.chromium, line, None
        self.home, self.app = Path.home(), Path(os.environ["LOCALAPPDATA"]) / "MamaUploader"
        self.icon = Path(self.home) / "Desktop" / "Nutricentar.lnk"
        self.env = self.open_port()
        self.cable = self.page = self.browser = self.shelf = None
        self.errors: list[str] = []
        beside = Path(self.env["TEMP"]) / "MamaUploader.exe"          # install.ps1 looks here before it goes to GitHub
        shutil.copyfile(exe, beside)
        said = subprocess.run(["powershell", "-NoProfile", "-Command", line], env=self.env, capture_output=True).stdout.decode("utf-8", "replace")
        beside.unlink()
        print(said)
        check(said.count("[OK]") == 3 and "[!!]" not in said, "the installer is not happy")
        self.turn_off()                                               # it opens the window once; the test begins with a laptop that was just switched on

    def open_port(self) -> dict:
        """WebView2 gets the port from the environment, but not in a program that runs as administrator (FACTS W10), as everything does
        on GitHub: there only the policy of the machine counts."""
        flags = f"--remote-debugging-port={self.PORT} --autoplay-policy=no-user-gesture-required"
        policy = [r"HKLM\Software\Policies\Microsoft\Edge\WebView2\AdditionalBrowserArguments", "/v", "MamaUploader.exe"]
        if subprocess.run(["reg", "add", *policy, "/d", flags, "/f"], capture_output=True).returncode:
            return {**os.environ, "WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS": flags}
        atexit.register(subprocess.run, ["reg", "delete", *policy, "/f"], capture_output=True)
        return dict(os.environ)

    def turn_on(self) -> None:
        subprocess.Popen([str(self.app / "MamaUploader.exe"), "--background"], cwd=self.app, env=self.env)

    def turn_off(self) -> None:
        if self.browser:
            self.browser.close()
        subprocess.run(["taskkill", "/f", "/t", "/im", "MamaUploader.exe"], capture_output=True)
        self.page = self.browser = None

    def click_icon(self) -> None:
        subprocess.run(["cmd", "/c", "start", "", str(self.icon)], env=self.env, check=True)

    def freeze(self) -> None:
        import psutil
        for p in psutil.process_iter(["name"]):
            if p.info["name"] == "MamaUploader.exe":
                p.suspend()
        self.page = None            # its window is gone with it: the next one is found again

    def put_away(self) -> None:
        """Down to the taskbar, as many people do it instead of closing: the icon and a finished video have to bring it back."""
        import ctypes
        ctypes.windll.user32.ShowWindow(ctypes.windll.user32.FindWindowW(None, "Nutricentar"), 6)       # SW_MINIMIZE

    def visible(self) -> bool:
        import ctypes
        user = ctypes.windll.user32
        w = user.FindWindowW(None, "Nutricentar")
        return bool(w and user.IsWindowVisible(w) and not user.IsIconic(w))

    def screen(self) -> str:
        if self.page is None:
            self.browser = self.browsers.connect_over_cdp(f"http://127.0.0.1:{self.PORT}")
            self.page = self.browser.contexts[0].pages[0]
            self.page.on("pageerror", lambda e: self.errors.append(str(e)))
        return super().screen()

    def on(self, *names: str, seconds: float = 30) -> str:
        seen = [""]

        def there():
            if not self.visible():
                seen[0] = "her window is hidden"
                return None
            try:
                seen[0] = self.screen()
            except Exception as exc:  # noqa: BLE001 - the window is there before its page is
                seen[0] = f"{type(exc).__name__}: {exc}"
                return None
            return seen[0] if seen[0] in names else None
        try:
            return wait(f"screen {' or '.join(names)}", there, seconds + 30)
        except Broken as exc:
            raise Broken(f"{exc}; last seen: {seen[0]}") from None

    def last_look(self) -> None:
        """The whole desktop, when something broke: what a person in front of it would see."""
        from PIL import ImageGrab
        ImageGrab.grab().save(self.shots / "99-zaslon.png")

    def plug_in(self, shelf: Path) -> None:
        subprocess.run(["subst", self.DRIVE, str(shelf)], check=True)
        self.shelf = shelf

    def unplug(self) -> None:
        subprocess.run(["subst", self.DRIVE, "/d"], check=True)
        time.sleep(3)

    def camera_clips(self) -> list[str]:
        return sorted(p.name for p in self.shelf.rglob("*") if p.is_file())

    def python(self, code: str) -> str:
        code = f"import sys; sys.path.insert(0, {str(ROOT / 'client')!r}); from pathlib import Path; from mama_uploader import config; config.app_dir = lambda: Path({str(self.app)!r}); " + code
        r = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True)
        check(r.returncode == 0, r.stderr[-800:])
        return r.stdout.strip()
