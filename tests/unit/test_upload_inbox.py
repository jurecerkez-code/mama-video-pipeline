"""Block 4.1 and the client's real sending: a real inbox on a free port, the client uploads with resume,
the receipt matches, and the package is handed over as a job folder for the worker and Hermes."""
import hashlib
import json
import socket
import sys
import threading
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "client"))
sys.path.insert(0, str(ROOT / "server"))

uvicorn = pytest.importorskip("uvicorn")
pytest.importorskip("fastapi")
requests = pytest.importorskip("requests")

from inbox.app import create_app  # noqa: E402
from mama_uploader import package, upload  # noqa: E402
from pipeline import db  # noqa: E402


@pytest.fixture
def inbox(tmp_path):
    data = tmp_path / "data"
    con = db.connect(data)
    token = db.add_device(con, "jure-laptop")
    s = socket.socket(); s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]; s.close()
    server = uvicorn.Server(uvicorn.Config(create_app(data, mode="shadow"), host="127.0.0.1", port=port, log_level="error"))
    t = threading.Thread(target=server.run, daemon=True); t.start()
    for _ in range(100):
        if server.started:
            break
        time.sleep(0.05)
    yield {"url": f"http://127.0.0.1:{port}", "token": token, "data": data, "con": con}
    server.should_exit = True
    t.join(5)


def make_package(tmp_path, sizes=(9_000_000, 1_000)):
    files, clips = {}, []
    for i, size in enumerate(sizes, 1):
        name = f"DJI_2026120114{30+i:02d}00_{i:04d}_D.MP4"
        p = tmp_path / "src" / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(bytes([i]) * size)
        files[name] = p
        clips.append({"name": name, "size": size, "sha256": hashlib.sha256(p.read_bytes()).hexdigest(),
                      "recorded_at": f"2026-12-01T14:{30+i:02d}:00"})
    doc = tmp_path / "src" / "Histamin.docx"
    doc.write_bytes(b"PK fake docx")
    m = package.build_manifest({"kind": "single", "scripts": ["Ovo nije mamurluk."], "attachments": [{"path": str(doc)}]},
                               clips, "jure-laptop", "0.1.0")
    files["Histamin.docx"] = doc
    return m, files


def test_upload_finalize_and_handover(inbox, tmp_path):
    m, files = make_package(tmp_path)
    seen = []
    receipt = upload.Uploader(inbox["url"], inbox["token"], waits=(0,)).send(m, files, seen.append)
    assert set(receipt["files"]) == set(files) and sum(seen) == sum(p.stat().st_size for p in files.values())
    job = inbox["data"] / "jobs" / m["package_id"] / "package"
    assert (job / "manifest.json").exists() and (job / "prilozi" / "Histamin.docx").exists()
    assert (job / "skripta.txt").read_text(encoding="utf-8") == "Ovo nije mamurluk."
    assert db.jobs(inbox["con"])[0]["state"] == "received"
    # finalize again: same receipt, no second job (idempotent)
    again = upload.Uploader(inbox["url"], inbox["token"], waits=(0,)).send(m, files, lambda n: None)
    assert again == receipt and len(db.jobs(inbox["con"])) == 1


def test_identical_package_resend_does_not_duplicate_job(inbox, tmp_path):
    m1, files = make_package(tmp_path)
    upload.Uploader(inbox["url"], inbox["token"], waits=(0,)).send(m1, files, lambda n: None)
    m2, files2 = make_package(tmp_path)
    assert m2["package_id"] != m1["package_id"]
    receipt = upload.Uploader(inbox["url"], inbox["token"], waits=(0,)).send(m2, files2, lambda n: None)
    assert receipt["duplicate_of"] == m1["package_id"]
    assert len(db.jobs(inbox["con"])) == 1


def test_every_clip_is_on_the_disk_once(inbox, tmp_path):
    m, files = make_package(tmp_path)
    upload.Uploader(inbox["url"], inbox["token"], waits=(0,)).send(m, files, lambda n: None)
    big = next(iter(files))
    assert [p.parent.name for p in inbox["data"].rglob(big)] == ["package"] and not (inbox["data"] / "inbox" / m["package_id"]).exists()
    # her laptop never heard the receipt (the line dropped): it asks again and nothing travels twice
    up, seen = upload.Uploader(inbox["url"], inbox["token"], waits=(0,)), []
    assert int(up._call("HEAD", f"/v1/packages/{m['package_id']}/files/{big}").headers["Upload-Offset"]) == files[big].stat().st_size
    up.send(m, files, seen.append)
    assert not (inbox["data"] / "inbox" / m["package_id"]).exists()


def test_a_power_cut_while_the_package_is_handed_over(inbox, tmp_path):
    """Before 25 Dec a clip cut off in the copy went to the pipeline with a good receipt, and her camera was emptied."""
    m, files = make_package(tmp_path)
    pid, (big, small) = m["package_id"], [c["name"] for c in m["clips"]]
    up = upload.Uploader(inbox["url"], inbox["token"], waits=(0,))
    up._call("POST", "/v1/packages", json=m)
    for name, p in files.items():
        up._file(pid, name, p, lambda n: None)
    job = inbox["data"] / "jobs" / pid / "package"
    job.mkdir(parents=True)
    (inbox["data"] / "inbox" / pid / small).rename(job / small)      # moved, then the lights went out
    (job / big).write_bytes(b"half")                                 # what an old version left behind
    receipt = up.send(m, files, lambda n: None)
    assert receipt["files"][big] == m["clips"][0]["sha256"] and (job / big).stat().st_size == m["clips"][0]["size"]
    assert (job / small).stat().st_size == 1000 and len(db.jobs(inbox["con"])) == 1


def test_the_same_clips_after_a_failed_video_start_a_new_try(inbox, tmp_path):
    m1, files = make_package(tmp_path)
    up = upload.Uploader(inbox["url"], inbox["token"], waits=(0,))
    up.send(m1, files, lambda n: None)
    db.set_state(inbox["con"], m1["package_id"], "failed", hold_reason="render: disk pun")
    m2, files2 = make_package(tmp_path)
    receipt = up.send(m2, files2, lambda n: None)
    assert "duplicate_of" not in receipt and [j["id"] for j in db.jobs(inbox["con"])] == [m2["package_id"]]
    assert not (inbox["data"] / "jobs" / m1["package_id"]).exists(), "the old try leaves nothing behind"
    db.set_state(inbox["con"], m2["package_id"], "done")
    m3, files3 = make_package(tmp_path)
    again = up.send(m3, files3, lambda n: None)
    assert again["duplicate_of"] == m2["package_id"] and again["state"] == "done", "her program can tell her that it is there already"
    assert not list((inbox["data"] / "inbox").iterdir()), "and the clips she sent for nothing are gone"


def test_the_same_clips_as_another_series_are_another_series(inbox, tmp_path):
    up = upload.Uploader(inbox["url"], inbox["token"], waits=(0,))
    for parts in (3, 4):
        m, files = make_package(tmp_path)
        m.update(kind="series", name="Probava", parts=parts, scripts_combined=True)
        assert "duplicate_of" not in up.send(m, files, lambda n: None)
    assert len(db.jobs(inbox["con"])) == 2


@pytest.mark.parametrize("pid", ["..", ".", "a/b", "", "x" * 65])
def test_a_package_id_is_never_a_way_out_of_the_inbox(inbox, tmp_path, pid):
    m, _ = make_package(tmp_path)
    r = upload.Uploader(inbox["url"], inbox["token"], waits=(0,))._call("POST", "/v1/packages", json={**m, "package_id": pid})
    assert r.status_code == 400 and (inbox["data"] / "queue.sqlite").exists()


def test_a_word_file_in_capital_letters_is_a_word_file(inbox, tmp_path):
    doc = tmp_path / "RECEPT.DOCX"
    doc.write_bytes(b"PK fake docx")
    m, files = make_package(tmp_path)
    a = package.build_manifest({"kind": "single", "attachments": [{"path": str(doc)}]}, m["clips"], "jure-laptop", "0.1.0")
    files = {n: p for n, p in files.items() if n != "Histamin.docx"} | {"RECEPT.DOCX": doc}
    assert upload.Uploader(inbox["url"], inbox["token"], waits=(0,)).send(a, files, lambda n: None)["files"]


def test_questions_at_the_same_moment_never_get_each_others_answer(inbox):
    """25 Dec 2026, on Windows: her list and the look for a new video met on one database connection. In a flood like this one,
    one answer in ten was a 500, and one in ten "unknown device token", which her program shows as "not connected to the server"."""
    from concurrent.futures import ThreadPoolExecutor

    def many(_):
        with requests.Session() as s:
            s.headers["Authorization"] = f"Bearer {inbox['token']}"
            return {s.get(inbox["url"] + "/v1/videos", timeout=30).status_code for _ in range(60)}
    with ThreadPoolExecutor(12) as pool:
        assert set().union(*pool.map(many, range(12))) == {200}


def test_resume_after_a_drop(inbox, tmp_path):
    m, files = make_package(tmp_path)
    up = upload.Uploader(inbox["url"], inbox["token"], waits=(0,))
    up._call("POST", "/v1/packages", json=m)
    big = next(iter(files))
    first = files[big].read_bytes()[: upload.CHUNK]
    up._call("PATCH", f"/v1/packages/{m['package_id']}/files/{big}", data=first, headers={"Upload-Offset": "0"})
    seen = []
    up.send(m, files, seen.append)
    assert seen[0] == upload.CHUNK  # it asked for the offset and went on from there, nothing sent twice


def test_wrong_token_and_bad_names_are_refused(inbox, tmp_path):
    m, files = make_package(tmp_path)
    with pytest.raises(upload.SendFailed):
        upload.Uploader(inbox["url"], "wrong", waits=(0,)).send(m, files, lambda n: None)
    up = upload.Uploader(inbox["url"], inbox["token"], waits=(0,))
    up._call("POST", "/v1/packages", json=m)
    r = up._call("HEAD", f"/v1/packages/{m['package_id']}/files/..%2Fsecret")
    assert r.status_code in (400, 404)


def test_a_corrupt_file_is_sent_again(inbox, tmp_path):
    m, files = make_package(tmp_path)
    up = upload.Uploader(inbox["url"], inbox["token"], waits=(0,))
    up._call("POST", "/v1/packages", json=m)
    small = list(files)[1]
    bad = b"x" * files[small].stat().st_size
    up._call("PATCH", f"/v1/packages/{m['package_id']}/files/{small}", data=bad, headers={"Upload-Offset": "0"})
    receipt = up.send(m, files, lambda n: None)
    assert receipt["files"][small] == m["clips"][1]["sha256"]


def test_no_server_means_send_failed_and_nothing_is_lost(tmp_path):
    m, files = make_package(tmp_path)
    with pytest.raises(upload.SendFailed):
        upload.Uploader("http://127.0.0.1:9", "t", waits=(0,), timeout=1).send(m, files, lambda n: None)
    assert all(p.exists() for p in files.values())


def test_the_window_sends_for_real(inbox, tmp_path, monkeypatch):
    from mama_uploader import config, detect, ui
    sys.path.insert(0, str(ROOT / "tests" / "unit"))
    from test_client_detect import POCKET3, make_drive
    monkeypatch.setattr(package, "videos_dir", lambda: tmp_path / "Videos" / "Nutricentar")
    cam = detect.find_camera(make_drive(tmp_path / "D", POCKET3))
    api = ui.Api([], demo_mode=False, cfg=config.Config(server_url=inbox["url"], device_token=inbox["token"]))
    calls = []
    api._js = lambda name, payload: calls.append((name, payload))
    api._use_camera(cam.clips)
    t0 = time.monotonic()
    api._send({"kind": "series", "name": "Probava", "parts": 2, "scripts": ["dio 1 i dio 2"], "scripts_combined": True})
    assert calls[-1][0] == "done", calls[-3:]
    assert time.monotonic() - t0 < 30, "the window must not wait for the worker before saying thanks"
    local = Path(calls[-1][1]["package"])
    assert json.loads((local / "state.json").read_text(encoding="utf-8"))["state"] == "confirmed"
    assert any(n == "progress" and p["status"].startswith("Šaljem") for n, p in calls)
    assert db.jobs(inbox["con"])[0]["kind"] == "series"
    assert all(c.path.exists() for c in cam.clips), "wipe_camera is off by default: a test stick is never emptied"


def test_after_the_receipt_the_sent_clips_leave_the_camera(inbox, tmp_path, monkeypatch):
    """Decision D2 on mom's laptop (wipe_camera = true): the receipt matches, the clips and sidecars go,
    the window says thanks. This is the path that crashed on 3 Dec (the wipe got the page's dicts)."""
    from mama_uploader import config, detect, ui
    sys.path.insert(0, str(ROOT / "tests" / "unit"))
    from test_client_detect import POCKET3, make_drive
    monkeypatch.setattr(package, "videos_dir", lambda: tmp_path / "Videos" / "Nutricentar")
    root = make_drive(tmp_path / "D", POCKET3)
    cam = detect.find_camera(root)
    foreign = root / "DCIM" / "notes.txt"; foreign.write_text("not a clip")
    api = ui.Api([], demo_mode=False, cfg=config.Config(server_url=inbox["url"], device_token=inbox["token"],
                                                        wipe_camera=True))
    calls = []
    api._js = lambda name, payload: calls.append((name, payload))
    api._use_camera(cam.clips)
    t0 = time.monotonic()        # nobody works on it (the worker is busy with another video): she is not held up for that
    api._send({"kind": "single", "scripts": ["tekst"]})
    assert calls[-1][0] == "done" and time.monotonic() - t0 < 20, calls[-3:]
    assert not any(c.path.exists() for c in cam.clips)
    assert not any(s.exists() for c in cam.clips for s in c.sidecars)
    assert foreign.exists(), "only the files of the package are deleted"
    local = Path(calls[-1][1]["package"])
    assert all((local / c.name).exists() for c in cam.clips), "the verified laptop copy stays"


def test_clips_the_server_already_has_are_deleted_on_the_next_connection(inbox, tmp_path, monkeypatch):
    """A package that waited on the laptop and was sent later: its clips go when the camera comes back."""
    from mama_uploader import config, detect, ui
    sys.path.insert(0, str(ROOT / "tests" / "unit"))
    from test_client_detect import POCKET3, make_drive
    videos = tmp_path / "Videos" / "Nutricentar"
    monkeypatch.setattr(package, "videos_dir", lambda: videos)
    root = make_drive(tmp_path / "D", POCKET3)
    cam = detect.find_camera(root)
    off = ui.Api([], demo_mode=False, cfg=config.Config(server_url=inbox["url"], device_token=inbox["token"]))
    off._js = lambda *a: None
    off._use_camera(cam.clips)
    off._send({"kind": "single", "scripts": [""]})  # confirmed, camera kept (wipe off on this laptop)
    assert all(c.path.exists() for c in cam.clips)
    on = ui.Api([], demo_mode=False, cfg=config.Config(server_url=inbox["url"], device_token=inbox["token"],
                                                       wipe_camera=True))
    shown = []
    on._show = lambda fill: shown.append(fill)
    on._js = lambda name, payload: shown.append((name, payload))
    on.camera_found(detect.find_camera(root).clips)
    assert not any(c.path.exists() for c in cam.clips)
    assert on._clips == [] and shown, "the window opens on the thanks screen"
    shown[0]()
    assert shown[-1][0] == "done"


def test_mamactl_writes_the_client_toml(tmp_path, monkeypatch, capsys):
    import mamactl
    from mama_uploader import config
    monkeypatch.setenv("DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv("MAMA_ENV", str(tmp_path / "none.env"))
    toml = tmp_path / "client.toml"
    mamactl.main(["device", "add", "jure-laptop", "--client-toml", str(toml)])
    cfg = config.load(toml)
    assert cfg.server_url == "http://127.0.0.1:8787" and len(cfg.device_token) > 30
    assert cfg.device_token not in capsys.readouterr().out
    con = db.connect(tmp_path / "data")
    assert db.device_for_token(con, cfg.device_token) == "jure-laptop"


def test_client_toml_with_a_bom_is_read(tmp_path):
    from mama_uploader import config
    p = tmp_path / "client.toml"
    p.write_bytes("﻿server_url = \"http://x:1\"\ndevice_token = \"abc\"\n".encode("utf-8"))
    assert config.load(p).device_token == "abc"


def test_no_server_shows_e5_at_once_and_keeps_the_copy(tmp_path, monkeypatch):
    from mama_uploader import config, detect, ui
    sys.path.insert(0, str(ROOT / "tests" / "unit"))
    from test_client_detect import POCKET3, make_drive
    monkeypatch.setattr(package, "videos_dir", lambda: tmp_path / "Videos" / "Nutricentar")
    cam = detect.find_camera(make_drive(tmp_path / "D", POCKET3))
    api = ui.Api([], demo_mode=False, cfg=config.Config(server_url="http://127.0.0.1:9", device_token="t"))
    calls = []
    api._js = lambda name, payload: calls.append((name, payload))
    api._clips = [c.for_window() for c in cam.clips]
    t0 = time.monotonic()
    api._send({"kind": "single", "scripts": [""]})
    assert calls[-1][0] == "offline" and time.monotonic() - t0 < 15
    kept = list((tmp_path / "Videos" / "Nutricentar").iterdir())[0]
    assert json.loads((kept / "state.json").read_text(encoding="utf-8"))["state"] == "local_ok"
    assert all(c.path.exists() for c in cam.clips)


def test_a_package_left_on_the_laptop_is_sent_later(inbox, tmp_path, monkeypatch):
    from mama_uploader import config, detect, pending, ui
    sys.path.insert(0, str(ROOT / "tests" / "unit"))
    from test_client_detect import POCKET3, make_drive
    videos = tmp_path / "Videos" / "Nutricentar"
    monkeypatch.setattr(package, "videos_dir", lambda: videos)
    cam = detect.find_camera(make_drive(tmp_path / "D", POCKET3))
    doc = tmp_path / "Probava.docx"; doc.write_bytes(b"PK docx")
    # 1. server off: the package stays on the laptop as local_ok
    off = ui.Api([], demo_mode=False, cfg=config.Config(server_url="http://127.0.0.1:9", device_token="t"))
    off._js = lambda *a: None
    off._clips = [c.for_window() for c in cam.clips]
    off._send({"kind": "single", "scripts": ["tekst"], "attachments": [{"path": str(doc)}]})
    assert [d.name for d in pending.waiting(videos)]
    # 2. server back: the pending sender sends it with its attachment, once
    lock = threading.Lock()
    up = upload.Uploader(inbox["url"], inbox["token"], waits=(0,))
    assert pending.send_waiting(videos, up, lock) == 1
    assert pending.waiting(videos) == [] and pending.send_waiting(videos, up, lock) == 0
    job = db.jobs(inbox["con"])[0]
    assert job["state"] == "received"
    assert (inbox["data"] / "jobs" / job["id"] / "package" / "prilozi" / "Probava.docx").exists()


def test_pending_waits_while_mom_is_sending(inbox, tmp_path):
    from mama_uploader import pending
    d = tmp_path / "Videos" / "pkg"
    d.mkdir(parents=True)
    (d / "state.json").write_text('{"state": "local_ok"}')
    (d / "manifest.json").write_text("{}")
    lock = threading.Lock()
    lock.acquire()
    assert pending.send_waiting(tmp_path / "Videos", upload.Uploader(inbox["url"], inbox["token"], waits=(0,)), lock) == 0


def camera(tmp_path, monkeypatch, inbox, wipe=True, **cfg):
    from mama_uploader import config, detect, ui
    sys.path.insert(0, str(ROOT / "tests" / "unit"))
    from test_client_detect import POCKET3, make_drive
    monkeypatch.setattr(package, "videos_dir", lambda: tmp_path / "Videos" / "Nutricentar")
    cam = detect.find_camera(make_drive(tmp_path / "D", POCKET3))
    api = ui.Api([], demo_mode=False, cfg=config.Config(server_url=inbox["url"], device_token=cfg.get("token", inbox["token"]), wipe_camera=wipe))
    calls = []
    api._js = lambda name, payload: calls.append((name, payload))
    api._use_camera(cam.clips)
    return api, cam, calls, tmp_path / "Videos" / "Nutricentar"


def test_a_cable_pulled_while_copying_says_so_and_leaves_nothing_behind(inbox, tmp_path, monkeypatch):
    """Before 25 Dec she read "Snimke su sigurno spremljene na laptopu", and they were not: nothing was ever sent from there."""
    api, cam, calls, videos = camera(tmp_path, monkeypatch, inbox)
    real, n = package.copy_verified, []

    def pulled(src, dest, on_bytes):
        n.append(dest)
        if len(n) == 2:
            dest.write_bytes(b"half")
            raise OSError(5, "Input/output error")
        return real(src, dest, on_bytes)
    monkeypatch.setattr(package, "copy_verified", pulled)
    api._send({"kind": "single", "scripts": [""]})
    assert calls[-1][0] == "notCopied" and not list(videos.iterdir()) and not db.jobs(inbox["con"])
    assert all(c.path.exists() for c in cam.clips)


def test_the_same_clips_again_tell_her_that_the_video_is_there(inbox, tmp_path, monkeypatch):
    api, cam, calls, _ = camera(tmp_path, monkeypatch, inbox, wipe=False)
    api._send({"kind": "single", "scripts": [""]})
    assert calls[-1] == ("done", {"package": calls[-1][1]["package"], "there": ""})
    db.set_state(inbox["con"], db.jobs(inbox["con"])[0]["id"], "done")
    api._use_camera(cam.clips)
    time.sleep(1.1)         # the folder's name is the second
    api._send({"kind": "single", "scripts": [""]})
    assert calls[-1][0] == "done" and calls[-1][1]["there"] == "done" and len(db.jobs(inbox["con"])) == 1


def test_a_laptop_the_server_does_not_know_says_so(inbox, tmp_path, monkeypatch):
    api, _, calls, videos = camera(tmp_path, monkeypatch, inbox, token="wrong")
    api._send({"kind": "single", "scripts": [""]})
    assert calls[-1] == ("offline", {"access": False})
    assert json.loads(next(videos.glob("*/state.json")).read_text())["state"] == "local_ok", "the clips are safe and go once Jure fixed it"


def test_two_parts_may_both_have_a_file_with_the_same_name(inbox, tmp_path, monkeypatch):
    api, _, calls, _ = camera(tmp_path, monkeypatch, inbox)
    att = []
    for k in (1, 2):
        p = tmp_path / f"dio{k}" / "tekst.txt"
        p.parent.mkdir()
        p.write_text(f"tekst za dio {k}", encoding="utf-8")
        att.append({"path": str(p), "part": k})
    api._send({"kind": "series", "name": "Probava", "parts": 2, "scripts": ["", ""], "attachments": att})
    assert calls[-1][0] == "done", calls[-3:]
    pril = next((inbox["data"] / "jobs").glob("*/package/prilozi"))
    assert {p.name: p.read_text(encoding="utf-8") for p in pril.iterdir()} == {"tekst.txt": "tekst za dio 1", "tekst (2).txt": "tekst za dio 2"}


def test_a_camera_that_comes_while_she_sends_waits_its_turn(inbox, tmp_path, monkeypatch):
    api, cam, calls, _ = camera(tmp_path, monkeypatch, inbox, wipe=False)
    api._sending = True
    api._clips, api._cam_clips = [], []
    api.camera_found(cam.clips)
    assert calls == [] and api.send({"kind": "single"})["error"].startswith("Još šaljem"), "nothing changes under her"
    api._sending = False
    api._window = type("W", (), {"hide": lambda self: calls.append("hidden")})()
    api._show = lambda fill: fill()
    api.close()
    for _ in range(50):
        if calls:
            break
        time.sleep(0.05)
    assert calls[-1][0] == "reset" and calls[-1][1]["clips_label"] == "2 snimke", "after U redu it is their turn"


def test_a_package_the_server_refuses_does_not_hold_up_the_next_one(inbox, tmp_path, monkeypatch):
    from mama_uploader import pending, update
    videos, up = tmp_path / "Videos", upload.Uploader(inbox["url"], inbox["token"], waits=(0,))
    for k, spoil in enumerate(("kind", "file", "")):
        m, files = make_package(tmp_path / str(k), sizes=(1000 + k,))
        d = videos / f"2026-12-2{k}_100000"
        (d / "prilozi").mkdir(parents=True)
        for n, p in files.items():
            (d / ("prilozi" if n.endswith(".docx") else ".") / n).write_bytes(p.read_bytes())
        if spoil == "kind":
            m["kind"] = "nobody knows this"
        if spoil == "file":
            (d / m["clips"][0]["name"]).unlink()
        (d / "manifest.json").write_text(json.dumps(m), encoding="utf-8")
        package.write_state(d, {"state": "local_ok"})
    assert pending.send_waiting(videos, up, threading.Lock()) == 1 and len(db.jobs(inbox["con"])) == 1
    why = pending.problems(videos)
    assert len(why) == 2 and why[0].startswith("2026-12-20") and "400" in why[0]
    calls = []
    monkeypatch.setattr(up, "send", lambda *a: calls.append(1))
    pending.send_waiting(videos, up, threading.Lock())
    assert not calls, "and it is not tried again every 15 minutes"
    told = []
    monkeypatch.setattr("pipeline.notify.tell", lambda data, env, text: told.append(text))
    u = update.Updater(inbox["url"], inbox["token"], tmp_path, videos, lambda: True, threading.Lock())
    assert u.report() and u.report()
    assert len(told) == 1 and "ne može poslati" in told[0], "Jure hears about it once"


def test_a_package_that_went_later_starts_the_watch_for_its_video(tmp_path, monkeypatch):
    """Sent when the server came back: her window opened up to ten minutes after the video was finished (found by tests/e2e)."""
    from mama_uploader import pending
    told = []
    s = pending.PendingSender(tmp_path, lambda: None, threading.Lock(), on_sent=lambda: (told.append(1), s.stop()))
    monkeypatch.setattr(pending, "FIRST_CHECK_AFTER_S", 0)
    monkeypatch.setattr(pending, "send_waiting", lambda *a: 1)
    s.run()
    assert told == [1]


def test_a_copy_that_never_ended_goes_after_a_day(tmp_path):
    import os
    old, new, hers, sent = (tmp_path / n for n in ("2026-12-01_100000", "2026-12-25_100000", "Moj izlet", "2026-12-02_100000"))
    for d in (old, new, hers, sent):
        d.mkdir()
        (d / "DJI_0001.MP4").write_bytes(b"x")
    package.write_state(sent, {"state": "confirmed"})
    for d in (old, hers, sent):
        os.utime(d, (1000, 1000))
    assert package.clean_broken(tmp_path) == ["2026-12-01_100000"]
    assert new.exists() and hers.exists() and sent.exists()


def test_the_camera_that_only_charges_is_asked_for_its_clips_once(tmp_path):
    from mama_uploader import detect
    cable, asked = [True], []
    w = detect.Watcher(lambda cam: None, lambda root: None, roots=lambda: [], on_charging=asked.append, on_cable=lambda: cable[0])
    for t in (0, 10, 19):
        w.charging(t)
    assert not asked
    w.charging(21), w.charging(300)
    assert asked == [True], "once per plug in"
    cable[0] = False
    w.charging(301)
    cable[0] = True
    w.charging(302), w.charging(330)
    assert asked == [True, False, True]
    (tmp_path / "DCIM").mkdir()
    w.known = {tmp_path}
    w.charging(331), w.charging(400)
    assert asked == [True, False, True, False], "an empty card is not a wrong choice on the camera"


def test_a_window_nobody_touches_does_not_stop_updates(monkeypatch):
    from mama_uploader import ui
    api = ui.Api([], demo_mode=False)
    assert api.idle()
    api._visible = True
    api.touched()
    assert not api.idle()
    api._touched -= ui.Api.IDLE_AFTER_S + 1
    assert api.idle()
    api._sending = True
    assert not api.idle()
