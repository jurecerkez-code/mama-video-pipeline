"""Windows does not go to sleep while clips are on their way (features/03_send.feature "The laptop stays awake while sending").
The screen may go dark; closing the lid still sends the laptop to sleep, which is why the screen says not to close it."""
from __future__ import annotations

import contextlib
import sys

ES_CONTINUOUS, ES_SYSTEM_REQUIRED = 0x80000000, 0x00000001


@contextlib.contextmanager
def while_sending():
    """The request belongs to this thread and ends with it, so a crash never leaves her laptop awake for good."""
    if sys.platform != "win32":
        yield
        return
    import ctypes
    ask = ctypes.windll.kernel32.SetThreadExecutionState
    ask(ctypes.c_uint(ES_CONTINUOUS | ES_SYSTEM_REQUIRED))
    try:
        yield
    finally:
        ask(ctypes.c_uint(ES_CONTINUOUS))
