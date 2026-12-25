"""One worker at a time on one data folder, on Windows and Linux. The lock belongs to the process: the system
releases it when the process ends, a crash included, so nothing is ever left locked."""
from __future__ import annotations

import os
from pathlib import Path


class WorkerLock:
    def __init__(self, data: Path):
        self.path = data / "worker.lock"
        self.file = None

    def take(self) -> bool:
        """True when this process is now the only worker."""
        self.path.parent.mkdir(parents=True, exist_ok=True)
        f = open(self.path, "a+", encoding="utf-8")
        try:
            if os.name == "nt":
                import msvcrt
                f.seek(0)
                msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            f.close()
            return False
        self.file = f
        return True

    def release(self) -> None:
        if self.file:
            self.file.close()
            self.file = None


def held(data: Path) -> bool:
    """Whether a worker is at work on this folder right now."""
    lock = WorkerLock(data)
    if lock.take():
        lock.release()
        return False
    return True
