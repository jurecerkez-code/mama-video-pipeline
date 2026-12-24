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


def test_an_interrupted_try_goes_on_with_a_new_look_at_the_rendered_video(tmp_path, monkeypatch):
    con, said, measured = db.connect(tmp_path), [], []
    job = tmp_path / "jobs" / "PROBA-1-RECEPT"
    (job / "work").mkdir(parents=True)
    for n in ("out.mp4", "config.json", "work/gate_reasons.json"):
        (job / n).write_text("[]")
    con.execute("INSERT INTO packages(id, received_at) VALUES('PROBA-1-RECEPT', '1')")
    db.set_state(con, "PROBA-1-RECEPT", "needs_fix", hold_reason="x")
    monkeypatch.setattr(stages, "measure", measured.append)
    assert try_jobs.pick_up(con, tmp_path, said.append) == [try_jobs.job_id("1-recept")]
    assert measured == [job] and db.get_job(con, "PROBA-1-RECEPT")["state"] == "gate" and not (job / "work" / "gate_reasons.json").exists()


def test_a_finished_try_goes_on_with_the_part_that_had_no_turn(tmp_path):
    con, home = db.connect(tmp_path / "out"), tmp_path / "proba"
    (home / "s").mkdir(parents=True)
    (tmp_path / "b.mp4").write_bytes(b"clip")
    (home / "s" / "posao.json").write_text(json.dumps({"clips": ["../../b.mp4"]}), encoding="utf-8")
    pkg = tmp_path / "out" / "jobs" / "P-2" / "package"
    pkg.mkdir(parents=True)
    (pkg / "manifest.json").write_text(json.dumps({"clips": [{"name": "b.mp4"}]}), encoding="utf-8")
    con.execute("INSERT INTO jobs(id, package_id, video_index, state) VALUES('P-2', 'P', 2, 'received')")
    try_jobs.clips_back(home, "s", con, tmp_path / "out")
    assert (pkg / "b.mp4").read_bytes() == b"clip"
