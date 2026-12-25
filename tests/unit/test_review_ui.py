"""Jure's review page, clicked in a real browser: every button is about the video he is looking at (tests/ui/pregled.js).
Skipped where Node, puppeteer-core or a Chrome is missing, like test_client_ui.py."""
import json
import os
import shutil
import socket
import subprocess
import sys
import threading
import time
from pathlib import Path

import pytest

from test_client_ui import CHROME, PUPPETEER, ROOT

sys.path.insert(0, str(ROOT / "server"))
from pipeline import db, gate, notify, review, versions  # noqa: E402


def job(data: Path, con, name: str) -> None:
    j = data / "jobs" / name
    (j / "package").mkdir(parents=True), (j / "work").mkdir()
    (j / "package" / "manifest.json").write_text(json.dumps({"package_id": name, "device": "mama-laptop", "kind": "single", "clips": [], "scripts": []}))
    (j / "src.mp4").write_bytes(b"s"), (j / "decision.json").write_text("{}")
    (j / "work" / "plan.json").write_text(json.dumps({"duration": 20.0, "segments": []}))
    (j / "work" / "captions.json").write_text(json.dumps([{"w": "Pijte", "s": 0.5, "e": 1.0}]))
    con.execute("INSERT INTO packages(id, device, manifest_json) VALUES(?, 'mama-laptop', '{}')", (name,))
    con.execute("INSERT INTO jobs(id, package_id, state, mode, created_at) VALUES(?, ?, 'held', 'shadow', ?)", (name, name, db.now()))
    con.commit()
    for k, title in enumerate(("PRVI", "DRUGI")):
        (j / "config.json").write_text(json.dumps({"title": title})), (j / "out.mp4").write_bytes(b"video %d" % k)
        if not k:
            versions.save(j, "prva montaža"), versions.release(j)
    db.set_state(con, name, "held", hold_reason="titl preko lica")


@pytest.mark.skipif(not (shutil.which("node") and CHROME and PUPPETEER.exists()), reason="no node, chrome or puppeteer-core")
def test_every_button_is_about_the_video_he_is_looking_at(tmp_path, monkeypatch):
    import uvicorn
    from inbox.app import create_app
    con = db.connect(tmp_path)
    job(tmp_path, con, "STAY"), job(tmp_path, con, "SEND")
    monkeypatch.setattr(gate, "send_message", lambda env, subject, body, to, attachment=None: to)
    monkeypatch.setattr(notify, "telegram", lambda env, text: True)
    monkeypatch.setenv("MAIL_MOM", "mama@example.com")
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    server = uvicorn.Server(uvicorn.Config(create_app(tmp_path, "shadow"), host="127.0.0.1", port=port, log_level="warning"))
    threading.Thread(target=server.run, daemon=True).start()
    while not server.started:
        time.sleep(0.05)
    r = subprocess.run(["node", str(ROOT / "tests/ui/pregled.js"), f"http://127.0.0.1:{port}", review.new_code(con, 60, one_time=False)],
                       capture_output=True, text=True, timeout=120, env={**os.environ, "CHROME": CHROME})
    server.should_exit = True
    assert r.returncode == 0, r.stdout + r.stderr
    t = json.loads(r.stdout.strip().splitlines()[-1])
    assert t["stopped"] == ["v1 *zadržan", "Dobar je, pošalji mami", "Napravi novu verziju (ne)", "zadržan: titl preko lica"]
    assert "/v/0/video?" in t["src"], "another address for every stopped one"
    assert t["good"][:2] == ["*v1 zadržan", "Ostavi v1"] and t["typed"][2] == "Napravi v2 (1 ispravak)"
    assert t["stayed"][:3] == ["Gotovo. Mami ostaje v1.", "*v1", ""] and t["stayed"][4] == "gotov"
    assert t["sent"][:3] == ["Gotovo. Mama ga vidi u programu, prozor joj se otvori za minutu.", "v1 *v2", ""] and t["sent"][4] == "gotov"
    assert t["older"][:2] == ["*v1 v2", ""]
    assert t["asked"][0].startswith("Hermes radi v3. Dobit ćeš mail") and t["asked"][4] == "Hermes radi ispravke…"
