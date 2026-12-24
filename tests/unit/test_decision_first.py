"""The decision is judged before the hour of rendering, a silent model costs nobody anything, and the voice finds her lips
by itself (features/04_edit.feature; D26)."""
import json
import os
import sys
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "server"))
from pipeline import config, db, gate, review, send, stages, versions, vision  # noqa: E402


@pytest.fixture
def job(tmp_path, monkeypatch):
    monkeypatch.setenv("MAMA_ENV", str(tmp_path / "no.env"))
    monkeypatch.setenv("DATA_DIR", str(tmp_path))
    j = tmp_path / "jobs" / "J1"
    (j / "package").mkdir(parents=True)
    (j / "work").mkdir()
    (j / "package" / "manifest.json").write_text(json.dumps({"kind": "single", "clips": [], "scripts": []}), encoding="utf-8")
    for f in ("src.mp4", "work/tr.json", "work/sheet_start.png", "work/candidates.png"):
        (j / f).write_bytes(b"[]")
    decide(j, "a")
    monkeypatch.setattr(stages, "transition", lambda c, i, s, **f: db.set_state(c, i, s, **f))
    monkeypatch.setattr(send, "transition", lambda c, i, s, **f: db.set_state(c, i, s, **f))
    return j


def decide(j, title):
    for n in ("decision.json", "config.json"):
        (j / n).write_text(json.dumps({"title": title, "start": 0, "end": 9}), encoding="utf-8")


def run(job, monkeypatch, answers, doubts=()):
    """advance() with a stand in Hermes and render. answers: the gate's reasons for each time the decision is read."""
    con, log, left = db.connect(job.parents[1]), [], list(answers)
    db.set_state(con, job.name, "hermes")
    monkeypatch.setattr(gate, "check_decision", lambda *a: left.pop(0))
    monkeypatch.setattr(gate, "doubts", lambda *a: list(doubts))

    def hermes(j, c=None, **k):
        log.append("hermes: " + ("; ".join(x for x in (j / "task.md").read_text(encoding="utf-8").splitlines() if "rječnik" in x or "lišće" in x)))
        decide(j, "b")

    def render(j, c=None):
        log.append("render")
        (j / "out.mp4").write_bytes(b"v")
        os.utime(j / "out.mp4", (time.time() + 5,) * 2)
    monkeypatch.setattr(stages, "hermes", hermes)
    monkeypatch.setattr(stages, "render", render)
    monkeypatch.setattr(send, "submit", lambda j, c, env=None: log.append("gate"))
    stages.advance(job, con)
    return log, db.get_job(con, job.name)


def test_a_wrong_word_goes_back_to_hermes_before_anything_is_rendered(job, monkeypatch):
    log, _ = run(job, monkeypatch, [["nema u hrvatskom rječniku: crjeva"], []])
    assert log == ["hermes: nema u hrvatskom rječniku: crjeva", "render", "gate"]


def test_a_decision_that_stays_wrong_is_held_and_never_rendered(job, monkeypatch):
    log, row = run(job, monkeypatch, [["nema u hrvatskom rječniku: crjeva"], ["nema u hrvatskom rječniku: crjeva"]])
    assert "render" not in log and row["state"] == "held" and "crjeva" in row["hold_reason"]


def test_a_doubt_of_the_model_is_asked_once_and_never_holds(job, monkeypatch):
    log, _ = run(job, monkeypatch, [[], []], doubts=["možda krivo čuta riječ: lišće"])
    assert [x.split(":")[0] for x in log] == ["hermes", "render", "gate"]


def test_a_hold_of_hermes_is_respected_at_once(job, monkeypatch):
    log, row = run(job, monkeypatch, [[gate.HOLD + ": test"]], doubts=["x"])
    assert log == [] and row["state"] == "held"


@pytest.mark.parametrize("was, then", [("render", "needs_fix"), ("needs_fix", "held")])
def test_a_silent_model_waits_ten_minutes_and_keeps_the_second_chance(job, monkeypatch, was, then):
    con = db.connect(job.parents[1])
    db.set_state(con, "J1", was)
    (job / "out.mp4").write_bytes(b"v")

    def silent(*a):
        raise vision.NoAnswer("HTTP 503")
    monkeypatch.setattr(gate, "check", silent)
    assert send.submit(job, con)[0] == 3
    row = db.get_job(con, "J1")
    assert row["state"] == "gate" and row["next_try_at"] > db.now() and "gate" in stages.ACTIVE
    monkeypatch.setattr(stages, "render", lambda *a: pytest.fail("the video is there, nothing is rendered again"))
    stages.advance(job, con)
    assert json.loads((job / "work" / send.WAIT).read_text())["tries"] == 2
    monkeypatch.setattr(gate, "check", lambda *a: ["tekst preko lica"])
    stages.advance(job, con)
    assert db.get_job(con, "J1")["state"] == then, "waiting did not use up Hermes' second chance, and did not give a third"


def test_after_twelve_hours_of_silence_jure_hears_about_it(job, monkeypatch):
    con = db.connect(job.parents[1])
    db.set_state(con, "J1", "gate")
    (job / "work" / send.WAIT).write_text(json.dumps({"tries": 72, "was": "render"}))
    monkeypatch.setattr(gate, "check", lambda *a: (_ for _ in ()).throw(vision.NoAnswer("x")))
    send.submit(job, con)
    assert db.get_job(con, "J1")["state"] == "held"


@pytest.mark.parametrize("sync, renders, advance", [
    ({"median_ms": 32, "voice_advance": .018, "offsets_ms": [30, 32, 35]}, 2, .018),
    ({"median_ms": 5, "voice_advance": .045, "offsets_ms": [5, 5, 5]}, 1, None),
    ({"median_ms": 40, "voice_advance": .01, "offsets_ms": [40]}, 1, None)])
def test_the_voice_is_moved_to_her_lips_by_itself(job, monkeypatch, sync, renders, advance):
    calls = []

    def editor(j, cmd, *a, **k):
        calls.append((cmd, json.loads((j / "config.json").read_text()).get("mix_only")))
        if cmd == "sync":
            now = {"median_ms": 0, "voice_advance": .018, "offsets_ms": [0, 0, 0]} if sum(c == "render" for c, _ in calls) > 1 else sync
            (j / "work" / "sync.json").write_text(json.dumps(now))
        return ""
    monkeypatch.setattr(stages, "run_editor", editor)
    stages.render(job)
    r = [m for c, m in calls if c == "render"]
    c = json.loads((job / "config.json").read_text())
    assert len(r) == renders and c.get("voice_advance") == advance and "mix_only" not in c
    assert r[1:] in ([], [True]), "the second pass is only the fast mix"


def test_a_camera_is_remembered_from_clips_with_text(job, monkeypatch):
    cams = {"a.mp4": "1920,1080,90", "b.mp4": "1920,1080,0"}
    said = {"a.mp4": "unknown", "b.mp4": "mirrored"}
    monkeypatch.setattr(stages, "mirror", lambda j, c: {"verdict": said[c.name]})
    monkeypatch.setattr(stages, "camera", lambda c: cams[c.name])
    a, b = Path("a.mp4"), Path("b.mp4")
    assert stages.mirrored_clips(job, [a]) == [1], "her phone's front camera is known to be mirrored"
    assert stages.known_cameras(job.parents[1]) == {}, "an assumption is not written down as something that was read"
    assert stages.mirrored_clips(job, [b]) == [1]
    said["b.mp4"] = "unknown"
    assert stages.mirrored_clips(job, [b]) == [1], "a new camera is learned from the first clip with text"
    said["b.mp4"] = "normal"
    stages.mirrored_clips(job, [b])
    said["b.mp4"] = "unknown"
    assert stages.mirrored_clips(job, [b]) == [], "a camera that was seen both ways decides nothing"


def test_the_mode_is_changed_with_one_command_and_beats_the_env(job, tmp_path, capsys):
    import mamactl
    assert config.mode({"DATA_DIR": str(tmp_path), "PIPELINE_MODE": "shadow"}) == "shadow"
    mamactl.main(["mode", "auto"])
    assert config.mode({"DATA_DIR": str(tmp_path), "PIPELINE_MODE": "shadow"}) == "auto" and "mami" in capsys.readouterr().out


def test_jure_approves_a_held_video(job, monkeypatch, capsys):
    import mamactl
    con = db.connect(job.parents[1])
    db.set_state(con, "J1", "held", hold_reason="x")
    with pytest.raises(SystemExit):
        mamactl.main(["approve", "J1"])
    (job / "out.mp4").write_bytes(b"v")
    sent = []
    monkeypatch.setenv("MAIL_MOM", "mama@example.com")
    monkeypatch.setattr(gate, "send_message", lambda env, s, b, to, attachment=None: (sent.append(to), to)[1])
    mamactl.main(["approve", "J1"])
    assert sent == ["mama@example.com"] and db.get_job(con, "J1")["state"] == "done" and versions.for_mom(job, "shadow")
    monkeypatch.setenv("MAIL_JURE", "jure@example.com")
    mamactl.main(["resend", "J1"])
    assert sent[-1] == "jure@example.com"


def test_loud_places_without_a_word_are_in_the_task(job):
    (job / "work" / "tr.json").write_text(json.dumps([{"words": [{"w": "Dan.", "s": 1.0, "e": 1.5}]}]))
    (job / "work" / "regions.json").write_text(json.dumps({"regions": [[1.0, 1.5], [3.0, 3.6]]}))
    t = stages.write_task(job).read_text(encoding="utf-8")
    assert "- 3.00 to 3.60" in t and "- 1.00" not in t


def test_a_short_id_never_opens_a_part_of_a_series_instead(job):
    con = db.connect(job.parents[1])
    for i in ("P-1", "P"):
        db.set_state(con, i, "done")
    assert db.get_job(con, "P")["id"] == "P" and review.REVISABLE
