import ctypes
from ctypes import wintypes

from .adapter import PadState


class _XInputGamepad(ctypes.Structure):
    _fields_ = [
        ("buttons", wintypes.WORD),
        ("left_trigger", ctypes.c_ubyte),
        ("right_trigger", ctypes.c_ubyte),
        ("left_x", ctypes.c_int16),
        ("left_y", ctypes.c_int16),
        ("right_x", ctypes.c_int16),
        ("right_y", ctypes.c_int16),
    ]


class _XInputState(ctypes.Structure):
    _fields_ = [("packet", wintypes.DWORD), ("gamepad", _XInputGamepad)]


class XInput:
    def __init__(self) -> None:
        # Pyxel exposes pad button values but provides no connection query.
        # XInput distinguishes an idle connected pad from a disconnected one.
        self._library = ctypes.WinDLL("xinput1_4.dll", winmode=0x800)  # System32
        self._get_state = self._library.XInputGetState
        self._get_state.argtypes = [wintypes.DWORD, ctypes.POINTER(_XInputState)]
        self._get_state.restype = wintypes.DWORD

    def read(self) -> PadState | None:
        state = _XInputState()
        for slot in range(4):
            if self._get_state(slot, ctypes.byref(state)) == 0:
                pad = state.gamepad
                return PadState(
                    slot=slot,
                    stick_x=pad.left_x / (32768 if pad.left_x < 0 else 32767),
                    left=bool(pad.buttons & 0x0004),
                    right=bool(pad.buttons & 0x0008),
                    south=bool(pad.buttons & 0x1000),
                    start=bool(pad.buttons & 0x0010),
                )
        return None
