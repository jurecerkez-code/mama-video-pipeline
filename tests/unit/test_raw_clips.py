"""D27: raw clips leave her laptop 30 days after she took the finished video, and only then."""
import datetime as dt
import hashlib
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "client"))
from mama_uploader import config, raw  # noqa: E402

DAY = dt.date(2027, 1, 10)


@pytest.fixture
def home(tmp_path):
    (tmp_path / "app").mkdir()
    return tmp_path


def sent(home, pid="P1", state="confirmed", kind="single", parts=1, **receipt):
    d = home / "videos" / pid
    (d / "prilozi").mkdir(parents=True)
    clips, files = [], {}
    for n in ("a.MP4", "b.MP4"):
        (d / n).write_bytes(n.encode() * 100)
        h = hashlib.sha256(n.encode() * 100).hexdigest()
        clips.append({"name": n, "size": 500, "sha256": h})
        files[n] = h
    (d / "prilozi" / "tekst.docx").write_bytes(b"her text")
    (d / "vlastiti.MP4").write_bytes(b"her own file")
    (d / "manifest.json").write_text(json.dumps({"package_id": pid, "kind": kind, "parts": parts, "clips": clips}))
    (d / "state.json").write_text(json.dumps({"state": state, "receipt": {"files": files, **receipt}}))
    return d


def left(d):
    return sorted(p.name for p in d.rglob("*") if p.is_file() and p.suffix in (".MP4", ".docx"))


def clean(home, days_later, **k):
    return raw.clean(home / "videos", home / "app", today=DAY + dt.timedelta(days=days_later), **k)


def test_clips_go_thirty_days_after_the_download_and_nothing_else(home):
    d = sent(home)
    assert clean(home, 400) == 0, "a video she never took keeps its clips"
    raw.taken(home / "app", "P1", DAY)
    assert clean(home, 29) == 0 and len(left(d)) == 4
    assert clean(home, 30) == 1000 and left(d) == ["tekst.docx", "vlastiti.MP4"]
    assert json.loads((d / "state.json").read_text())["state"] == "confirmed" and (d / "manifest.json").exists()
    assert clean(home, 31) == 0


def test_a_series_waits_for_every_part(home):
    d = sent(home, kind="series", parts=2)
    raw.taken(home / "app", "P1-1", DAY)
    assert clean(home, 90) == 0
    raw.taken(home / "app", "P1-2", DAY + dt.timedelta(days=20))
    assert clean(home, 40) == 0 and clean(home, 50) > 0 and "a.MP4" not in left(d)


@pytest.mark.parametrize("change", ["unsent", "other hash", "edited", "off"])
def test_what_is_not_certain_stays(home, change):
    d = sent(home, state="local_ok" if change == "unsent" else "confirmed")
    raw.taken(home / "app", "P1", DAY)
    if change == "other hash":
        (d / "state.json").write_text(json.dumps({"state": "confirmed", "receipt": {"files": {"a.MP4": "0", "b.MP4": "0"}}}))
    if change == "edited":
        for n in ("a.MP4", "b.MP4"):
            (d / n).write_bytes(b"she cut it herself")
    assert clean(home, 99, days=0 if change == "off" else 30) == 0 and len(left(d)) == 4


def test_a_package_sent_twice_follows_the_first_one(home):
    sent(home, pid="P2", duplicate_of="P1")
    raw.taken(home / "app", "P1", DAY)
    assert clean(home, 31) == 1000


def test_a_video_that_came_by_mail_frees_her_laptop_after_three_months(home):
    """She publishes from the mail and never presses "Preuzmi video": before 25 Dec those clips stayed for ever."""
    d = sent(home).rename(home / "videos" / f"{DAY.isoformat()}_143200")
    asked = []
    has = lambda job: asked.append(job) or True
    assert clean(home, 89, has_video=has) == 0 and not asked, "the server is asked only about old ones"
    assert clean(home, 90, has_video=lambda job: False) == 0, "a video that was never finished keeps its clips: they are the only ones left"
    assert clean(home, 90, has_video=has) == 1000 and asked == ["P1"] and left(d) == ["tekst.docx", "vlastiti.MP4"]


def test_the_number_of_days_is_in_client_toml(tmp_path):
    (tmp_path / "c.toml").write_text('keep_raw_days = 7\n')
    assert config.load(tmp_path / "c.toml").keep_raw_days == 7 and config.Config().keep_raw_days == raw.KEEP_DAYS
