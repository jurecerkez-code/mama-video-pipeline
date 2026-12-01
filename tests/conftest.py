"""Tests run next to the Hermes runtime, which puts its own site-packages first on PYTHONPATH and
shadows the server venv (broken rpds, PIL). Drop those entries before any test imports the server.
"""
import sys

sys.path[:] = [p for p in sys.path if not ("hermes" in p.lower() and "site-packages" in p.lower())]
