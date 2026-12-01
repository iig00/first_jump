from .adapter import Key


class Keyboard:
    def __init__(self, pyxel) -> None:
        self._is_pressed = pyxel.btn
        self._key_codes = {key: getattr(pyxel, f"KEY_{key.name}") for key in Key}

    def read(self) -> frozenset[Key]:
        return frozenset(key for key, code in self._key_codes.items() if self._is_pressed(code))
