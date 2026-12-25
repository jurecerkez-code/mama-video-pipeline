"""Camera detection (Block 5.1): the Pocket 3 by its folders, on its cable or as a card in a reader."""
import shutil
import struct
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "client"))

from mama_uploader import detect, mp4  # noqa: E402


def box(kind: bytes, body: bytes) -> bytes:
    return struct.pack(">I4s", 8 + len(body), kind) + body


def fake_mp4(seconds: float, version: int = 0, moov_last: bool = True, timescale: int = 1000) -> bytes:
    if version == 1:
        mvhd = bytes([1, 0, 0, 0]) + bytes(16) + struct.pack(">IQ", timescale, int(seconds * timescale)) + bytes(80)
    else:
        mvhd = bytes([0, 0, 0, 0]) + bytes(8) + struct.pack(">II", timescale, int(seconds * timescale)) + bytes(80)
    moov = box(b"moov", box(b"mvhd", mvhd) + box(b"trak", bytes(32)))
    parts = [box(b"ftyp", b"isom" + bytes(4) + b"isomavc1"), box(b"mdat", bytes(4096))]
    return b"".join(parts + [moov] if moov_last else [parts[0], moov, parts[1]])


def make_drive(root: Path, files: dict) -> Path:
    for rel, data in files.items():
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data)
    return root


@pytest.mark.parametrize("version,moov_last", [(0, True), (0, False), (1, True)])
def test_mp4_length_from_the_header(tmp_path, version, moov_last):
    f = tmp_path / "a.mp4"
    f.write_bytes(fake_mp4(130.5, version, moov_last))
    assert mp4.duration_seconds(f) == pytest.approx(130.5)


def test_mp4_garbage_gives_none(tmp_path):
    f = tmp_path / "x.mp4"
    f.write_bytes(b"not a video at all")
    assert mp4.duration_seconds(f) is None


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg not installed")
def test_mp4_length_of_a_real_ffmpeg_file(tmp_path):
    f = tmp_path / "real.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=c=green:s=108x192:d=3", "-c:v", "libx264", str(f)], check=True)
    assert mp4.duration_seconds(f) == pytest.approx(3.0, abs=0.1)


POCKET3 = {
    "DCIM/DJI_001/DJI_20261224150200_0002_D.MP4": fake_mp4(115),
    "DCIM/DJI_001/DJI_20261224143200_0001_D.MP4": fake_mp4(130),
    "DCIM/DJI_001/DJI_20261224143200_0001_D.LRF": b"proxy",
    "MISC/something.dat": b"x",
}


def test_pocket3_is_found_with_clips_in_recording_order_and_sidecars(tmp_path):
    cam = detect.find_camera(make_drive(tmp_path, POCKET3))
    assert cam.kind == "pocket3"
    assert [c.name for c in cam.clips] == ["DJI_20261224143200_0001_D.MP4", "DJI_20261224150200_0002_D.MP4"]
    first = cam.clips[0]
    assert first.recorded_at.strftime("%H:%M") == "14:32" and first.duration_s == pytest.approx(130)
    assert [s.name for s in first.sidecars] == ["DJI_20261224143200_0001_D.LRF"]
    w = first.for_window()
    assert w["time"] == "14:32" and w["duration_s"] == 130 and w["recorded_at"] == "2026-12-24T14:32:00"


def test_names_changed_in_the_cameras_own_menu_and_its_sound_files(tmp_path):
    """"Naming Management" adds her own words to folder and file; "Built-in Mic Audio Backup" writes a .WAV beside every clip."""
    cam = detect.find_camera(make_drive(tmp_path, {
        "DCIM/DJI_001_KUHINJA/DJI_20261224143200_0001_D_KUHINJA.MP4": fake_mp4(60),
        "DCIM/DJI_001_KUHINJA/DJI_20261224143200_0001_D_KUHINJA.WAV": b"sound",
        "DCIM/DJI_001_KUHINJA/DJI_20261224143200_0001_D_KUHINJA.LRF": b"proxy",
        "DCIM/DJI_001_KUHINJA/DJI_20261224150000_0002_D_KUHINJA.JPG": b"her photo stays hers"}))
    clip, = cam.clips
    assert clip.recorded_at.strftime("%H:%M") == "14:32"
    assert sorted(s.suffix for s in clip.sidecars) == [".LRF", ".WAV"]


def test_a_card_reader_with_the_cameras_card_works_the_same(tmp_path):
    reader = make_drive(tmp_path / "E", POCKET3)
    assert detect.find_camera(reader).kind == "pocket3"


@pytest.mark.parametrize("files", [
    {"DCIM/100MEDIA/IMG_0001.MP4": fake_mp4(5)},                 # another camera or a USB stick
    {"DCIM/Camera/VID_20261224_143200.mp4": fake_mp4(5)},         # a phone
    {"Dokumenti/skripta.docx": b"PK"},                            # a stick without DCIM
    {"DCIM/DJI_001/DJI_20261224143200_0001_D.LRF": b"proxy"},     # only sidecars
    {"DCIM/DJI_001/DJI_20261224143200_0001_D.MP4": b""},          # an empty file
])
def test_other_drives_are_ignored(tmp_path, files):
    assert detect.find_camera(make_drive(tmp_path, files)) is None


def test_dev_mode_takes_the_fake_camera_stick(tmp_path):
    stick = make_drive(tmp_path, {"DCIM/100MEDIA/clip1.mp4": fake_mp4(4), "DCIM/100MEDIA/clip2.MP4": fake_mp4(6)})
    assert detect.find_camera(stick) is None
    cam = detect.find_camera(stick, dev_mode=True)
    assert cam.kind == "dev" and len(cam.clips) == 2


def test_watcher_reports_a_camera_once_and_its_removal(tmp_path):
    cam_root = make_drive(tmp_path / "F", POCKET3)
    stick = make_drive(tmp_path / "G", {"x.txt": b"x"})
    drives = []
    found, gone = [], []
    w = detect.Watcher(found.append, gone.append, roots=lambda: list(drives))
    w.tick()
    drives += [stick]; w.tick()
    assert not found
    drives += [cam_root]; w.tick(); w.tick()
    assert len(found) == 1 and found[0].root == cam_root
    drives.remove(cam_root); w.tick()
    assert gone == [cam_root]
    drives.remove(stick); w.tick()
    assert gone == [cam_root]
    drives.append(cam_root); w.tick()
    assert len(found) == 2


class FakeWindow:
    """Stands in for the pywebview window: a hidden window loads its page only once it is shown."""

    def __init__(self):
        import threading
        self.visible = False
        self.on_top = False
        self.loaded = threading.Event()
        self.events = type("E", (), {"loaded": self.loaded})()

    def show(self):
        self.visible = True
        self.loaded.set()

    def hide(self):
        self.visible = False


def test_window_gets_the_cameras_clips_and_hides_when_it_goes(tmp_path):
    from mama_uploader import ui
    cam = detect.find_camera(make_drive(tmp_path, POCKET3))
    api = ui.Api([], demo_mode=False)
    win = FakeWindow()
    api._attach(win)
    calls = []
    api._js = lambda name, payload: calls.append((name, payload))
    api.camera_found(cam.clips)
    assert win.visible and win.on_top  # brought in front of whatever she had open
    name, start = calls[-1]
    assert name == "reset" and start["clips_label"] == "2 snimke" and start["total_min"] == 5
    assert [c["time"] for c in start["clips"]] == ["14:32", "15:02"]
    api.camera_gone()
    assert not win.visible and api.get_start()["clips_label"] == "0 snimaka"


def test_the_window_stays_when_she_unplugs_after_sending(tmp_path):
    """She sent, was told to unplug, opened Moji videi and pulled the cable: her video vanished in front of her (tests/e2e, 24 Dec)."""
    from mama_uploader import ui
    api = ui.Api([], demo_mode=False)
    win = FakeWindow()
    api._attach(win)
    api._js = lambda name, payload: None
    api.camera_found(detect.find_camera(make_drive(tmp_path, POCKET3)).clips)
    api._clips, api._cam_clips = [], []      # what a finished send leaves
    api.camera_gone()
    assert win.visible


def test_check_prints_the_camera(tmp_path, monkeypatch, capsys):
    from mama_uploader import __main__ as main
    cam_root = make_drive(tmp_path / "D", POCKET3)
    monkeypatch.setattr(detect, "drive_roots", lambda: [cam_root, tmp_path])
    main.check()
    out = capsys.readouterr().out
    assert "CAMERA (pocket3), 2 clips" in out and "DJI_20261224143200_0001_D.MP4  14:32  130 s" in out


def test_a_laptop_without_a_token_keeps_the_clips_and_never_says_thanks(tmp_path, monkeypatch):
    """Before 25 Dec a client.toml without the token played the whole send back and said "Hvala ti, mama!"."""
    import hashlib
    import json
    from mama_uploader import ui
    cam = detect.find_camera(make_drive(tmp_path / "cam", POCKET3))
    monkeypatch.setattr(ui.package, "videos_dir", lambda: tmp_path / "Videos")
    api = ui.Api([], demo_mode=False)
    calls = []
    api._js = lambda name, payload: calls.append((name, payload))
    api.set_clips([c.for_window() for c in cam.clips])
    api._send({"kind": "single", "scripts": [""]})
    assert calls[-1] == ("offline", {"access": False}) and not any(n == "done" for n, _ in calls)
    m = json.loads(next((tmp_path / "Videos").glob("*/manifest.json")).read_text(encoding="utf-8"))
    assert m["clips"][0]["sha256"] == hashlib.sha256(cam.clips[0].path.read_bytes()).hexdigest()
    assert not api._sending


@pytest.mark.skipif(sys.platform == "win32", reason="on Windows the named mutex is a real second instance")
def test_single_instance_is_harmless_off_windows():
    from mama_uploader import single
    assert single.first_instance() is True
