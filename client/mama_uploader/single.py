"""Only one watching app at a time (it starts with Windows and may also be started by hand)."""
from __future__ import annotations

import sys

_handle = None
ERROR_ALREADY_EXISTS = 183


def first_instance(name: str = "Local\\MamaUploaderWatch") -> bool:
    """True for the first process; a Windows named mutex lives as long as the process. Elsewhere always True."""
    global _handle
    if sys.platform != "win32":
        return True
    import ctypes

    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.CreateMutexW.restype = ctypes.c_void_p
    _handle = kernel32.CreateMutexW(None, False, name)
    return ctypes.get_last_error() != ERROR_ALREADY_EXISTS
