"""Send a folder of clips to the inbox without the window (Block 4.1).

    python client/dev_upload.py <folder> --server http://100.76.7.102:8787 --token <token> [--kind single]

Uses exactly the upload code mom's app uses, so a drop in the middle is handled the same way.
"""
from __future__ import annotations

import argparse
import datetime as dt
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from mama_uploader import package, upload  # noqa: E402

VIDEO_EXT = {".mp4", ".mov", ".m4v"}


def clips_in(folder: Path) -> list[dict]:
    out = []
    for p in sorted(folder.iterdir()):
        if p.is_file() and p.suffix.lower() in VIDEO_EXT:
            out.append({"name": p.name, "size": p.stat().st_size, "sha256": package.sha256_file(p),
                        "recorded_at": dt.datetime.fromtimestamp(p.stat().st_mtime).isoformat(timespec="seconds"),
                        "path": str(p)})
    if not out:
        raise SystemExit(f"no clips in {folder}")
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("folder")
    ap.add_argument("--server", default="http://127.0.0.1:8787")
    ap.add_argument("--token", required=True)
    ap.add_argument("--kind", default="single", choices=["single", "series", "recipe"])
    ap.add_argument("--script", default="")
    ap.add_argument("--device", default=package.device_name())
    a = ap.parse_args()

    clips = clips_in(Path(a.folder))
    manifest = package.build_manifest({"kind": a.kind, "scripts": [a.script]},
                                      [{k: c[k] for k in ("name", "size", "sha256", "recorded_at")} for c in clips],
                                      a.device, "dev")
    up = upload.Uploader(a.server, a.token, on_wait=lambda s: print(f"connection dropped, waiting {s} s", flush=True))
    if not up.health():
        raise SystemExit(f"no inbox at {a.server}")
    total = sum(c["size"] for c in clips)
    done = {"n": 0}

    def progress(n: int) -> None:
        done["n"] += n
        print(f"\r{done['n'] / 1e6:7.1f} / {total / 1e6:.1f} MB", end="", flush=True)

    receipt = up.send(manifest, {c["name"]: Path(c["path"]) for c in clips}, progress)
    print(f"\nok: package {manifest['package_id']}  receipt {receipt.get('package_id')}  {len(clips)} clip(s)")


if __name__ == "__main__":
    main()
