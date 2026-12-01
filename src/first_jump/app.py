from .controls.adapter import InputAdapter, RawInput
from .controls.gamepad import XInput
from .controls.keyboard import Keyboard
from .display.render import PALETTE, RETRY_BUTTON, Renderer
from .gameplay.game import Game
from .gameplay.stage import ENEMIES, FPS
from .geometry import HEIGHT, WIDTH
from .window.native import WindowsWindow, enable_dpi_awareness

TITLE = "First Jump"


class Application:
    def __init__(self, pyxel, window: WindowsWindow, gamepad: XInput) -> None:
        self.pyxel = pyxel
        self.window = window
        self.gamepad = gamepad
        self.game = Game(enemies=ENEMIES)
        self.input = InputAdapter()
        self.renderer = Renderer(pyxel)
        self.keyboard = Keyboard(pyxel)

    def read_input(self) -> RawInput:
        return self.input.read(self.keyboard.read, self.gamepad.read, self.window.take_click)

    def update(self) -> None:
        raw = self.read_input()
        frame = self.input.update(raw)
        reset = self.game.update(frame, retry_clicked=RETRY_BUTTON.contains(frame.click))
        if reset:
            self.input.sync(raw)

    def draw(self) -> None:
        self.renderer.draw(self.game.state, self.game.platforms, self.input.device)


def open_window(pyxel) -> WindowsWindow:
    enable_dpi_awareness()
    pyxel.init(
        WIDTH, HEIGHT, title=TITLE, fps=FPS, quit_key=pyxel.KEY_NONE,
        display_scale=1, capture_sec=0,
    )
    pyxel.fullscreen(False)
    pyxel.integer_scale(False)
    pyxel.mouse(True)
    for index, color in enumerate(PALETTE):
        pyxel.colors[index] = color
    return WindowsWindow(TITLE)


def run() -> None:
    import pyxel

    window = open_window(pyxel)
    try:
        app = Application(pyxel, window, XInput())
        pyxel.run(app.update, app.draw)
    finally:
        window.close()
