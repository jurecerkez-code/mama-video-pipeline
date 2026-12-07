"""Tests run next to the Hermes runtime, which puts its own site-packages first on PYTHONPATH and
shadows the server venv (broken rpds, PIL). Drop those entries before any test imports the server.
"""
import sys

sys.path[:] = [p for p in sys.path if not ("hermes" in p.lower() and "site-packages" in p.lower())]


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
