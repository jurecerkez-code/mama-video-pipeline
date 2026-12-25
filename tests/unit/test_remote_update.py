"""Block 5.4: device reports and the remote update of mom's app, against a real inbox on a free port."""
import datetime as dt
import hashlib
import io
import json
import os
import re
import socket
import subprocess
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
from mama_uploader import update  # noqa: E402
from pipeline import clients, db  # noqa: E402

OLD_EXE = b"MZ old version " * 200
NEW_EXE = b"MZ new version " * 300


@pytest.fixture
def inbox(tmp_path):
    data = tmp_path / "data"
    con = db.connect(data)
    token = db.add_device(con, "mama-laptop")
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


def exe_file(tmp_path, content: bytes, name="MamaUploader.exe") -> Path:
    p = tmp_path / "build" / name
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(content)
    return p


def auth(t):
    return {"Authorization": f"Bearer {t}"}


# ---------------------------------------------------------------- server side
def test_nothing_published_and_no_token(inbox):
    r = requests.get(f"{inbox['url']}/v1/client/latest", headers=auth(inbox["token"]))
    assert r.status_code == 404
    assert requests.get(f"{inbox['url']}/v1/client/latest").status_code == 401
    assert requests.post(f"{inbox['url']}/v1/devices/report", json={}).status_code == 401


def test_published_exe_is_served_with_its_hash_and_older_ones_are_pruned(inbox, tmp_path):
    for v in ("0.1.0", "0.2.0", "0.3.0"):
        clients.publish(inbox["data"], exe_file(tmp_path, f"MZ {v} ".encode() * 300), v)
    info = requests.get(f"{inbox['url']}/v1/client/latest", headers=auth(inbox["token"])).json()
    assert info["version"] == "0.3.0" and info["size"] == len(b"MZ 0.3.0 " * 300)
    body = requests.get(f"{inbox['url']}/v1/client/download/0.3.0", headers=auth(inbox["token"])).content
    assert hashlib.sha256(body).hexdigest() == info["sha256"]
    # the one before stays for a client that falls back, the oldest is gone
    names = sorted(p.name for p in clients.folder(inbox["data"]).glob("*.exe"))
    assert names == ["MamaUploader-0.2.0.exe", "MamaUploader-0.3.0.exe"]
    part = requests.get(f"{inbox['url']}/v1/client/download/0.3.0", headers={**auth(inbox["token"]), "Range": "bytes=10-19"})
    assert part.status_code == 206 and part.content == body[10:20]
    assert requests.get(f"{inbox['url']}/v1/client/download/9.9.9", headers=auth(inbox["token"])).status_code == 404
    assert requests.get(f"{inbox['url']}/v1/client/download/..%2Fqueue", headers=auth(inbox["token"])).status_code in (400, 404)


def test_a_report_is_stored_and_a_silent_device_is_found(inbox):
    r = requests.post(f"{inbox['url']}/v1/devices/report", headers=auth(inbox["token"]),
                      json={"client_version": "0.1.0", "pending": 1, "free_gb": 41.5, "windows": "Windows-11",
                            "update": "", "log_tail": ["a"] * 50, "password": "never stored"})
    assert r.status_code == 200
    d = clients.devices(inbox["con"])[0]
    assert d["client_version"] == "0.1.0" and d["pending"] == 1 and d["free_gb"] == 41.5 and "password" not in d
    assert clients.silent(inbox["con"]) == []
    later = dt.datetime.now(dt.timezone.utc) + dt.timedelta(days=8)
    assert [x["name"] for x in clients.silent(inbox["con"], now=later)] == ["mama-laptop"]


class FakeResponse(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *a):
        self.close()


def github(releases, files):
    def opener(url, token=None, timeout=60):
        if url.startswith("https://api.github.com/"):
            return FakeResponse(json.dumps(releases).encode())
        return FakeResponse(files[url])
    return opener


def release(tag, assets, draft=False):
    return {"tag_name": tag, "draft": draft,
            "assets": [{"name": n, "browser_download_url": f"https://dl/{tag}/{n}"} for n in assets]}


def test_sync_takes_the_newest_client_release_and_checks_its_hash(tmp_path):
    data = tmp_path / "data"
    sha = hashlib.sha256(NEW_EXE).hexdigest()
    releases = [release("client-v0.1.0", ["MamaUploader.exe"]),
                release("client-v0.3.0", ["MamaUploader.exe"], draft=True),
                release("server-v9.0.0", ["MamaUploader.exe"]),
                release("client-v0.2.0", ["MamaUploader.exe", "MamaUploader.exe.sha256", "install.ps1"])]
    files = {"https://dl/client-v0.1.0/MamaUploader.exe": OLD_EXE,
             "https://dl/client-v0.2.0/MamaUploader.exe": NEW_EXE,
             "https://dl/client-v0.2.0/MamaUploader.exe.sha256": f"{sha}  MamaUploader.exe".encode()}
    info = clients.sync(data, opener=github(releases, files))
    assert info["version"] == "0.2.0" and info["sha256"] == sha
    assert clients.sync(data, opener=github(releases, files)) is None, "nothing newer: nothing to do"
    files["https://dl/client-v0.2.0/MamaUploader.exe.sha256"] = b"0" * 64
    with pytest.raises(ValueError):
        clients.sync(tmp_path / "other", opener=github(releases, files))


def test_mamactl_client_publish_and_devices(inbox, tmp_path, monkeypatch, capsys):
    import mamactl
    monkeypatch.setenv("DATA_DIR", str(inbox["data"]))
    mamactl.main(["client", "publish", str(exe_file(tmp_path, NEW_EXE)), "--version", "0.2.0"])
    assert "objavljeno: 0.2.0" in capsys.readouterr().out
    mamactl.main(["devices"])
    assert "mama-laptop" in capsys.readouterr().out


# ---------------------------------------------------------------- client side
class Launch:
    """Stands in for starting the new exe: writes the marker (it started) or exits at once (it did not)."""

    procs: list = []

    def __init__(self, starts: bool):
        self.starts, self.calls = starts, []

    def __call__(self, args):
        self.calls.append(args)
        if self.starts:
            Path(args[args.index("--after-update") + 1]).write_text("0.2.0")
            proc = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(30)"])
        else:
            proc = subprocess.Popen([sys.executable, "-c", "raise SystemExit(3)"])
        Launch.procs.append(proc)
        return proc


@pytest.fixture(autouse=True)
def stop_launched():
    yield
    for p in Launch.procs:
        if p.poll() is None:
            p.kill()
    Launch.procs.clear()


def make_updater(inbox, tmp_path, *, idle=True, starts=True, lock=None):
    app = tmp_path / "app"
    (app).mkdir(exist_ok=True)
    (app / "MamaUploader.exe").write_bytes(OLD_EXE)
    launch = Launch(starts)
    u = update.Updater(inbox["url"], inbox["token"], app, tmp_path / "videos", lambda: idle, lock or threading.Lock(),
                       current="0.1.0", frozen=True, launch=launch, timeout=5)
    return u, app, launch


def test_the_app_reports_and_switches_to_a_newer_version_while_idle(inbox, tmp_path):
    clients.publish(inbox["data"], exe_file(tmp_path, NEW_EXE), "0.2.0")
    u, app, launch = make_updater(inbox, tmp_path)
    assert u.tick() is True, "the new version took over: this process exits"
    assert (app / "MamaUploader.exe").read_bytes() == NEW_EXE
    assert (app / "MamaUploader.old.exe").read_bytes() == OLD_EXE, "the old exe stays for a manual way back"
    assert launch.calls and launch.calls[0][1] == "--after-update"
    assert clients.devices(inbox["con"])[0]["client_version"] == "0.1.0"
    assert "updated 0.1.0 -> 0.2.0" in json.loads((app / "update_state.json").read_text())["last_result"]


def test_a_version_that_does_not_start_is_rolled_back_and_not_tried_again(inbox, tmp_path, monkeypatch):
    monkeypatch.setattr(update, "START_TIMEOUT_S", 2)
    clients.publish(inbox["data"], exe_file(tmp_path, NEW_EXE), "0.2.0")
    u, app, launch = make_updater(inbox, tmp_path, starts=False)
    assert u.tick() is False
    assert (app / "MamaUploader.exe").read_bytes() == OLD_EXE, "the old version keeps running"
    assert not (app / "MamaUploader.old.exe").exists()
    state = json.loads((app / "update_state.json").read_text())
    assert state["bad_versions"] == ["0.2.0"] and "did not start" in state["last_result"]
    assert u.tick() is False and len(launch.calls) == 1, "a bad version is never tried twice"
    u.report()
    assert "did not start" in clients.devices(inbox["con"])[0]["update"], "Jure sees it in mamactl devices"


def test_no_switch_while_the_window_is_open_or_a_package_is_being_sent(inbox, tmp_path):
    clients.publish(inbox["data"], exe_file(tmp_path, NEW_EXE), "0.2.0")
    u, app, launch = make_updater(inbox, tmp_path, idle=False)
    assert u.tick() is False and not launch.calls
    assert (app / "update" / "MamaUploader-0.2.0.exe").read_bytes() == NEW_EXE, "downloaded already, applied later"
    busy = threading.Lock(); busy.acquire()
    u2, app2, launch2 = make_updater(inbox, tmp_path, lock=busy)
    assert u2.tick() is False and not launch2.calls


def test_a_broken_download_is_resumed_and_a_wrong_one_deleted(inbox, tmp_path):
    info = clients.publish(inbox["data"], exe_file(tmp_path, NEW_EXE), "0.2.0")
    u, app, _ = make_updater(inbox, tmp_path)
    part = app / "update" / "MamaUploader-0.2.0.part"
    part.parent.mkdir()
    part.write_bytes(NEW_EXE[:1000])
    assert u.download(info).read_bytes() == NEW_EXE
    bad = dict(info, sha256="0" * 64, version="0.2.0")
    (app / "update" / "MamaUploader-0.2.0.exe").unlink()
    assert u.download(bad) is None and not part.exists()


def test_started_from_source_it_only_reports(inbox, tmp_path):
    clients.publish(inbox["data"], exe_file(tmp_path, NEW_EXE), "0.2.0")
    u, app, launch = make_updater(inbox, tmp_path)
    u.frozen = False
    assert u.tick() is False and not launch.calls
    assert clients.devices(inbox["con"])[0]["reported_at"]


def test_versions_compare_as_numbers():
    assert update.is_newer("0.10.0", "0.9.9") and not update.is_newer("0.1.0", "0.1.0")
    assert not update.is_newer("banana", "0.1.0")


# ---------------------------------------------------------------- a new laptop (mamactl device add)

def test_a_six_digit_code_becomes_an_installer_with_its_own_token(tmp_path, monkeypatch, capsys):
    import base64
    from fastapi.testclient import TestClient
    from inbox.app import create_app
    import mamactl
    monkeypatch.setenv("DATA_DIR", str(tmp_path))
    monkeypatch.setenv("REVIEW_BASE_URL", "http://video-server.tail1.ts.net:8787")
    monkeypatch.setenv("INBOX_BIND", "100.1.2.3")
    mamactl.main(["device", "add", "mama-laptop"])
    said = capsys.readouterr().out
    code = re.search(r"irm http://video-server\.tail1\.ts\.net:8787/novi/(\d{6}) \| iex", said)[1]
    assert "http://100.1.2.3:8787" in said, "the way out when the name is not found"
    c = TestClient(create_app(tmp_path))
    script = c.get(f"/novi/{code}").text
    token = re.search(r"-Token '([\w-]+)' -Server 'http://video-server\.tail1\.ts\.net:8787'", script)[1]
    sent = base64.b64decode(re.search(r"FromBase64String\('([^']+)'\)", script)[1])
    assert sent == (ROOT / "client/install.ps1").read_bytes()
    assert sent.startswith(b"\xef\xbb\xbf"), "without the mark Windows PowerShell reads č and š as garbage"
    assert c.get("/v1/videos", headers={"Authorization": f"Bearer {token}"}).status_code == 200
    again = re.search(r"-Token '([\w-]+)'", c.get(f"/novi/{code}").text)[1]
    assert c.get("/v1/videos", headers={"Authorization": f"Bearer {token}"}).status_code == 401, "a second run ends the token before"
    assert c.get("/v1/videos", headers={"Authorization": f"Bearer {again}"}).status_code == 200
    con = db.connect(tmp_path)
    con.execute("UPDATE invites SET expires_at='2020-01-01T00:00:00+00:00'")
    con.commit()
    assert "ne vrijedi" in c.get(f"/novi/{code}").text


def test_guessing_the_code_ends_it(tmp_path):
    con = db.connect(tmp_path)
    code = clients.invite(con, "mama-laptop")
    for i in range(clients.INVITE_TRIES):
        assert "ne vrijedi" in clients.installer(con, "nope", "http://x")
    assert "ne vrijedi" in clients.installer(con, code, "http://x") and not clients.devices(con)


def test_what_a_forced_end_left_in_the_temporary_folder_goes(tmp_path):
    """40 MB every time her program was ended by force. Only its own folders, and none that a running copy may be using."""
    def unpacked(name, days, ours=True):
        d = tmp_path / name
        (d / "ui").mkdir(parents=True)
        (d / "ui" / ("nutricentar.ico" if ours else "other.ico")).write_bytes(b"x")
        os.utime(d, (time.time() - days * 86400,) * 2)
        return d
    mine, old, young, other = unpacked("_MEI1", 30), unpacked("_MEI2", 2), unpacked("_MEI3", 0), unpacked("_MEI4", 9, ours=False)
    update.clean_unpacked(str(mine))
    assert mine.exists() and young.exists() and other.exists() and not old.exists()
    update.clean_unpacked()                                        # run from source: nothing to look at
