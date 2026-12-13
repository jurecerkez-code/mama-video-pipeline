"""Only one watching app at a time (it starts with Windows and may also be started by hand)."""
from __future__ import annotations

import sys

_handle = None
ERROR_ALREADY_EXISTS = 183


NAME = "Local\\MamaUploaderWatch"


def first_instance(name: str = NAME) -> bool:
    """True for the first process; a Windows named mutex lives as long as the process. Elsewhere always True."""
    global _handle
    if sys.platform != "win32":
        return True
    import ctypes

    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.CreateMutexW.restype = ctypes.c_void_p
    _handle = kernel32.CreateMutexW(None, False, name)
    return ctypes.get_last_error() != ERROR_ALREADY_EXISTS


def release() -> None:
    """Let a new version take the lock (remote update). Elsewhere nothing to do."""
    global _handle
    if sys.platform != "win32" or not _handle:
        _handle = None
        return
    import ctypes

    ctypes.WinDLL("kernel32").CloseHandle(ctypes.c_void_p(_handle))
    _handle = None


def wait_first_instance(seconds: float = 30) -> bool:
    """After a remote update the old process may still hold the lock for a moment: try again for a while."""
    import time

    deadline = time.monotonic() + seconds
    while True:
        if first_instance():
            return True
        release()
        if time.monotonic() > deadline:
            return False
        time.sleep(0.5)
