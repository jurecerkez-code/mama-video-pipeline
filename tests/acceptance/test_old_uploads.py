"""features/06_runs_by_itself.feature, scenario "Old uploads are cleaned up" (retention, Block 3.4)."""
import datetime as dt
import json
import sys
from pathlib import Path

import pytest
from pytest_bdd import given, scenario, then

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "server"))
from pipeline import db, retention  # noqa: E402

CLIPS = ("DJI_0001.MP4", "DJI_0002.MP4")


@scenario("../../features/06_runs_by_itself.feature", "Old uploads are cleaned up")
def test_old_uploads_are_cleaned_up():
    pass


@pytest.fixture
def context():
    return {}


@given("a raw package finished more than 30 days ago")
def old_package(context, tmp_path):
    con = db.connect(tmp_path)
    job = tmp_path / "jobs" / "PKG1"
    (job / "package").mkdir(parents=True)
    (tmp_path / "inbox" / "PKG1").mkdir(parents=True)
    for name in CLIPS:
        (job / "package" / name).write_bytes(b"raw")
        (tmp_path / "inbox" / "PKG1" / name).write_bytes(b"raw")
    (job / "package" / "manifest.json").write_text(json.dumps({"clips": [{"name": n} for n in CLIPS]}))
    (job / "out.mp4").write_bytes(b"final")
    db.set_state(con, "PKG1", "done")
    old = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=31)).isoformat(timespec="seconds")
    con.execute("UPDATE jobs SET updated_at=? WHERE id='PKG1'", (old,))
    con.commit()
    retention.run(tmp_path, con, apply=True)  # what the daily mamactl maintenance --apply does
    context.update(data=tmp_path, job=job)


@then("it is deleted from the server")
def raw_deleted(context):
    for name in CLIPS:
        assert not (context["job"] / "package" / name).exists()
        assert not (context["data"] / "inbox" / "PKG1" / name).exists()


@then("its finished video is kept")
def final_kept(context):
    assert (context["job"] / "out.mp4").read_bytes() == b"final"
