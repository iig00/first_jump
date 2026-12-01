from dataclasses import dataclass
from enum import Enum, auto


class Device(Enum):
    KEYBOARD = auto()
    GAMEPAD = auto()


@dataclass(frozen=True)
class InputFrame:
    left: bool = False
    right: bool = False
    jump_pressed: bool = False
    reset_pressed: bool = False
    start_pressed: bool = False
    click: tuple[float, float] | None = None
