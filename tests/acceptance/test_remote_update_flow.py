"""Step definitions for the Block 5.4 scenarios of features/06_runs_by_itself.feature."""
import datetime as dt
import hashlib
import io
import json
import socket
import subprocess
import sys
import threading
import time
from pathlib import Path

import pytest
from pytest_bdd import given, parsers, scenario, then, when

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "client"))
sys.path.insert(0, str(ROOT / "server"))
uvicorn = pytest.importorskip("uvicorn")
requests = pytest.importorskip("requests")

from inbox.app import create_app  # noqa: E402
from mama_uploader import update  # noqa: E402
from pipeline import clients, db  # noqa: E402

FEATURE = "../../features/06_runs_by_itself.feature"
OLD, NEW = b"MZ 0.2.0 " * 300, b"MZ 0.3.0 " * 400


@scenario(FEATURE, "A bug in mom's app is fixed from Berlin")
def test_fixed_from_berlin():
    pass


@scenario(FEATURE, "An update never interrupts her")
def test_never_interrupts():
    pass


@scenario(FEATURE, "Jure sees that mom's laptop is fine")
def test_jure_sees():
    pass


class FakeResponse(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *a):
        self.close()


@pytest.fixture
def ctx(tmp_path, monkeypatch):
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
    app = tmp_path / "app"
    app.mkdir()
    (app / "MamaUploader.exe").write_bytes(OLD)
    procs = []
    c = {"data": data, "con": con, "token": token, "url": f"http://127.0.0.1:{port}", "app": app, "idle": True,
         "lock": threading.Lock(), "procs": procs, "starts": True, "launched": []}
    monkeypatch.setattr(update, "START_TIMEOUT_S", 2)
    yield c
    for p in procs:
        if p.poll() is None:
            p.kill()
    server.should_exit = True
    t.join(5)


def updater(c):
    def launch(args):
        c["launched"].append(args)
        if c["starts"]:
            Path(args[args.index("--after-update") + 1]).write_text("0.3.0")
            p = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(30)"])
        else:
            p = subprocess.Popen([sys.executable, "-c", "raise SystemExit(3)"])
        c["procs"].append(p)
        return p
    return update.Updater(c["url"], c["token"], c["app"], c["app"] / "videos", lambda: c["idle"], c["lock"],
                          current="0.2.0", frozen=True, launch=launch, timeout=5)


@given("Jure pushed the tag client-v0.3.0 and GitHub built MamaUploader.exe for that release")
def release(ctx):
    sha = hashlib.sha256(NEW).hexdigest()
    rel = [{"tag_name": "client-v0.3.0", "draft": False, "assets": [
        {"name": "MamaUploader.exe", "browser_download_url": "https://dl/exe"},
        {"name": "MamaUploader.exe.sha256", "browser_download_url": "https://dl/sha"}]}]
    files = {"https://dl/exe": NEW, "https://dl/sha": f"{sha}  MamaUploader.exe".encode()}

    def opener(url, token=None, timeout=60):
        return FakeResponse(json.dumps(rel).encode() if "api.github.com" in url else files[url])
    ctx["opener"] = opener


@when("the server's daily maintenance has run mamactl client sync")
def sync(ctx):
    assert clients.sync(ctx["data"], opener=ctx["opener"])["version"] == "0.3.0"


@when("mom's app is idle, with no window open and nothing being sent")
def idle(ctx):
    ctx["idle"] = True


@then("within the hour the app downloads the new version over Tailscale and checks its hash")
def downloads(ctx):
    u = updater(ctx)
    info = u.latest()
    assert info["version"] == "0.3.0" and u.wanted(info)
    assert hashlib.sha256(u.download(info).read_bytes()).hexdigest() == info["sha256"]
    ctx["u"] = u


@then("it restarts as the new version, without anyone at her laptop")
def restarts(ctx):
    assert ctx["u"].tick() is True
    assert (ctx["app"] / "MamaUploader.exe").read_bytes() == NEW


@then("if the new version does not start, the previous version runs instead and the report says so")
def falls_back(ctx, tmp_path):
    # a second laptop with the old version, where the new exe does not start
    app2 = tmp_path / "app2"
    app2.mkdir()
    (app2 / "MamaUploader.exe").write_bytes(OLD)
    ctx["app"], ctx["starts"] = app2, False
    u = updater(ctx)
    assert u.tick() is False
    assert (app2 / "MamaUploader.exe").read_bytes() == OLD
    u.report()
    assert "did not start" in clients.devices(ctx["con"])[0]["update"]


@given("mom is choosing what to send or her clips are being sent")
def busy(ctx, tmp_path):
    clients.publish(ctx["data"], _exe(tmp_path, NEW), "0.3.0")
    ctx["idle"] = False


@when("a new version is available")
def available(ctx):
    ctx["u"] = updater(ctx)
    assert ctx["u"].wanted(ctx["u"].latest())


@then("the app waits until it is idle again before it restarts")
def waits(ctx):
    assert ctx["u"].tick() is False and not ctx["launched"]
    ctx["lock"].acquire()                      # idle window, but a waiting package is being sent
    ctx["idle"] = True
    assert ctx["u"].tick() is False and not ctx["launched"]
    ctx["lock"].release()
    assert ctx["u"].tick() is True and ctx["launched"]


@given("mom's app reports to the server at start and every hour")
def reports(ctx):
    assert updater(ctx).report()


@then("mamactl devices shows its version, pending packages and free disk space")
def devices_show(ctx, monkeypatch, capsys):
    import mamactl
    monkeypatch.setenv("DATA_DIR", str(ctx["data"]))
    mamactl.main(["devices"])
    out = capsys.readouterr().out
    assert "mama-laptop" in out and "verzija 0.2.0" in out and "čeka 0" in out and "slobodno" in out


@then("when her laptop has not reported for 7 days Jure gets a Telegram notice")
def silent_notice(ctx, monkeypatch, capsys):
    import mamactl
    from pipeline import notify
    old = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=8)).isoformat(timespec="seconds")
    ctx["con"].execute("UPDATE devices SET last_report_at=? WHERE name='mama-laptop'", (old,))
    ctx["con"].commit()
    sent = []
    monkeypatch.setattr(notify, "telegram", lambda env, text: sent.append(text) or True)
    monkeypatch.setattr(clients, "sync", lambda *a, **k: None)
    monkeypatch.setenv("DATA_DIR", str(ctx["data"]))
    mamactl.main(["maintenance", "--apply"])
    assert sent and "mama-laptop" in sent[0] and "8 dana" in sent[0]


def _exe(tmp_path, content):
    p = tmp_path / "build" / "MamaUploader.exe"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(content)
    return p
