"""Stages that turn a received package into a job folder (Block 3.1): order, restart, task.md."""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "server"))

from pipeline import db, gate, send, stages  # noqa: E402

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
    # task.md names absolute paths; on Windows the file carries forward slashes
    posix = lambda x: str(x).replace("\\", "/")
    assert f"editor: {posix(stages.EDITOR)}" in task
    assert "mamactl: " in task and "mamactl.py" in task
    assert f"job_dir: {posix(job)}" in task
    assert "Popiješ jednu čašu vina" in task
    assert f"mamactl submit {job.name}" not in task, "the worker submits now, not the session"
    assert "Do not start a render" in task and f"hold {job.name}" in task


def test_task_md_names_the_gate_reasons_on_a_second_chance(job: Path):
    task = stages.write_task(job, reasons="naslov nije u velikim slovima").read_text(encoding="utf-8")
    assert "second chance" in task and "naslov nije u velikim slovima" in task


def test_a_failed_stage_is_tried_twice_more_then_the_job_fails(job: Path, tmp_path: Path, monkeypatch):
    con = db.connect(tmp_path)
    db.set_state(con, "01JOB", "received")
    told = []
    monkeypatch.setattr(stages, "transition", lambda c, j, s, **f: (told.append(s), db.set_state(c, j, s, **f)))

    def boom(*_a, **_k):
        raise RuntimeError("editor join failed")

    monkeypatch.setattr(stages, "prepare", boom)
    assert stages.advance(job, con) == "retry"
    row = db.get_job(con, "01JOB")
    assert row["state"] == "prepare" and row["attempts"] == 1 and row["next_try_at"] > db.now()
    assert stages.advance(job, con) == "retry"
    assert stages.advance(job, con) == "failed"
    row = db.get_job(con, "01JOB")
    assert row["state"] == "failed" and "editor join failed" in row["hold_reason"]
    assert told == ["failed"], "Jure hears about the failure once, not about every retry"


def test_the_worker_waits_for_the_next_try(job: Path, tmp_path: Path, monkeypatch):
    con = db.connect(tmp_path)
    db.set_state(con, "01JOB", "analyze", attempts=1, next_try_at="2999-01-01T00:00:00+00:00")
    called: list = []
    monkeypatch.setattr(stages, "advance", lambda j, c: called.append(j))
    stages.worker(tmp_path, con, once=True)
    assert called == []
    db.set_state(con, "01JOB", "analyze", next_try_at=None)
    stages.worker(tmp_path, con, once=True)
    assert called == [job]


@pytest.mark.parametrize("state", ["prepare", "analyze", "candidates", "hermes", "needs_fix"])
def test_a_stage_that_was_running_when_the_worker_stopped_is_picked_up_again(job: Path, tmp_path: Path,
                                                                             monkeypatch, state):
    con = db.connect(tmp_path)
    db.set_state(con, "01JOB", state)
    called: list = []
    monkeypatch.setattr(stages, "advance", lambda j, c: called.append(j))
    stages.worker(tmp_path, con, once=True)
    assert called == [job], f"a job left in '{state}' must not stall"


def test_a_half_written_source_is_never_taken_for_a_finished_one(job: Path, monkeypatch):
    def half_join(j, cmd, out, *clips, **kw):
        Path(out).write_bytes(b"half")
        raise RuntimeError("worker stopped during join")

    monkeypatch.setattr(stages, "run_editor", half_join)
    with pytest.raises(RuntimeError):
        stages.prepare(job)
    assert not (job / "src.mp4").exists()
    assert stages.next_stage(job) == "prepare"


def test_retry_renders_a_held_job_and_redoing_the_decision_moves_it_aside(job: Path, tmp_path: Path):
    con = db.connect(tmp_path)
    for rel in ("src.mp4", "work/tr.json", "work/sheet_start.png", "work/candidates.png", "decision.json", "config.json"):
        (job / rel).write_text("x", encoding="utf-8")
    db.set_state(con, "01JOB", "held", hold_reason="tekst preko lica", attempts=2)
    stage, _moved = stages.retry(job, con)
    assert stage == "render", "a held job with a config renders that config instead of deciding again"
    assert (job / "decision.json").exists() and (job / "config.json").exists(), "the render needs them"

    db.set_state(con, "01JOB", "held", hold_reason="tekst preko lica", attempts=2)
    stage, moved = stages.retry(job, con, "hermes")
    assert stage == "hermes" and set(moved) == {"decision.json", "config.json"}
    assert stages.next_stage(job) == "hermes"
    kept = next(job.glob("retry_*"))
    assert (kept / "decision.json").exists(), "nothing is deleted"
    row = db.get_job(con, "01JOB")
    assert row["state"] == "received" and row["hold_reason"] is None and row["attempts"] == 0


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


def test_amounts_in_a_word_table_and_after_a_line_break_keep_their_distance(tmp_path: Path):
    """Her recipes are lists of amounts; "250 g heljde100 g oraha" is read as another amount."""
    import zipfile
    cell = lambda t: f"<w:tc><w:tcPr/><w:p><w:r><w:t>{t}</w:t></w:r></w:p></w:tc>"
    (tmp_path / "prilozi").mkdir()
    with zipfile.ZipFile(tmp_path / "prilozi" / "kolač.docx", "w") as z:
        z.writestr("word/document.xml", "<w:document><w:p><w:pPr><w:tabs><w:tab w:val='left' w:pos='720'/></w:tabs></w:pPr><w:r><w:t>250 g heljde</w:t><w:br/>"
                   "<w:t>100 g oraha &amp; badema</w:t></w:r></w:p><w:p><w:del><w:r><w:delText xml:space='preserve'>3 jaja</w:delText></w:r></w:del>"
                   f"<w:ins><w:r><w:t>4 jaja</w:t></w:r></w:ins></w:p><w:tbl><w:tr>{cell('med')}{cell('2 žlice')}</w:tr><w:tr>{cell('voda')}{cell('1 dl')}</w:tr></w:tbl></w:document>")
    lines = stages.attachments_text(tmp_path)[0].splitlines()
    assert [x.strip() for x in lines] == ["250 g heljde", "100 g oraha & badema", "4 jaja", "med\t2 žlice", "voda\t1 dl"]


def fake_hermes(monkeypatch, job, seen, does=lambda: None):
    import subprocess as sp

    def fake_run(cmd, **kw):
        seen["cmd"], seen["env"] = cmd, kw.get("env") or {}
        (job / "config.json").write_text("{}", encoding="utf-8")
        does()
        return sp.CompletedProcess(cmd, 0)

    monkeypatch.setattr(stages.subprocess, "run", fake_run)


def test_every_job_starts_its_own_hermes_session_with_its_own_limits(job: Path, tmp_path: Path, monkeypatch):
    con = db.connect(tmp_path)
    seen: dict = {}
    fake_hermes(monkeypatch, job, seen)
    stages.hermes(job, con)
    cmd = seen["cmd"]
    assert "--oneshot" in cmd and "--query-file" in cmd
    assert not any(flag in cmd for flag in ("--continue", "--resume", "--session"))
    assert "--max-turns" in cmd and "--run-budget" in cmd
    assert cmd.index("-p") < cmd.index("chat"), "-p is a global option and goes before the command"
    assert cmd[cmd.index("-s") + 1] == "mama-video-auto", "the skill is preloaded"


def test_hermes_gets_no_secret(job: Path, tmp_path: Path, monkeypatch):
    monkeypatch.setenv("SMTP_APP_PASSWORD", "abcd")
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "123:x")
    monkeypatch.setenv("NEBIUS_API_KEY", "k")
    monkeypatch.setenv("WHISPER_THREADS", "4")
    monkeypatch.setattr(stages.llm, "awake", lambda env: None)
    seen: dict = {}
    fake_hermes(monkeypatch, job, seen)
    stages.hermes(job, db.connect(tmp_path))
    env = seen["env"]
    assert not {"SMTP_APP_PASSWORD", "TELEGRAM_BOT_TOKEN", "NEBIUS_API_KEY"} & set(env)
    assert env.get("WHISPER_THREADS") == "4"


def test_a_session_that_decides_is_done_even_though_it_never_submitted(job: Path, tmp_path: Path, monkeypatch):
    """Decision D3: the session writes the decision and stops; the worker renders it."""
    con = db.connect(tmp_path)
    db.set_state(con, "01JOB", "hermes")
    _before_hermes(job)  # the artifacts before the decision, so next_stage can reach the config

    def decide():
        (job / "decision.json").write_text('{"hold": false, "title": "NASLOV"}', encoding="utf-8")
        (job / "config.json").write_text('{"start": 1.2, "end": 100}', encoding="utf-8")

    fake_hermes(monkeypatch, job, {}, does=decide)
    stages.hermes(job, con)
    assert db.get_job(con, "01JOB")["state"] == "hermes", "no hold: the worker takes it from here"
    assert stages.next_stage(job) == "render", "the config the session wrote asks for the render"


def test_a_session_that_leaves_no_decision_holds_the_job(job: Path, tmp_path: Path, monkeypatch):
    con = db.connect(tmp_path)
    db.set_state(con, "01JOB", "hermes")
    told = []
    monkeypatch.setattr(stages, "transition", lambda c, j, s, **f: (told.append((s, f)), db.set_state(c, j, s, **f)))
    fake_hermes(monkeypatch, job, {})
    stages.hermes(job, con)
    row = db.get_job(con, "01JOB")
    assert row["state"] == "held" and "nema decision.json" in row["hold_reason"]
    assert told and told[0][0] == "held", "Jure hears about it"


def test_a_provisional_config_is_not_a_decision(job: Path, tmp_path: Path, monkeypatch):
    """prepare writes a provisional config so candidates can run; rendering that would ship the whole clip."""
    con = db.connect(tmp_path)
    db.set_state(con, "01JOB", "hermes")

    def decide_half():
        (job / "decision.json").write_text("{}", encoding="utf-8")
        (job / "config.json").write_text('{"provisional": true, "start": 0, "end": 135}', encoding="utf-8")

    fake_hermes(monkeypatch, job, {}, does=decide_half)
    stages.hermes(job, con)
    row = db.get_job(con, "01JOB")
    assert row["state"] == "held" and "provizoran" in row["hold_reason"]


def test_a_refused_gate_is_not_overwritten_and_gets_one_new_session(job: Path, tmp_path: Path, monkeypatch):
    con = db.connect(tmp_path)
    db.set_state(con, "01JOB", "hermes")
    monkeypatch.setattr(stages, "transition", lambda c, j, s, **f: db.set_state(c, j, s, **f))
    # 1. the session submits once, the gate refuses, the session stops without trying again
    fake_hermes(monkeypatch, job, {}, does=lambda: db.set_state(con, "01JOB", "needs_fix", hold_reason="lice"))
    stages.hermes(job, con)
    assert db.get_job(con, "01JOB")["state"] == "needs_fix"
    # 2. the worker gives one new session; when that one stops without a submit too, the job is held
    (job / "work" / "gate_reasons.json").write_text('["tekst preko lica"]', encoding="utf-8")
    fake_hermes(monkeypatch, job, {})
    assert stages.advance(job, con) == "held"
    row = db.get_job(con, "01JOB")
    assert "tekst preko lica" in row["hold_reason"]


def test_a_repair_session_that_decides_is_rendered_and_gated_once_more(job: Path, tmp_path: Path, monkeypatch):
    """Decision D3: the repair session writes a new decision and config and stops; the worker renders and runs the
    gate. A second refusal then holds the job (send.submit sees `needs_fix`), never a third session."""
    import os
    import time
    from pipeline import send
    con = db.connect(tmp_path)
    db.set_state(con, "01JOB", "needs_fix", hold_reason="lice")
    (job / "work" / "gate_reasons.json").write_text('["tekst preko lica"]', encoding="utf-8")
    (job / "decision.json").write_text("{}", encoding="utf-8")
    seen = []

    def fake_hermes(j, c=None, **kw):
        seen.append("hermes")
        later = time.time() + 5
        for n in ("decision.json", "config.json"):
            (job / n).write_text('{"start": 0, "end": 100}', encoding="utf-8")
            os.utime(job / n, (later, later))

    def fake_submit(j, c, env=None):
        seen.append(("submit", db.get_job(c, j.name)["state"]))
        return 0, []

    monkeypatch.setattr(stages, "hermes", fake_hermes)
    monkeypatch.setattr(stages, "render", lambda j, c=None: seen.append("render"))
    monkeypatch.setattr(send, "submit", fake_submit)
    stages.advance(job, con)
    assert seen == ["hermes", "render", ("submit", "needs_fix")]
    assert "tekst preko lica" in (job / "task.md").read_text(encoding="utf-8")


@pytest.mark.parametrize("refusal", [
    "hermes: error: unrecognized arguments: --run-budget 2700",  # argparse in a Hermes older than the flag
    "Unsupported gateway CLI options: --run-budget. No local fallback or policy changes were made.",  # transport client
])
def test_a_hermes_that_refuses_run_budget_gets_the_same_job_once_more_without_it(job: Path, tmp_path: Path, monkeypatch, refusal):
    import subprocess as sp
    con = db.connect(tmp_path)
    db.set_state(con, "01JOB", "hermes")
    runs = []

    def fake_run(cmd, **kw):
        runs.append(list(cmd))
        if "--run-budget" in cmd:  # FACTS H14
            kw["stdout"].write(refusal + "\n")
            return sp.CompletedProcess(cmd, 2)
        (job / "config.json").write_text("{}", encoding="utf-8")
        db.set_state(con, "01JOB", "done")
        return sp.CompletedProcess(cmd, 0)

    monkeypatch.setattr(stages.subprocess, "run", fake_run)
    stages.hermes(job, con)
    assert len(runs) == 2 and "--run-budget" in runs[0] and "--run-budget" not in runs[1]
    assert "--max-turns" in runs[1] and "2700" not in runs[1], "the other limits stay"
    assert db.get_job(con, "01JOB")["state"] == "done"


def test_any_other_hermes_failure_is_not_retried_without_run_budget(job: Path, tmp_path: Path, monkeypatch):
    import subprocess as sp
    con = db.connect(tmp_path)
    db.set_state(con, "01JOB", "hermes")
    runs = []

    def fake_run(cmd, **kw):
        runs.append(list(cmd))
        kw["stdout"].write("model said no\n")
        return sp.CompletedProcess(cmd, 1)

    monkeypatch.setattr(stages.subprocess, "run", fake_run)
    # no fallback model on this machine: the retry with an independent model must not fire
    monkeypatch.setattr(stages.config, "load", lambda: {})
    with pytest.raises(RuntimeError):
        stages.hermes(job, con)
    assert len(runs) == 1 and "--run-budget" in runs[0]


def _before_hermes(job: Path) -> None:
    """A job whose transcript, sheets, candidates and decision are all there."""
    (job / "src.mp4").write_bytes(b"")
    (job / "work" / "tr.json").write_text("[]", encoding="utf-8")
    (job / "work" / "sheet_start.png").write_bytes(b"")
    (job / "work" / "candidates.png").write_bytes(b"")
    (job / "decision.json").write_text("{}", encoding="utf-8")


def test_a_written_config_waits_for_the_worker_to_render_it(job: Path):
    """The session decides and exits; the render outlives a session, so the worker owns it."""
    _before_hermes(job)
    (job / "config.json").write_text("{}", encoding="utf-8")
    assert stages.next_stage(job) == "render", "a config without a video asks for the render stage"
    (job / "out.mp4").write_bytes(b"")
    (job / "out.mp4").touch()
    import os
    import time
    later = time.time() + 5
    os.utime(job / "out.mp4", (later, later))
    assert stages.next_stage(job) is None, "a video newer than its config is the last thing the worker does"


def test_a_config_written_after_the_render_renders_the_video_again(job: Path):
    """A repair session rewrites the config; the old video must not slip through the gate."""
    _before_hermes(job)
    (job / "out.mp4").write_bytes(b"")
    (job / "config.json").write_text("{}", encoding="utf-8")
    import os
    import time
    older = time.time() - 60
    os.utime(job / "out.mp4", (older, older))
    assert stages.next_stage(job) == "render"


def test_the_worker_mails_a_rendered_job_instead_of_holding_it(job: Path, tmp_path: Path, monkeypatch):
    _before_hermes(job)
    (job / "config.json").write_text("{}", encoding="utf-8")
    (job / "out.mp4").write_bytes(b"")
    import os
    import time
    later = time.time() + 5
    os.utime(job / "out.mp4", (later, later))
    con = db.connect(tmp_path)
    db.set_state(con, "01JOB", "hermes")
    mailed: list[str] = []
    monkeypatch.setattr(send, "submit", lambda j, c, env=None: (mailed.append(j.name), (0, []))[1])
    monkeypatch.setattr(stages, "transition", lambda c, j, st, **f: (db.set_state(c, j, st, **f), st)[1])
    stages.advance(job, con)
    assert mailed == ["01JOB"], "a rendered job goes to the gate and the mail without a session"


def test_enqueue_makes_a_job_out_of_a_folder_so_the_chain_runs_without_the_camera(tmp_path: Path):
    """`mamactl enqueue` is how CI and Jure test the whole pipeline without a Pocket 3."""
    clips = tmp_path / "clips"
    clips.mkdir()
    for name in ("DJI_0002.MP4", "DJI_0001.MP4", "notes.txt"):
        (clips / name).write_bytes(b"x" * 12)
    data = tmp_path / "data"
    con = db.connect(data)
    pid = stages.enqueue(data, con, clips, kind="single", scripts=["Jedna rečenica."])
    job = data / "jobs" / pid
    manifest = json.loads((job / "package" / "manifest.json").read_text(encoding="utf-8"))
    assert [c["name"] for c in manifest["clips"]] == ["DJI_0001.MP4", "DJI_0002.MP4"], "sorted, and only video"
    assert manifest["scripts"] == ["Jedna rečenica."] and manifest["device"] == "enqueue"
    assert all(c["sha256"] and c["size"] == 12 for c in manifest["clips"])
    assert (job / "package" / "DJI_0001.MP4").exists(), "the package holds copies"
    assert (clips / "DJI_0001.MP4").exists(), "the source folder keeps its files"
    assert stages.next_stage(job) == "prepare"
    row = db.get_job(con, pid)
    assert row["state"] == "received", "the worker picks it up like any real package"


def test_e2e_reports_one_folder_onwards_to_a_sent_video(tmp_path: Path, monkeypatch):
    """`mamactl e2e` is what 3.5 and 6.2 stand on: if it says done, the whole chain worked."""
    clips = tmp_path / "clips"
    clips.mkdir()
    (clips / "DJI_0001.MP4").write_bytes(b"x" * 16)
    data = tmp_path / "data"
    con = db.connect(data)

    def fake_advance(job: Path, c) -> str:
        db.set_state(c, job.name, "done", title="Test")
        return "done"

    monkeypatch.setattr(stages, "advance", fake_advance)
    report = stages.e2e(data, con, clips, scripts=["Jedna rečenica."])
    assert report["state"] == "done", "a done report is the whole point of e2e"
    assert report["job"].startswith("TEST") and report["seconds"] >= 0
    assert (data / "jobs" / report["job"] / "package" / "manifest.json").exists()


def test_the_worker_render_gate_and_mail_follow_a_session_that_decided(job: Path, tmp_path: Path, monkeypatch):
    """The first real job stopped at hermes with the video never rendered: advance() returned there."""
    import os
    import time
    for rel in ("src.mp4", "work/tr.json", "work/sheet_start.png", "work/candidates.png"):
        (job / rel).parent.mkdir(parents=True, exist_ok=True)
        (job / rel).write_bytes(b"x")  # everything before the decision, and no decision.json yet
    con = db.connect(tmp_path)
    db.set_state(con, "01JOB", "hermes")
    seen: list[str] = []

    def fake_hermes(j, c=None, **kw):
        (job / "decision.json").write_text('{"hold": false}', encoding="utf-8")
        (job / "config.json").write_text('{"start": 0, "end": 100}', encoding="utf-8")

    def fake_render(j, c=None):
        seen.append("render")
        out = job / "out.mp4"
        out.write_bytes(b"x")
        later = time.time() + 5
        os.utime(out, (later, later))

    monkeypatch.setattr(stages, "hermes", fake_hermes)
    monkeypatch.setattr(stages, "render", fake_render)
    monkeypatch.setattr(send, "submit", lambda j, c, env=None: (seen.append("mail"), (0, []))[1])
    monkeypatch.setattr(gate, "check_decision", lambda *_a: [])   # the words are judged in test_decision_first.py
    monkeypatch.setattr(stages, "transition", lambda c, j, st, **f: (db.set_state(c, j, st, **f), st)[1])
    stages.advance(job, con)
    assert seen == ["render", "mail"], "no second session after the decision: the worker finishes the job"


@pytest.mark.parametrize("code", ["utf-8", "utf-8-sig", "utf-16", "cp1250"])
def test_her_text_keeps_its_letters_whatever_program_wrote_it(tmp_path: Path, code: str):
    (tmp_path / "prilozi").mkdir()
    (tmp_path / "prilozi" / "Tekst.TXT").write_bytes("Šećer, čaj i žličica đumbira".encode(code))
    assert stages.attachments_text(tmp_path) == ["Šećer, čaj i žličica đumbira"]
    assert (tmp_path / "prilozi" / "Tekst.TXT").read_text(encoding="utf-8") == "Šećer, čaj i žličica đumbira"


def test_a_word_file_nobody_can_open_does_not_stop_her_video(tmp_path: Path):
    (tmp_path / "prilozi").mkdir()
    (tmp_path / "prilozi" / "Recept.DOCX").write_bytes(b"PK locked")
    assert "ne može se otvoriti" in stages.attachments_text(tmp_path)[0]


@pytest.mark.parametrize("written, limit, size", [({}, None, 24.5), ({"max_mb": 25}, "25", 24.5), ({"max_mb": 40}, "17", 16.7)])
def test_the_size_of_the_mail_copy_is_a_setting_not_a_decision(job: Path, monkeypatch, written, limit, size):
    """25 Dec 2026, on the virtual server: a decision without `max_mb` came out at 28.3 MB, and the gate sent it to be repaired."""
    _before_hermes(job)
    (job / "config.json").write_text(json.dumps({"src": "src.mp4", **written}), encoding="utf-8")
    monkeypatch.setattr(stages.config, "load", lambda *a, **k: {"MAX_MAIL_MB": limit} if limit else {})
    seen = []
    monkeypatch.setattr(stages, "run_editor", lambda j, *a, **k: seen.append(json.loads((j / "config.json").read_text(encoding="utf-8"))) or "")
    stages.render(job)
    assert seen[0] == {"src": "src.mp4", "max_mb": size}
