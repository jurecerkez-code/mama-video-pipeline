"""tools/try_jobs.py: a folder with a posao.json goes through the worker's own loop, a series as far as asked."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
for p in ("server", "tools"):
    sys.path.insert(0, str(ROOT / p))
import try_jobs  # noqa: E402
from pipeline import db, series, stages  # noqa: E402


def test_a_series_is_packed_driven_and_stopped_after_one_part(tmp_path, monkeypatch):
    home = tmp_path / "proba" / "serijal"
    home.mkdir(parents=True)
    for n in ("a.mp4", "b.mp4", "t.docx"):
        (tmp_path / n).write_bytes(b"x")
    (home / "posao.json").write_text(json.dumps({"kind": "series", "name": "Probava", "parts": 2, "clips": ["../../a.mp4", "../../b.mp4"],
                                                 "files": [{"path": "../../t.docx", "part": 1}]}), encoding="utf-8")
    con, said = db.connect(tmp_path / "out"), []
    pid = try_jobs.package(home, "serijal", con, tmp_path / "out")
    m = json.loads((tmp_path / "out" / "jobs" / pid / "package" / "manifest.json").read_text(encoding="utf-8"))
    assert [c["name"] for c in m["clips"]] == ["a.mp4", "b.mp4"] and m["attachments"][0]["part"] == 1

    def advance(job, c):
        if job.name == pid:
            for k in (1, 2):
                c.execute("INSERT INTO jobs(id, package_id, video_index, state) VALUES(?,?,?,'received')", (f"{pid}-{k}", pid, k))
            db.set_state(c, pid, "parts")
        else:
            db.set_state(c, job.name, "checked")
    monkeypatch.setattr(stages, "advance", advance)
    try_jobs.drive(pid, con, tmp_path / "out", said.append, stop_after=1)
    assert [k["state"] for k in series.children(con, pid)] == ["checked", "received"] and len(said) == 2
