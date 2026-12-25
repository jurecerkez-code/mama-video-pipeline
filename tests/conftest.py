"""Tests run next to the Hermes runtime, which puts its own site-packages first on PYTHONPATH and
shadows the server venv (broken rpds, PIL). Drop those entries before any test imports the server.
"""
import atexit
import os
import shutil
import socket
import sys
import tempfile
from pathlib import Path

sys.path[:] = [p for p in sys.path if not ("hermes" in p.lower() and "site-packages" in p.lower())]

# The night update runs these tests on the real server, as root, next to the real settings. A test must never read them: a job
# that fails in a test would send Jure a real message, or a real mail. A test that needs settings writes its own.
os.environ["MAMA_ENV"] = str(Path(tempfile.gettempdir()) / "no-settings-in-tests.env")
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "server"))
from pipeline import config as _config  # noqa: E402

for _key in (*_config.KEYS, "HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY", "http_proxy", "https_proxy", "all_proxy"):
    os.environ.pop(_key, None)

# Nor the real data folder: without this, /data. On 25 Dec 2026 `mamactl mode shadow` had left its one word in /data/mode, two tests
# read it, and the update that was right was taken back, that night and every night after.
os.environ["DATA_DIR"] = tempfile.mkdtemp(prefix="mama-tests-")
atexit.register(shutil.rmtree, os.environ["DATA_DIR"], ignore_errors=True)

# Nor the model that listens for the exact times of her words: with it a made up transcript would be laid over a made up sound.
os.environ["MAMA_ALIGN_MODEL"] = str(Path(tempfile.gettempdir()) / "no-model-in-tests")

# And none of them talks to the world: one of these tests used to ask the real model whether a made up title is good Croatian,
# and its opinion could have stopped an update.
_lookup = socket.getaddrinfo


def _only_here(host, *a, **k):
    if host not in (None, "", "localhost", "127.0.0.1", "0.0.0.0", "::1", b"localhost", b"127.0.0.1"):
        raise OSError(f"a test wanted to reach {host}")
    return _lookup(host, *a, **k)


socket.getaddrinfo = _only_here


def pytest_configure(config):
    """pytest-bdd turns feature tags (@client, @block-3.4) into marks; register them so pytest does not warn."""
    from pathlib import Path

    tags = set()
    for feature in (Path(__file__).resolve().parents[1] / "features").glob("*.feature"):
        for line in feature.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line.startswith("@"):
                tags.update(tok[1:] for tok in line.split() if tok.startswith("@") and len(tok) > 1)
    for tag in sorted(tags):
        config.addinivalue_line("markers", f"{tag}: tag from features/*.feature")
