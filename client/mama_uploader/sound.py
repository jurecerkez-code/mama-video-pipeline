"""The sound that says "tvoj video je gotov" (decision D24). Played by Windows, not by the page: a page that was
hidden for an hour may not play sound without a click. ui/ready.wav is made by tools/make_ready_sound.py."""
from __future__ import annotations

from pathlib import Path

from .log import log


def play_ready(ui_dir: Path) -> bool:
    wav = Path(ui_dir) / "ready.wav"
    try:
        import winsound
        winsound.PlaySound(str(wav), winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_NODEFAULT)
        return True
    except ImportError:
        return False          # not Windows: the page plays its own
    except RuntimeError as e:  # no sound device; the window still comes up
        log.warning("ready sound: %s", e)
        return False
