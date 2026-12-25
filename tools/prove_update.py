"""Windows proof of the installation (Block 6.3) and of the remote update (Block 5.4): the line that `mamactl device add` prints
installs the app, and the app then replaces itself with a newer one, by itself.

    python tools/prove_update.py client/dist/MamaUploader.exe

Runs in the client workflow with the exe just built. A second exe is built from the same code with a higher number, a real
inbox is started, and Windows PowerShell gets the same short line Jure types on mom's laptop; only the download from GitHub is
replaced by the exe just built (it lies where the installer looks first). Then the higher one is published the way `mamactl client
publish` does it. The proof is what a person would look at: three times [OK] from the installer, then the exe in the folder is
the new one, the server got a report from the new number, and exactly one app runs with its page."""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "server"))
PORT, LIMIT_S = 8799, 420


def build_newer(work: Path) -> tuple[Path, str]:
    src = work / "client"
    shutil.copytree(ROOT / "client", src, ignore=shutil.ignore_patterns("dist", "build", "*.exe", "__pycache__"))
    init = src / "mama_uploader" / "__init__.py"
    text = init.read_text(encoding="utf-8")
    a, b, c = re.search(r'__version__ = "(\d+)\.(\d+)\.(\d+)"', text).groups()
    newer = f"{a}.{b}.{int(c) + 1}"
    init.write_text(re.sub(r'__version__ = ".+"', f'__version__ = "{newer}"', text), encoding="utf-8")
    subprocess.run([sys.executable, "-m", "PyInstaller", "--noconfirm", "--onefile", "--windowed", "--name", "MamaUploader",
                    "--add-data", f"ui{os.pathsep}ui", "--paths", ".", "run_uploader.py"], cwd=src, check=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return src / "dist" / "MamaUploader.exe", newer


def main(exe: Path) -> int:
    import uvicorn
    from inbox.app import create_app
    from pipeline import clients, db

    work = Path(tempfile.mkdtemp(prefix="prove-update-"))
    newer_exe, newer = build_newer(work)
    data = work / "data"
    con = db.connect(data)
    os.environ["REVIEW_BASE_URL"] = f"http://127.0.0.1:{PORT}"
    server = uvicorn.Server(uvicorn.Config(create_app(data), host="127.0.0.1", port=PORT, log_level="warning"))
    threading.Thread(target=server.run, daemon=True).start()

    home = Path(os.environ["LOCALAPPDATA"]) / "MamaUploader"
    for old in ("update_state.json", "mama_uploader.log", "client.toml", "MamaUploader.exe"):
        (home / old).unlink(missing_ok=True)
    time.sleep(3)
    ps = lambda line: subprocess.run(["powershell", "-NoProfile", "-Command", line], capture_output=True).stdout.decode("utf-8", "replace")
    print(wrong := ps(f"irm http://127.0.0.1:{PORT}/novi/000000 | iex"))
    code = clients.invite(con, "mama-laptop")
    beside = Path(tempfile.gettempdir()) / "MamaUploader.exe"       # install.ps1 runs from the same folder
    shutil.copyfile(exe, beside)
    print(said := ps(f"irm http://127.0.0.1:{PORT}/novi/{code} | iex"))
    beside.unlink(missing_ok=True)
    if "mamactl device add" not in wrong or said.count("[OK]") != 3 or "[!!]" in said:
        print("FAIL: the line did not install the app")
        return 1
    subprocess.run(["taskkill", "/F", "/IM", "MamaUploader.exe"], capture_output=True)
    time.sleep(3)
    clients.publish(data, newer_exe, newer, source="prove_update")
    before = set(Path(tempfile.gettempdir()).glob("_MEI*"))
    subprocess.Popen([str(home / "MamaUploader.exe"), "--background"], cwd=home)       # as Windows starts it

    want, seen, t0 = clients.sha256_file(newer_exe), [], time.monotonic()
    while time.monotonic() - t0 < LIMIT_S:
        time.sleep(5)
        v = next((d.get("client_version") for d in clients.devices(con) if d["name"] == "mama-laptop"), None)
        if v and v not in seen:
            seen.append(v)
            print(f"{time.monotonic() - t0:5.0f} s  the server hears from version {v}", flush=True)
        if v == newer:
            break
    time.sleep(3)
    running = subprocess.run(["tasklist", "/FI", "IMAGENAME eq MamaUploader.exe", "/FO", "CSV", "/NH"], capture_output=True, text=True).stdout
    # a one file exe is two processes: the unpacker and the app
    count = running.count("MamaUploader.exe")
    # the new version needs its own unpacked folder with the window's page in it: until 24 Dec it ran on the old one, which
    # goes away with the old version, and mom would have looked at an empty window
    page = any((p / "ui" / "index.html").is_file() for p in set(Path(tempfile.gettempdir()).glob("_MEI*")) - before)
    ok = seen[-1:] == [newer] and clients.sha256_file(home / "MamaUploader.exe") == want and count == 2 and page
    print((home / "mama_uploader.log").read_text(encoding="utf-8", errors="replace")[-3000:])
    print(json.dumps({"heard": seen, "newer": newer, "exe_is_new": clients.sha256_file(home / "MamaUploader.exe") == want, "processes": count, "page": page}))
    subprocess.run(["taskkill", "/F", "/IM", "MamaUploader.exe"], capture_output=True)
    print("PASS: installed with one line, and it updated itself" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main(Path(sys.argv[1]).resolve()))
