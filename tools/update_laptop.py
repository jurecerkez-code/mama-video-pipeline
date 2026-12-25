#!/usr/bin/env python3
"""Everything the build machine needs after a merge, in one go (tools/update_laptop.cmd starts it): the editor's
packages, the text reader (E21), the graphics (E22), the model that hears when she says each word (E43) and the skill in
Hermes' profile. Safe to run again."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "server"))
from pipeline import stages  # noqa: E402

PY = stages.editor_python()
EDITOR = ROOT / "server" / "editor"
STEPS = [
    ("paketi editora", [PY, "-m", "pip", "install", "-q", "-r", str(EDITOR / "requirements.txt")]),
    ("čitač teksta za zrcalnu sliku", [PY, "-m", "pip", "install", "-q", "--no-deps", "-r", str(EDITOR / "requirements-nodeps.txt")]),
    ("grafike", [PY, str(ROOT / "server" / "graphics" / "gfx.py"), "install"]),
    ("titlovi točno na glasu (prvi put skida 1,3 GB)", [PY, str(EDITOR / "word_times.py"), "fetch"]),
    ("Hermesov skill", [sys.executable, str(ROOT / "tools" / "profile.py")]),
]


def main(run=subprocess.run) -> int:
    bad = []
    for name, cmd in STEPS:
        print(f"\n== {name}", flush=True)
        try:
            ok = run(cmd, cwd=ROOT).returncode == 0
        except OSError as exc:
            print(exc)
            ok = False
        if not ok:
            bad.append(name)
    print(f"\nNIJE USPJELO: {', '.join(bad)}. Ponovi dvoklik, a ako opet ne uspije, pokaži ovaj prozor agentu.\nNovi server možeš postaviti i bez toga: "
          "tools\\novi_server.cmd." if bad else "\nSve je spremno, na ovom laptopu je zadnja verzija.\n"
          "Ako na njemu još radi probni server, uzet će je kad sljedeći put upališ laptop.")
    return 1 if bad else 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
