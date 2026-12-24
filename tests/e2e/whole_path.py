#!/usr/bin/env python3
"""The whole path, once, the way mom and Jure walk it (docs/PRD.md, definition of done), with real clicks on the real screens.

    python tests/e2e/whole_path.py [--keep DIR] [--clip FILE] [--shots]

She plugs in the camera, sends, unplugs. The server cuts the video and mails it to Jure, he lets her see it, her program opens by
itself, she watches, changes the title, asks for something in her own words, takes the video, and what was only needed on the
way is deleted. Then the bad days: no server, a power cut in the middle of a render, the same clip twice, a video that fails.

Real: her program (ui.run with its page), the camera watcher, upload, inbox, queue, worker, editor, HyperFrames graphics, gate,
versions, mail, review page, clean-up. Stand ins: the camera (a folder with a drawn woman who speaks in tones), Whisper's ears, Hermes'
judgement, Nebius, Gmail and the window frame (stand_ins/, world.py). What only the real thing can prove is listed at the end.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import time
import tomllib
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
import clip as clips  # noqa: E402
import world  # noqa: E402

STEPS: list[tuple[str, float]] = []


class Broken(AssertionError):
    pass


def check(ok, what: str) -> None:
    if not ok:
        raise Broken(what)


def step(text: str) -> None:
    STEPS.append((text, time.monotonic()))
    print(f"\n[{time.monotonic() - T0:6.1f} s] {text}", flush=True)


def wait(what: str, cond, seconds: float, every: float = 0.25):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        got = cond()
        if got:
            return got
        time.sleep(every)
    raise Broken(f"waited {seconds:.0f} s for: {what}")


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class Server:
    """Jure's server on this computer: its settings, its inbox, its worker, and mamactl as he types it."""

    def __init__(self, work: Path, gmail: world.Gmail, nebius: world.Nebius):
        self.work, self.data = work / "server", work / "server" / "data"
        self.data.mkdir(parents=True)
        self.port, self.procs = free_port(), {}
        self.url = f"http://127.0.0.1:{self.port}"
        music = self.work / "music.mp3"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "sine=f=220:d=60", "-af", "tremolo=f=2:d=0.5", str(music)], check=True)
        stand = HERE / "stand_ins"
        nt = os.name == "nt"
        editor = self.work / ("editor-python.cmd" if nt else "editor-python")
        hermes = self.work / ("hermes.cmd" if nt else "hermes")
        py = os.environ.get("MAMA_EDITOR_PY") or sys.executable
        if nt:
            editor.write_text(f'@set "PYTHONPATH={stand}"\r\n@"{py}" %*\r\n', encoding="utf-8")
            hermes.write_text(f'@"{sys.executable}" "{stand / "hermes.py"}" %*\r\n', encoding="utf-8")
        else:
            editor.write_text(f'#!/bin/sh\nPYTHONPATH="{stand}" exec "{py}" "$@"\n', encoding="utf-8")
            hermes.write_text(f'#!/bin/sh\nexec "{sys.executable}" "{stand / "hermes.py"}" "$@"\n', encoding="utf-8")
            editor.chmod(0o755), hermes.chmod(0o755)
        self.env_file = self.work / "mama.env"
        self.env_file.write_text("\n".join([
            f"DATA_DIR={self.data}", "PIPELINE_MODE=shadow", "INBOX_BIND=127.0.0.1", f"INBOX_PORT={self.port}", f"REVIEW_BASE_URL={self.url}",
            f"NEBIUS_BASE_URL={nebius.url}", "NEBIUS_API_KEY=test-key", "MAMA_VLM_GATE=1", "SMTP_HOST=localhost", f"SMTP_PORT={gmail.port}",
            "SMTP_USER=jure@example.com", f"SMTP_APP_PASSWORD={world.PASSWORD}", "MAIL_JURE=jure@example.com", "MAIL_MOM=mama@example.com",
            f"MAMA_MUSIC={music}", "MAMA_RENDER_PRESET=ultrafast", "MAMA_MIN_FREE_GB=1", "MAMA_GUARD_PCT=0.5", "MAMA_NOTIFY=0", "MAMA_MIRROR=0"]) + "\n", encoding="utf-8")
        self.env = {**os.environ, "MAMA_ENV": str(self.env_file), "MAMA_EDITOR_PY": str(editor), "MAMA_HERMES": str(hermes),
                    "SSL_CERT_FILE": str(gmail.crt), "PYTHONUTF8": "1"}

    def ctl(self, *args: str, ok=(0,)) -> str:
        r = subprocess.run([sys.executable, str(ROOT / "server" / "mamactl.py"), *args], env=self.env, capture_output=True, text=True, encoding="utf-8")
        check(r.returncode in ok, f"mamactl {' '.join(args)} ended with {r.returncode}: {(r.stdout + r.stderr)[-1500:]}")
        return r.stdout

    def start(self, name: str) -> None:
        log = open(self.work / f"{name}.log", "ab")
        self.procs[name] = subprocess.Popen([sys.executable, str(ROOT / "server" / "mamactl.py"), {"inbox": "dev"}.get(name, name)],
                                            env={**self.env, "PYTHONUNBUFFERED": "1"}, stdout=log, stderr=subprocess.STDOUT, start_new_session=os.name != "nt")
        if name == "inbox":
            wait("the inbox answers", self.answers, 30)

    def answers(self) -> bool:
        try:
            with urllib.request.urlopen(self.url + "/v1/health", timeout=2) as r:
                return r.status == 200
        except OSError:
            return False

    def stop(self, name: str) -> None:
        """A power cut: the process and everything it started are gone at once."""
        p = self.procs.pop(name, None)
        if p is None:
            return
        if os.name == "nt":
            subprocess.run(["taskkill", "/f", "/t", "/pid", str(p.pid)], capture_output=True)
        else:
            try:
                os.killpg(p.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
        p.wait(10)

    def jobs(self) -> dict[str, str]:
        rows = [json.loads(x) for x in self.ctl("jobs", "--last", "50").splitlines() if x.startswith("{")]
        return {r["id"]: r["state"] for r in reversed(rows)}

    def size(self) -> float:
        return sum(p.stat().st_size for p in self.data.rglob("*") if p.is_file()) / 1e6

    def tail(self, name: str, n: int = 40) -> str:
        p = self.work / f"{name}.log"
        return "\n".join(p.read_text(encoding="utf-8", errors="replace").splitlines()[-n:]) if p.exists() else ""


class Laptop:
    """Mom's laptop: the program as install.ps1 leaves it, the camera, and her clicks."""

    def __init__(self, work: Path, token: str, url: str, browser, shots: Path | None):
        self.home, self.usb, self.app, self.shots = work / "mama" / "home", work / "mama" / "usb" / "E", work / "mama" / "app", shots
        self.window, self.dialog, self.browser = work / "mama" / "window.txt", work / "mama" / "dialog.txt", browser
        self.home.mkdir(parents=True), self.usb.parent.mkdir(parents=True)
        shutil.copytree(ROOT / "client", self.app, ignore=shutil.ignore_patterns("build", "dist", "__pycache__", "client.toml"))
        (self.app / "client.toml").write_text(f'server_url = "{url}"\ndevice_token = "{token}"\nfinished_dir = \'\'\ndev_mode = false\n'
                                              "wipe_camera = true\n", encoding="utf-8-sig")
        tomllib.loads((self.app / "client.toml").read_text(encoding="utf-8-sig"))
        self.env = {**os.environ, "HOME": str(self.home), "PYTHONPATH": str(HERE / "stand_ins"), "MAMA_DRIVES": str(self.usb),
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


def probe(p: Path) -> dict:
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width,height:format=duration", "-of", "json", str(p)],
                       capture_output=True, text=True)
    d = json.loads(r.stdout or "{}")
    v = next((s for s in d.get("streams", []) if s["codec_type"] == "video"), {})
    return {"size": (v.get("width"), v.get("height")), "sound": any(s["codec_type"] == "audio" for s in d.get("streams", [])),
            "s": float((d.get("format") or {}).get("duration") or 0)}


def finished(s: Server, job: str, n: int = 1, seconds: float = 900) -> None:
    """Until the server has version n of this video, or says why not."""
    def there():
        state = s.jobs().get(job)
        if state in ("held", "failed", "checked"):
            raise Broken(f"the video stopped: {s.ctl('show', job)}")
        return state == "done" and (s.data / "jobs" / job / "versions" / f"v{n}").is_dir()
    wait(f"version {n} of {job}", there, seconds, every=1)


def send_clip(m: Laptop, shelf: Path, text: str) -> None:
    m.plug_in(shelf)
    m.on("start")
    m.page.get_by_role("button", name="Jedan video").click()
    m.page.locator("#t-single").fill(text)
    m.page.locator("#single").get_by_role("button", name="Pošalji").click()


def main() -> int:
    global T0
    T0 = time.monotonic()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--keep", type=Path, help="work in this folder and leave everything there to look at")
    ap.add_argument("--shots", action="store_true", help="a picture of every screen she passes, in <keep>/shots")
    a = ap.parse_args()
    from playwright.sync_api import sync_playwright
    work = a.keep.resolve() if a.keep else Path(tempfile.mkdtemp(prefix="mama_e2e_"))
    work.mkdir(parents=True, exist_ok=True)
    shots = work / "shots" if a.shots else None
    if shots:
        shots.mkdir(exist_ok=True)
    gmail, nebius = world.Gmail(work / "gmail"), world.Nebius()
    s = Server(work, gmail, nebius)
    m = None
    with sync_playwright() as pw:
        browser = pw.chromium.launch(args=["--autoplay-policy=no-user-gesture-required"],
                                     executable_path=os.environ.get("MAMA_E2E_CHROME") or None)
        try:
            m = walk(work, s, gmail, nebius, browser, shots)
        except (Broken, Exception) as exc:  # noqa: BLE001 - the report below is what somebody needs
            print(f"\nBROKEN: {type(exc).__name__}: {exc}\n", flush=True)
            for name in ("inbox", "worker"):
                print(f"--- {name}\n{s.tail(name)}", flush=True)
            log = work / "mama" / "app" / "mama_uploader.log"
            if log.exists():
                print("--- her program\n" + "\n".join(log.read_text(encoding="utf-8", errors="replace").splitlines()[-40:]), flush=True)
            return 1
        finally:
            for name in list(s.procs):
                s.stop(name)
            if LAPTOPS:
                LAPTOPS[0].turn_off()
            browser.close()
            if not a.keep:
                shutil.rmtree(work, ignore_errors=True)
    print(f"\nPASS: the whole path in {time.monotonic() - T0:.0f} s, {len(STEPS)} steps")
    return 0


LAPTOPS: list[Laptop] = []


def walk(work: Path, s: Server, gmail: world.Gmail, nebius: world.Nebius, browser, shots) -> Laptop:
    # ---------------------------------------------------------------- the day of the installation
    step("Jure: the server starts, mom's laptop gets its token, the program is installed and waits")
    s.start("inbox")
    said = s.ctl("device", "add", "mama-laptop")
    line = re.search(r"-Token (\S+) -Server (\S+)", said)
    check(line and line[2] == s.url, f"the install line does not carry the server's address: {said}")
    s.start("worker")
    m = Laptop(work, line[1], s.url, browser, shots)
    LAPTOPS.append(m)
    m.turn_on()
    time.sleep(3)
    check(not m.visible(), "the program must stay hidden until the camera comes")
    s.ctl("test-mail")
    check(gmail.letters and gmail.letters[0][0] == ["jure@example.com"], "the test mail did not come")

    # ---------------------------------------------------------------- the first video
    step("Mom: plugs in the camera, the window opens by itself")
    shelf = clips.make(work / "shelf" / "E").parents[2]
    name = next(p.name for p in shelf.rglob("*.MP4"))
    m.plug_in(shelf)
    m.on("start", seconds=15)
    check("1 snimka" in m.page.locator("#start [data-chip]").inner_text(), "the chip does not say 1 snimka")
    m.shot("start")
    step("Mom: one video, her text, Pošalji")
    m.page.get_by_role("button", name="Jedan video").click()
    m.page.locator("#t-single").fill(" ".join(clips.SENTENCES))
    m.shot("jedan-video")
    t = time.monotonic()
    m.page.locator("#single").get_by_role("button", name="Pošalji").click()
    m.on("done", seconds=120)
    took = time.monotonic() - t
    m.shot("hvala")
    print(f"  from her click to Hvala: {took:.0f} s")
    check(took < 45, f"she waited {took:.0f} s after a clip of a few MB")
    check("Možeš izvaditi kameru" in m.page.locator("#done-lead").inner_text(), "she is not told that she may unplug")
    job = wait("the job", lambda: next(iter(s.jobs()), None), 10)
    m.page.locator("#ok").click()
    wait("the window hides", lambda: not m.visible(), 5)
    wait("the camera is empty", lambda: not m.camera_clips(), 90, every=1)
    m.unplug()
    check(any(m.raw.rglob(name)), "no copy of the clip on her laptop")

    step("Mom: opens Nutricentar while the server works")
    m.click_icon()
    m.on("videos")
    wait("a step she can read", lambda: re.search(r"od 4", m.page.locator("#vlist").inner_text()), 60)
    m.shot("radim")
    m.page.locator("#videos-back").click()
    wait("the window hides", lambda: not m.visible(), 5)

    step("Server: joins, listens, decides, renders, checks, mails it to Jure")
    finished(s, job)
    v = s.data / "jobs" / job / "versions" / "v1"
    check(probe(v / "out.mp4")["size"] == (1080, 1920), "the video is not 1080x1920")
    drawn = json.loads((v / "graphics.json").read_text(encoding="utf-8"))
    check(drawn["drawn"], f"no HyperFrames graphic in the video: {drawn}")
    to, letter = gmail.letters[-1]
    check(to == ["jure@example.com"] and "je gotov" in letter["Subject"], f"the mail went to {to}: {letter['Subject']}")
    got = work / "gmail" / "video.mp4"
    got.write_bytes(world.video_of(letter))
    p = probe(got)
    check(p["size"] == (1080, 1920) and p["sound"] and p["s"] > 10, f"the video in the mail is not right: {p}")
    time.sleep(3)
    check(not m.visible(), "in shadow mode her window must not open before Jure said yes")

    step("Jure: the link in the mail, Pusti mami")
    link = re.search(r"http\S+/review/login\S+", world.text_of(letter))
    check(link, "no link in the mail")
    jure = browser.new_context()
    page = jure.new_page()
    webmail = work / "gmail" / "webmail.html"
    webmail.write_text(f'<a href="{link[0]}">link</a>', encoding="utf-8")
    page.route("http://mail.example.com/", lambda r: r.fulfill(status=200, content_type="text/html", body=webmail.read_text(encoding="utf-8")))
    page.goto("http://mail.example.com/")
    page.get_by_role("link", name="link").click()                       # from another site, like Gmail in a browser
    page.wait_for_load_state()
    if "Prijava" in page.locator("body").inner_text():
        raise Broken("the link in the mail ends on 'Prijava': " + page.url)
    if page.get_by_role("link", name="ZAŠTO SMO UMORNI").count():
        page.get_by_role("link", name="ZAŠTO SMO UMORNI").click()
    page.locator("#release").click()
    wait("Pusti mami is done", lambda: not page.locator("#release").is_visible(), 10)
    if shots:
        page.screenshot(path=str(shots / "jure-pregled.png"))
    jure.close()

    # ---------------------------------------------------------------- she watches and changes it
    step("Mom: the window opens by itself, she watches the video")
    m.on("ready", seconds=90)
    check("Video je gotov" in m.page.locator("#ready-h").inner_text(), "not the ready screen")
    m.shot("gotov")
    m.page.locator("#ready-open").click()
    m.on("video")
    m.page.locator("#play").click()
    wait("the video plays", lambda: m.page.evaluate("document.querySelector('#player').currentTime") > 0.6, 20)
    m.shot("gleda")
    step("Mom: stops it, writes another title, sends")
    m.page.locator("#play").click()
    m.page.locator(".kind", has_text="Naslov").click()
    m.page.locator("#f-text").fill("POVRĆE PRIJE KRUHA")
    m.page.locator("#f-save").click()
    m.page.locator("#send-changes").click()
    m.on("confirm")
    m.shot("ovo-saljem")
    m.page.locator("#confirm-send").click()
    m.on("sent")
    check("nekoliko minuta" in m.page.locator("#sent-lead").inner_text(), "a new title must take minutes, not an hour")
    m.page.locator("#sent-ok").click()
    finished(s, job, 2)
    m.on("ready", seconds=90)
    check("Nova verzija" in m.page.locator("#ready-h").inner_text(), "not the screen for a new version")
    m.page.locator("#ready-open").click()
    m.on("video")
    check(m.page.locator("#video-h").inner_text() == "POVRĆE PRIJE KRUHA", "the new title is not there")
    check(m.page.locator("#older").is_visible(), "the first version cannot be seen any more")
    step("Mom: says something in her own words, Hermes makes version 3")
    m.page.locator("#general").fill("Sve je super, samo stavi drugi podnaslov")
    m.page.locator("#general-add").click()
    m.page.locator("#send-changes").click()
    m.page.locator("#confirm-send").click()
    m.on("sent")
    m.page.locator("#sent-ok").click()
    finished(s, job, 3)
    m.on("ready", seconds=90)
    m.page.locator("#ready-open").click()
    m.on("video")
    step("Mom: Preuzmi video, the older versions go")
    m.page.locator("#download").click()
    wait("the video is saved", lambda: "Video je spremljen" in m.page.locator("#saved").inner_text(), 60)
    m.shot("spremljeno")
    files = [p for p in m.finished.rglob("*") if p.is_file()]
    check(len(files) == 1 and files[0].name == "Povrće prije kruha.mp4", f"in Gotovi videi: {files}")
    check(probe(files[0])["size"] == (1080, 1920), "the file she took is not a video")
    have = sorted(x.name for x in (s.data / "jobs" / job / "versions").iterdir() if x.name[1:].isdigit())
    check(have == ["v3"], f"versions on the server after the download: {have}")
    check(len(gmail.letters) == 4, f"{len(gmail.letters) - 1} mails for 3 versions")
    m.page.locator("#video-back").click()
    m.on("videos")
    m.shot("moji-videi")
    m.page.locator("#videos-back").click()

    # ---------------------------------------------------------------- the bad days
    step("From now on straight to mom. The server is off while she sends")
    s.ctl("mode", "auto")
    s.stop("inbox")
    shelf = clips.make(work / "shelf2" / "E", dt.datetime.now() + dt.timedelta(seconds=60), tint=1).parents[2]
    send_clip(m, shelf, "")
    m.on("offline", seconds=60)
    m.shot("bez-servera")
    check(m.camera_clips(), "the camera must keep its clips while the server has none")
    m.page.locator("#offline [data-close]").click()
    m.unplug()
    m.turn_off()
    s.start("inbox")
    m.turn_on()
    second = wait("the clip goes by itself after the laptop is on again", lambda: next((j for j in s.jobs() if j != job), None), 90, every=1)
    step("A power cut in the middle of the render: it goes on by itself, one mail, to mom")
    n = len(gmail.letters)
    wait("the render runs", lambda: s.jobs().get(second) == "render", 600, every=0.5)
    time.sleep(4)
    s.stop("worker")
    s.start("worker")
    finished(s, second)
    check(len(gmail.letters) == n + 1 and gmail.letters[-1][0] == ["mama@example.com"], f"mails after the power cut: {[x[0] for x in gmail.letters[n:]]}")
    m.on("ready", seconds=90)
    m.page.locator("#ready-later").click()
    return m


if __name__ == "__main__":
    T0 = time.monotonic()
    raise SystemExit(main())
