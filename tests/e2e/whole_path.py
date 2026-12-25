"""The whole path, the way mom and Jure use it, on one computer and with nobody to help (docs/POPIS: "definition of done").

    python tests/e2e/whole_path.py [--keep DIR] [--shots]             the server on this computer, 15 to 20 minutes
    python tests/e2e/whole_path.py --exe MamaUploader.exe             on Windows: the installed program in its real window
    python tests/e2e/whole_path.py --machine NAME --url URL --clip F  a whole Ubuntu that setup.sh made, in the container NAME

She plugs in the camera, the window opens, she sends a clip with her text; the server makes the video and mails it; Jure releases
it; her window opens by itself; she watches it, changes the title, then says something in her own words; she takes the video and the
rest is deleted. Then the bad days: no server while she sends a recipe with its Word file, a power cut in the middle of a render,
the same clip twice, a camera that only charges, a recording that is broken. Then a series, recorded in the wrong order. At the end
the nights of four months go by, and the check is what is left on both disks.

Real: her program (ui.run with its page), the camera watcher, upload, inbox, queue, worker, editor, HyperFrames graphics, gate,
versions, mail, review page, clean-up; with --machine also Ubuntu, systemd, the installer, Hermes itself and Whisper. Stand ins: the
camera (a folder with a drawn woman who speaks in tones), Whisper's ears, Hermes' judgement, Nebius, Gmail and the window frame
(stand_ins/, world.py). What only the real thing can prove is in POSTAVLJANJE.md, part 3.
"""
from __future__ import annotations

import argparse
import contextlib
import datetime as dt
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
import clip as clips  # noqa: E402
import world  # noqa: E402
from laptop import Installed, Laptop  # noqa: E402
from server import Broken, Here, Machine, Server, check, wait  # noqa: E402

STEPS: list[tuple[str, float]] = []
T0 = time.monotonic()


def step(text: str) -> None:
    STEPS.append((text, time.monotonic()))
    print(f"\n[{time.monotonic() - T0:6.1f} s] {text}", flush=True)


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
        return state == "done" and f"v{n}" in s.versions(job)
    wait(f"version {n} of {job}", there, seconds * s.slow, every=1)


def on_her_voice(work: Path, s: Server, job: str) -> None:
    """Every caption of the finished video comes with the word she says. Jure saw what no check had measured (25 Dec 2026)."""
    said = json.loads(s.read(f"jobs/{job}/work/captions.json"))
    c = json.loads(s.read(f"jobs/{job}/work/sync.json")).get("captions")
    if c:                                            # a real recording: the second model listened to the finished video
        off, far, n, worst = c["median_ms"] / 1000, c["far"], c["words"], c["worst"]
    else:
        (f := work / "look.mp4").write_bytes(s.read(f"jobs/{job}/out.mp4"))
        got = clips.captions_off(f, said); far = sum(abs(x) > 0.15 for x, _ in got); n = len(got)
        off, worst = sorted(x for x, _ in got)[n // 2] if got else 9.9, sorted(got, key=lambda x: -abs(x[0]))[:5]
    print(f"  captions against her voice: {off * 1000:+.0f} ms, {far} of {n} words far off")
    check(n >= 5 and abs(off) <= 0.08 and far <= n * 0.05, f"the captions do not follow her voice: {off:.3f} s, {far} of {n} words, {worst}")


def shelf_of(work: Path, name: str, when: dt.datetime | None = None, tint: int = 0, real: Path | None = None, says=clips.SENTENCES) -> Path:
    """A camera that lies on the shelf: the folder that will be its drive, with one clip. The same name again: one more clip on it."""
    root = work / name / "E"
    if real is None:
        return clips.make(root, when, says, tint).parents[2]
    f = root / "DCIM" / "DJI_001" / f"DJI_{(when or dt.datetime.now()):%Y%m%d%H%M%S}_0001_D.MP4"
    f.parent.mkdir(parents=True, exist_ok=True)
    if tint:                    # another recording for the server, with the same picture and sound
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(real), "-c", "copy", "-metadata", f"comment={tint}", str(f)], check=True)
    else:
        shutil.copyfile(real, f)
    return root


def word_file(path: Path, lines: list[str]) -> Path:
    """Her recipe the way she has it, in Word."""
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("word/document.xml", '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body>'
                   + "".join(f"<w:p><w:r><w:t>{x}</w:t></w:r></w:p>" for x in lines) + "</w:body></w:document>")
    return path


def send_clip(m: Laptop, shelf: Path, text: str, recipe: str = "", doc: Path | None = None) -> None:
    m.plug_in(shelf)
    m.on("start")
    screen = "recipe" if recipe else "single"
    m.page.get_by_role("button", name="Recept" if recipe else "Jedan video").click()
    if recipe:
        m.page.locator("#recipe-name").fill(recipe)
    m.page.locator(f"#t-{screen}").fill(text)
    if doc:
        m.dialog.write_text(str(doc), encoding="utf-8")
        m.page.locator(f"#{screen}").get_by_role("button", name="Odaberi datoteku").click()
        wait("the Word file is on the screen", lambda: doc.name in m.page.locator(f"#{screen}").inner_text(), 10)
        m.dialog.unlink()
        m.shot("recept")
    m.page.locator(f"#{screen}").get_by_role("button", name="Pošalji").click()


def main() -> int:
    global T0
    T0 = time.monotonic()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--keep", type=Path, help="work in this folder and leave everything there to look at")
    ap.add_argument("--shots", action="store_true", help="a picture of every screen she passes, in <keep>/shots")
    ap.add_argument("--machine", help="the container with a server that setup.sh installed; its settings point to ports 2525 (Gmail) and 9999 (Nebius)")
    ap.add_argument("--url", help="with --machine: the address of its inbox")
    ap.add_argument("--exe", type=Path, help="on Windows: this MamaUploader.exe, installed and used for real, instead of the program from source")
    ap.add_argument("--clip", type=Path, help="with --machine: a real recording, because there Whisper listens for real")
    ap.add_argument("--series", action="store_true", help="only the day of the installation and the series: a whole machine needs an hour for that alone")
    a = ap.parse_args()
    from playwright.sync_api import sync_playwright
    work = a.keep.resolve() if a.keep else Path(tempfile.mkdtemp(prefix="mama_e2e_"))
    work.mkdir(parents=True, exist_ok=True)
    shots = work / "shots" if a.shots else None
    if shots:
        shots.mkdir(exist_ok=True)
    gmail, nebius = world.Gmail(work / "gmail", 2525 if a.machine else 0), world.Nebius(9999 if a.machine else 0)
    s: Server = Machine(a.machine, a.url) if a.machine else Here(work, gmail, nebius)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(args=["--autoplay-policy=no-user-gesture-required"],
                                     executable_path=os.environ.get("MAMA_E2E_CHROME") or None)
        try:
            walk(work, s, gmail, nebius, browser, shots, a.clip, a.exe and a.exe.resolve(), pw, a.series)
        except (Broken, Exception) as exc:  # noqa: BLE001 - the report below is what somebody needs
            print(f"\nBROKEN: {type(exc).__name__}: {exc}\n", flush=True)
            for name in ("inbox", "worker"):
                print(f"--- {name}\n{s.tail(name)}", flush=True)
            for m in LAPTOPS:
                print("--- her program\n" + "\n".join(m.log().splitlines()[-40:]), flush=True)
                if shots:
                    with contextlib.suppress(Exception):
                        m.last_look()
            return 1
        finally:
            s.off()
            if LAPTOPS:
                LAPTOPS[0].turn_off()
            browser.close()
            if not a.keep:
                shutil.rmtree(work, ignore_errors=True)
    print(f"\nPASS: the whole path in {time.monotonic() - T0:.0f} s, {len(STEPS)} steps")
    return 0


LAPTOPS: list[Laptop] = []


def a_series(work: Path, s: Server, gmail: world.Gmail, m: Laptop, real: Path | None) -> tuple[str, list[str]]:
    """Her second button. Returns the job she sent and the videos it became."""
    step("Mom: a series of two parts, recorded in the wrong order, all her texts in one go")
    n, have = len(gmail.letters), set(s.jobs())
    late = dt.datetime.now() + dt.timedelta(seconds=120)
    shelf_of(work, "shelf4", late, 3, real, clips.SECOND)
    m.plug_in(shelf_of(work, "shelf4", late + dt.timedelta(seconds=60), 4, real))
    m.on("start")
    check("2 snimke" in m.page.locator("#start [data-chip]").inner_text(), "the chip does not say 2 snimke")
    m.page.get_by_role("button", name="Serijal").click()
    m.page.locator("#series-name").fill("Umor")
    while m.page.locator("#parts").inner_text() != "2":
        m.page.locator("#minus").click()
    m.page.locator("#t-series").fill("" if real else f"Dio 1\n{' '.join(clips.SENTENCES)}\n\nDio 2\n{' '.join(clips.SECOND)}")
    m.shot("serijal")
    m.page.locator("#series").get_by_role("button", name="Pošalji").click()
    m.on("done", seconds=120)
    m.page.locator("#ok").click()
    wait("the camera is empty", lambda: not m.camera_clips(), 90, every=1)
    m.unplug()
    whole = wait("the series is on the server", lambda: next((j for j in s.jobs() if j not in have), None), 30)
    parts = [f"{whole}-1", f"{whole}-2"]

    def divided():
        state = s.jobs().get(whole)
        check(state not in ("held", "failed"), f"the series stopped: {state}")
        return state == "parts"
    wait("every clip goes to its part", divided, 600 * s.slow, every=1)
    for k, part in enumerate(parts, 1):                # she is not there: the window waits with the first one until the second comes
        finished(s, part)
        cfg = json.loads(s.read(f"jobs/{part}/config.json"))
        check(cfg["series"] == f"UMOR {k}/2" and (real or cfg["title"] == ("ZAŠTO SMO UMORNI POSLIJE RUČKA", "KOLIKO VODE TREBAŠ POPITI")[k - 1]),
              f"part {k} is {cfg['series']}: {cfg['title']}")
    sent = [(x[0], x[1]["Subject"]) for x in gmail.letters[n:] if "mama-pipeline" not in x[1]["Subject"]]
    check(sent == [(["mama@example.com"], f"Serijal Umor: dio {k} od 2 je gotov") for k in (1, 2)], f"mails for the series: {sent}")
    wait("the window counts both", lambda: "Broj gotovih videa: 2" in m.page.locator("#ready-lead").inner_text() and m.on("ready"), 90, every=1)
    m.shot("serijal-gotov")
    m.page.locator("#ready-open").click()
    m.on("videos")
    for k in (1, 2):
        m.page.locator(".vitem", has_text=f"Umor {k} od 2").click()
        m.on("video")
        m.page.locator("#download").click()
        wait("the part is saved", lambda: "Video je spremljen" in m.page.locator("#saved").inner_text(), 60)
        m.page.locator("#video-back").click()
        m.on("videos")
    m.page.locator("#videos-back").click()
    got = sorted(p.relative_to(m.finished).as_posix() for p in m.finished.rglob("*.mp4") if "Umor" in p.parent.name)
    check(len(got) == 2 and len({x.split("/")[0] for x in got}) == 1 and "/1 od 2 " in got[0] and "/2 od 2 " in got[1], f"the folder of the series: {got}")
    return whole, parts


def walk(work: Path, s: Server, gmail: world.Gmail, nebius: world.Nebius, browser, shots, real: Path | None = None, exe: Path | None = None, pw=None,
         only_series: bool = False) -> None:
    # ---------------------------------------------------------------- the day of the installation
    step("Jure: the server starts, mom's laptop gets its token, the program is installed and waits")
    s.start("inbox")
    m = Installed(work, s.install_line(), exe, pw, shots) if exe else Laptop(work, *s.token(), browser, shots)
    s.start("worker")
    LAPTOPS.append(m)
    m.turn_on()
    time.sleep(3)
    check(not m.visible(), "the program must stay hidden until the camera comes")
    before = len(gmail.letters)
    s.ctl("test-mail")
    check(len(gmail.letters) == before + 1 and gmail.letters[-1][0] == ["jure@example.com"], "the test mail did not come")
    before += 1
    if only_series:
        s.ctl("mode", "auto")
        a_series(work, s, gmail, m, real)
        print(f"  the server's data now: {s.mb():.0f} MB")
        for days in (1, 8, 31, 62, 121):
            s.night(days)
        print(f"  after four months: {s.mb():.0f} MB, {s.mb('selftest'):.0f} MB of it the clip of the Sunday trial")
        return

    # ---------------------------------------------------------------- the first video
    step("Mom: the camera on the cable only charges, the window says what to tap; then the clips are there")
    shelf = shelf_of(work, "shelf", real=real)
    name = next(p.name for p in shelf.rglob("*.MP4"))
    shutil.copytree(shelf, work / "again" / "E")
    if m.cable:
        m.cable.write_text("DJI")
        m.on("charging", seconds=40)
        m.shot("samo-se-puni")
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
    check(took < 45 or real, f"she waited {took:.0f} s after a clip of a few MB")
    check("Možeš izvaditi kameru" in m.page.locator("#done-lead").inner_text(), "she is not told that she may unplug")
    job = wait("the job", lambda: next(iter(s.jobs()), None), 10)
    m.page.locator("#ok").click()
    wait("the window hides", lambda: not m.visible(), 5)
    wait("the camera is empty", lambda: not m.camera_clips(), 90, every=1)
    m.unplug()
    if m.cable:
        m.cable.unlink()
    check(any(m.raw.rglob(name)), "no copy of the clip on her laptop")

    step("Mom: opens Nutricentar while the server works")
    m.click_icon()
    m.on("videos")
    wait("a step she can read", lambda: re.search(r"od 4", m.page.locator("#vlist").inner_text()), 60 * s.slow)
    m.shot("radim")
    m.put_away()
    wait("the window goes away", lambda: not m.visible(), 5)
    m.click_icon()
    m.on("videos")
    m.put_away()                    # until the finished video calls her
    wait("the window goes away", lambda: not m.visible(), 5)

    step("Server: joins, listens, decides, renders, checks, mails it to Jure")
    finished(s, job)
    drawn = json.loads(s.read(f"jobs/{job}/versions/v1/graphics.json"))
    check(drawn["drawn"], f"no HyperFrames graphic in the video: {drawn}")
    to, letter = gmail.letters[-1]
    check(to == ["jure@example.com"] and "je gotov" in letter["Subject"], f"the mail went to {to}: {letter['Subject']}")
    got = work / "gmail" / "video.mp4"
    got.write_bytes(world.video_of(letter))
    p = probe(got)
    check(p["size"] == (1080, 1920) and p["sound"] and p["s"] > 10, f"the video in the mail is not right: {p}")
    on_her_voice(work, s, job)
    if isinstance(s, Machine):
        check(len(nebius.sessions) >= 2 and "terminal" in nebius.sessions[0]["tools"], f"no real Hermes session: {len(nebius.sessions)}")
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
    step("Mom: stops it, writes another title and corrects a caption, sends")
    m.page.locator("#play").click()
    m.page.locator(".kind", has_text="Naslov").click()
    m.page.locator("#f-text").fill("POVRĆE PRIJE KRUHA")
    m.page.locator("#f-save").click()
    m.page.locator("#play").click()                              # and at the next place she stops it again
    time.sleep(0.5)
    m.page.locator("#play").click()
    m.page.locator(".kind", has_text="Titlovi").click()
    first, *rest = m.page.locator("#f-text").input_value().rstrip(".?!").split()
    hers = " ".join([first, "baš", *rest])                       # one word more, and she leaves out the full stop
    m.page.locator("#f-text").fill(hers)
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
    now = " ".join(w["w"] for w in json.loads(s.read(f"jobs/{job}/work/captions.json")))
    check(hers in now, f"her caption did not arrive: {hers!r} is not in {now[:300]!r}")
    check(s.read(f"jobs/{job}/work/render.log").decode().count("zoom done") == 1, "a caption and a title made the whole picture again")
    on_her_voice(work, s, job)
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
    check(s.versions(job) == ["v3"], f"versions on the server after the download: {s.versions(job)}")
    sent = [x[1]["Subject"] for x in gmail.letters[before:] if "mama-pipeline" not in x[1]["Subject"]]
    check(len(sent) == 3, f"mails for 3 versions: {sent}")
    m.page.locator("#video-back").click()
    m.on("videos")
    m.shot("moji-videi")
    m.page.locator("#videos-back").click()

    # ---------------------------------------------------------------- the bad days
    step("From now on straight to mom. The server is off while she sends a recipe")
    s.ctl("mode", "auto")
    s.stop("inbox")
    amounts = ["Juha od bundeve", "1 kg bundeve, 2 mrkve, 1 žličica đumbira"]
    doc = word_file(work / "Juha od bundeve.docx", amounts) if m.dialog else None      # the real Windows dialog has nobody to click in it
    send_clip(m, shelf_of(work, "shelf2", dt.datetime.now() + dt.timedelta(seconds=60), 1, real), "" if doc else "\n".join(amounts), "Juha od bundeve", doc)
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
    wait("the render runs", lambda: s.jobs().get(second) == "render", 600 * s.slow, every=0.5)
    time.sleep(4 * s.slow)
    s.stop("worker")
    s.start("worker")
    finished(s, second)
    new = [(x[0], x[1]["Subject"], world.text_of(x[1])) for x in gmail.letters[n:] if "mama-pipeline" not in x[1]["Subject"]]     # a real night may pass on a real server
    check([x[0] for x in new] == [["mama@example.com"]], f"mails after the power cut: {[x[:2] for x in new]}")
    task = s.read(f"jobs/{second}/task.md").decode()
    check("Juha od bundeve" in task and "1 kg bundeve" in task + "".join(s.read(f"jobs/{second}/package/prilozi/{x}").decode() for x in
          s.names(f"jobs/{second}/package/prilozi") if x.endswith(".txt")), f"Hermes never saw her recipe: {task[:1500]}")
    to_her = new[0][2]
    check(to_her.startswith("Bok mama") and "http" not in to_her, f"the mail to mom: {to_her}")
    m.on("ready", seconds=90)
    m.page.locator("#ready-later").click()
    wait("the window hides", lambda: not m.visible(), 5)

    step("Mom: the first clip is still on the camera: it goes, and nothing is sent twice")
    have = set(s.jobs())
    m.plug_in(work / "again" / "E")
    m.on("done", seconds=30)
    check("već poslane" in m.page.locator("#done-lead").inner_text(), m.page.locator("#done-lead").inner_text())
    m.shot("vec-poslane")
    wait("the camera is empty", lambda: not m.camera_clips(), 60, every=1)
    m.page.locator("#ok").click()
    m.unplug()

    step("Mom: takes the same clip from her laptop once more: no second video, and she is told where it is")
    if m.dialog:                # the real Windows dialog has nobody to click in it
        m.dialog.write_text(str(next(m.raw.rglob(name))), encoding="utf-8")
        m.click_icon()
        m.on("videos")
        m.page.locator("#videos-new").click()
        m.on("start")
        m.page.get_by_role("button", name="Jedan video").click()
        m.page.locator("#t-single").fill(" ".join(clips.SENTENCES))
        m.page.locator("#single").get_by_role("button", name="Pošalji").click()
        m.on("done", seconds=120)
        check("video već napravljen" in m.page.locator("#done-lead").inner_text(), m.page.locator("#done-lead").inner_text())
        m.shot("vec-napravljen")
        m.page.locator("#ok").click()
    check(set(s.jobs()) == have, "the same clip made a second video")

    step("Mom: a recording that is broken. Jure hears why, she reads that he looks at it, and nothing else stops")
    n = len(gmail.letters)
    broken = work / "shelf3" / "E" / "DCIM" / "DJI_001" / f"DJI_{dt.datetime.now() + dt.timedelta(seconds=90):%Y%m%d%H%M%S}_0001_D.MP4"
    broken.parent.mkdir(parents=True)
    broken.write_bytes(os.urandom(400_000))
    send_clip(m, work / "shelf3" / "E", "")
    m.on("done", seconds=120)
    m.page.locator("#ok").click()
    m.unplug()
    third = wait("its job", lambda: next((j for j in s.jobs() if j not in have), None), 30)
    wait("the job stops", lambda: s.jobs()[third] in ("held", "failed"), 300 * s.slow, every=1)
    told = wait("Jure hears it", lambda: next((x for x in gmail.letters[n:] if third in world.text_of(x[1])), None), 60)
    check(told[0] == ["jure@example.com"], f"the reason went to {told[0]}")
    to_her = wait("mom hears that it takes longer", lambda: [world.text_of(x[1]) for x in gmail.letters[n:] if x[0] == ["mama@example.com"]], 60)
    check(len(to_her) == 1 and "treba još malo" in to_her[0] and third not in to_her[0] and "otvoriti" not in to_her[0], f"what mom got: {to_her}")
    m.click_icon()
    m.on("videos")
    wait("she reads who has it", lambda: "Jure ga gleda" in m.page.locator("#vlist").inner_text(), 30)
    m.shot("jure-ga-gleda")
    m.page.locator("#videos-back").click()
    check(s.ctl("idle").strip() == "slobodan", "the server still works on something")

    whole, parts = a_series(work, s, gmail, m, real)

    if exe:
        step("Her program stands still for good. She clicks the icon, and it is there again")
        m.freeze()
        m.click_icon()
        m.on("videos", seconds=150)
        m.page.locator("#videos-back").click()

    # ---------------------------------------------------------------- what is left
    step("The nights of four months: working files go, the finished videos stay")
    print(f"  the server's data now: {s.mb():.0f} MB")
    s.night(1)
    check(not [x for x in s.names(f"jobs/{job}/package") if x.upper().endswith(".MP4")], "the clips of a video she took stay on the server")
    print(f"  after the first night: {s.mb():.0f} MB")
    for days in (8, 31, 62, 121):
        s.night(days)
    left, trial, videos = s.mb(), s.mb("selftest"), [job, second, *parts]
    print(f"  after four months: {left:.0f} MB, {trial:.0f} MB of it the clip of the Sunday trial")
    check(set(s.jobs()) == {*videos, whole}, f"jobs after four months: {s.jobs()}")
    check(s.versions(job) == ["v3"] and "out.mp4" in s.names(f"jobs/{job}/versions/v3"), "a finished video is gone")
    programs, room = [x for x in s.names("client") if x.endswith(".exe")], s.mb("client")       # the one she has and the one before it
    check(len(programs) <= 2, f"old copies of her program stay on the server: {programs}")
    check(trial <= 600 and left - trial - room < 6 + 25 * len(videos), f"{left:.0f} MB left: her program {room:.0f} MB and {len(videos)} videos as they go into a mail")
    m.turn_off()
    freed = m.python("from mama_uploader import config, package, raw; import datetime as dt; "
                     "print(raw.clean(package.videos_dir(), config.app_dir(), 30, lambda job: True, dt.date.today() + dt.timedelta(days=31)))")
    kept = [p.name for p in m.raw.rglob("*.MP4")]
    check(int(freed) > 0 and name not in kept, f"her own copy of a clip whose video she took: {kept}")
    check(len([p for p in m.finished.rglob("*.mp4")]) == 3, "a finished video on her laptop is gone")
    check(not m.errors, f"errors in her window: {m.errors}")


if __name__ == "__main__":
    raise SystemExit(main())
