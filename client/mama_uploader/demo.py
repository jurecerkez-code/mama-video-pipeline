"""Demo mode: fake camera clips and a simulated send, so the window can be tried without a camera or a server.

Real detection, copy, upload and wipe replace this in Block 5.1; the window does not change.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import time
from typing import Callable

from .greeting import of_clips

# Four takes of a series recorded one afternoon, as the Pocket 3 names them (FACTS D5, confirmed in Block 5.3)
_TAKES = [("14:32", 130), ("14:41", 108), ("14:50", 151), ("15:02", 115),
          ("15:10", 64), ("15:14", 97), ("15:21", 72), ("15:27", 0)]


def fake_clips(count: int = 8, day: dt.date | None = None) -> list[dict]:
    day = day or dt.date.today()
    clips = []
    for i, (hm, secs) in enumerate(_TAKES[:count], start=1):
        h, m = map(int, hm.split(":"))
        t = dt.datetime(day.year, day.month, day.day, h, m)
        name = f"DJI_{t:%Y%m%d%H%M}00_{i:04d}_D.MP4"
        secs = secs or 88
        clips.append({
            "name": name,
            "size": secs * 2_500_000,
            "sha256": hashlib.sha256(name.encode()).hexdigest(),
            "recorded_at": t.isoformat(timespec="seconds"),
            "duration_s": secs,
            "time": hm,
        })
    return clips


def simulate_send(clips: list[dict], on_progress: Callable[[dict], None], seconds: float = 14.0) -> None:
    """Calls on_progress with {percent, status, eta_min} about 10 times a second, ends at 100."""
    n = len(clips)
    steps = int(seconds * 10)
    for k in range(steps + 1):
        pct = round(100 * k / steps)
        if pct < 12:
            status = "Kopiram snimke na laptop"
        elif pct < 94:
            i = min(n, 1 + int((pct - 12) / (82 / n)))
            status = f"Šaljem {i}. {of_clips(n)}"
        else:
            status = "Provjeravam da je sve stiglo"
        left = seconds * (1 - k / steps) / 60 * 30  # demo pretends to be 30 times slower
        on_progress({"percent": pct, "status": status, "eta_min": max(1, round(left)) if pct < 94 else 0})
        time.sleep(0.1)
