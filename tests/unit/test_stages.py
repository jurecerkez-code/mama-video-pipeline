"""Stages that turn a received package into a job folder (Block 3.1): order, restart, task.md."""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "server"))

from pipeline import db, stages  # noqa: E402

MANIFEST = {
    "package_id": "01JOB",
    "created_at": "2026-12-01T10:00:00+00:00",
    "device": "mama-laptop",
    "client_version": "0.1.0",
    "kind": "single",
    "name": "",
    "parts": 1,
    "scripts": ["Popiješ jednu čašu vina i zaboli te glava."],
    "clips": [{"name": "DJI_20261201143200_0001_D.MP4", "size": 10, "sha256": "0" * 64,
               "recorded_at": "2026-12-01T14:32:00"}],
}


@pytest.fixture()
def job(tmp_path: Path) -> Path:
    pkg = tmp_path / "jobs" / "01JOB" / "package"
    pkg.mkdir(parents=True)
    (pkg / "manifest.json").write_text(json.dumps(MANIFEST), encoding="utf-8")
    (pkg / MANIFEST["clips"][0]["name"]).write_bytes(b"x" * 10)
    (tmp_path / "jobs" / "01JOB" / "work").mkdir()
    return tmp_path / "jobs" / "01JOB"


def test_order_is_taken_from_the_files_so_a_restart_never_repeats_work(job: Path):
    assert stages.next_stage(job) == "prepare"
    (job / "src.mp4").write_bytes(b"")
    assert stages.next_stage(job) == "analyze"
    (job / "work" / "tr.json").write_text("[]", encoding="utf-8")
    (job / "work" / "sheet_start.png").write_bytes(b"")
    assert stages.next_stage(job) == "candidates"
    (job / "work" / "candidates.png").write_bytes(b"")
    assert stages.next_stage(job) == "hermes"
    (job / "decision.json").write_text("{}", encoding="utf-8")
    assert stages.next_stage(job) is None


def test_prepare_refuses_a_package_whose_clip_is_missing(job: Path):
    (job / "package" / MANIFEST["clips"][0]["name"]).unlink()
    with pytest.raises(RuntimeError, match="missing clips"):
        stages.prepare(job)


def test_task_md_gives_hermes_absolute_paths_and_her_script(job: Path):
    task = stages.write_task(job).read_text(encoding="utf-8")
    assert f"editor: {stages.EDITOR}" in task
    assert "mamactl: " in task and "mamactl.py" in task
    assert f"job_dir: {job}" in task
    assert "Popiješ jednu čašu vina" in task
    assert f"mamactl submit {job.name}" in task


def test_task_md_names_the_gate_reasons_on_a_second_chance(job: Path):
    task = stages.write_task(job, reasons="naslov nije u velikim slovima").read_text(encoding="utf-8")
    assert "second chance" in task and "naslov nije u velikim slovima" in task


def test_a_failed_stage_leaves_the_job_failed_and_the_worker_alive(job: Path, tmp_path: Path, monkeypatch):
    con = db.connect(tmp_path)
    db.set_state(con, "01JOB", "received")

    def boom(*_a, **_k):
        raise RuntimeError("editor join failed")

    monkeypatch.setattr(stages, "prepare", boom)
    assert stages.advance(job, con) == "failed"
    row = db.get_job(con, "01JOB")
    assert row["state"] == "failed" and "editor join failed" in row["hold_reason"]


def test_worker_never_touches_a_finished_job(job: Path, tmp_path: Path, monkeypatch):
    con = db.connect(tmp_path)
    db.set_state(con, "01JOB", "done", title="GOTOVO")
    called: list = []
    monkeypatch.setattr(stages, "advance", lambda j, c: called.append(j))
    stages.worker(tmp_path, con, once=True)
    assert called == []
    assert db.get_job(con, "01JOB")["state"] == "done"


def test_a_word_file_becomes_plain_text_next_to_it(tmp_path: Path):
    import zipfile
    pril = tmp_path / "package" / "prilozi"
    pril.mkdir(parents=True)
    d = pril / "skripta.docx"
    with zipfile.ZipFile(d, "w") as z:
        z.writestr("word/document.xml",
                   "<w:document><w:p><w:r><w:t>Kokosovo ulje je mast.</w:t></w:r></w:p>"
                   "<w:p><w:r><w:t>Druga rečenica.</w:t></w:r></w:p></w:document>")
    texts = stages.attachments_text(tmp_path / "package")
    assert texts == ["Kokosovo ulje je mast.\nDruga rečenica."]
    assert (pril / "skripta.txt").read_text(encoding="utf-8").startswith("Kokosovo ulje je mast.")


def test_every_job_starts_its_own_hermes_session_with_its_own_limits(job: Path, tmp_path: Path, monkeypatch):
    con = db.connect(tmp_path)
    seen: dict = {}

    def fake_run(cmd, **kw):
        seen["cmd"] = cmd
        (job / "config.json").write_text("{}", encoding="utf-8")
        import subprocess as sp
        return sp.CompletedProcess(cmd, 0)

    monkeypatch.setattr(stages.subprocess, "run", fake_run)
    stages.hermes(job, con)
    cmd = seen["cmd"]
    assert "--oneshot" in cmd and "--query-file" in cmd
    assert not any(flag in cmd for flag in ("--continue", "--resume", "--session"))
    assert "--max-turns" in cmd and "--run-budget" in cmd
    assert db.get_job(con, "01JOB")["state"] == "edited"
