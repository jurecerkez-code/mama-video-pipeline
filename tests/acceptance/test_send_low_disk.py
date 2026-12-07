"""features/03_send.feature, scenario "Laptop disk almost full" (screen E6, free space check of Block 5.1)."""
import sys
from pathlib import Path

import pytest
from pytest_bdd import given, parsers, scenario, then

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "client"))
from mama_uploader import config, package, ui  # noqa: E402

CLIP_BYTES = 4096


@scenario("../../features/03_send.feature", "Laptop disk almost full")
def test_laptop_disk_almost_full():
    pass


@pytest.fixture
def context():
    return {}


def sent(context):
    """Her click is in the Background; the send runs once, after every Given has set the laptop up."""
    if "calls" not in context:
        calls = []
        context["api"]._js = lambda name, payload: calls.append(name)
        context["api"]._send({"kind": "single", "scripts": ["Kokosovo ulje."], "attachments": []})
        context["calls"] = calls
    return context["calls"]


@given('she clicked "Pošalji" on Jedan video, Serijal or Recept')
def clicked_send(context, tmp_path, monkeypatch):
    cam = tmp_path / "DCIM"
    cam.mkdir()
    clips = []
    for i in range(3):
        p = cam / f"DJI_{i:04d}.MP4"
        p.write_bytes(b"x" * CLIP_BYTES)
        clips.append({"name": p.name, "path": str(p), "size": CLIP_BYTES, "recorded_at": "2026-12-07T10:00:00", "duration_s": 5})
    videos = tmp_path / "Videos" / "Nutricentar"
    monkeypatch.setattr(package, "videos_dir", lambda: videos)
    api = ui.Api(clips, demo_mode=False, cfg=config.Config(device_token="t", wipe_camera=True))
    context.update(api=api, clips=clips, videos=videos)


@given("her laptop has less free space than the clips need")
def low_disk(context, monkeypatch):
    monkeypatch.setattr(package, "free_bytes", lambda folder: 3 * CLIP_BYTES + package.FREE_MARGIN_BYTES - 1)


@then(parsers.parse('she sees "{title}"'))
def she_sees(context, title):
    assert sent(context) == ["lowDisk"]
    html = (ROOT / "client/ui/index.html").read_text(encoding="utf-8")
    screen = html.split('id="lowdisk"', 1)[1].split("</section>", 1)[0]
    assert title in screen


@then("nothing is copied or deleted")
def nothing_copied_or_deleted(context):
    sent(context)
    assert not context["videos"].exists()
    assert all(Path(c["path"]).exists() for c in context["clips"])
