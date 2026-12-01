"""Read a clip's length from its MP4 header (the mvhd box), without ffmpeg on mom's laptop.

Only box headers are read: the file is seeked through, so a 4 GB clip costs a few small reads.
"""
from __future__ import annotations

import struct
from pathlib import Path

_CONTAINERS = {b"moov"}


def _boxes(f, start: int, end: int):
    pos = start
    while pos + 8 <= end:
        f.seek(pos)
        head = f.read(8)
        if len(head) < 8:
            return
        size, kind = struct.unpack(">I4s", head)
        hdr = 8
        if size == 1:
            size = struct.unpack(">Q", f.read(8))[0]
            hdr = 16
        elif size == 0:
            size = end - pos
        if size < hdr:
            return
        yield kind, pos + hdr, pos + size
        pos += size


def duration_seconds(path: str | Path) -> float | None:
    """Seconds as stored in moov/mvhd, or None when the file has no readable header."""
    p = Path(path)
    try:
        end = p.stat().st_size
        with open(p, "rb") as f:
            for kind, body, stop in _boxes(f, 0, end):
                if kind != b"moov":
                    continue
                for k2, b2, _ in _boxes(f, body, stop):
                    if k2 != b"mvhd":
                        continue
                    f.seek(b2)
                    version = f.read(1)[0]
                    f.read(3)  # flags
                    if version == 1:
                        f.read(16)  # creation and modification time, 64 bit
                        timescale, dur = struct.unpack(">IQ", f.read(12))
                    else:
                        f.read(8)
                        timescale, dur = struct.unpack(">II", f.read(8))
                    return dur / timescale if timescale else None
    except (OSError, struct.error, IndexError):
        return None
    return None
