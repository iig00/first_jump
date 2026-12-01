"""Replay existing route inputs through Pyxel, optionally in a real window."""

from argparse import ArgumentParser
from pathlib import Path
from runpy import run_path

import pyxel

from first_jump.app import open_window
from first_jump.controls.adapter import Key
from first_jump.controls.gamepad import XInput
from first_jump.display.render import Ink, PALETTE
from first_jump.gameplay.model import Phase
from first_jump.gameplay.stage import FPS
from first_jump.geometry import HEIGHT, WIDTH
from first_jump.window.native import WINDOW_HEIGHT, WINDOW_WIDTH


ROOT = Path(__file__).resolve().parents[1]
RuntimeProbe = run_path(str(ROOT / "tests/runtime_probe.py"))["RuntimeProbe"]
TO_P09 = run_path(str(ROOT / "tests/test_stage_routes.py"))["TO_P09"]
LEFT, RIGHT, SPACE, RESET = pyxel.KEY_LEFT, pyxel.KEY_RIGHT, pyxel.KEY_SPACE, pyxel.KEY_R
REPLAY_KEYS = (LEFT, RIGHT, SPACE, RESET)


class HeadlessWindow:
    def client_size(self):
        return WINDOW_WIDTH, WINDOW_HEIGHT

    def take_click(self):
        return None


def replay(app):
    def step(*keys):
        for key in REPLAY_KEYS:
            pressed = key in keys
            if pyxel.btn(key) != pressed:
                pyxel.set_btn(key, pressed)
        app.update()
        app.draw()
        pyxel.flip()

    def wait(frames, platform):
        for _ in range(frames):
            step()
            assert app.game.state.phase is Phase.PLAYING
            assert app.game.state.player.ground_id == platform

    def jump(destination, direction=None, held_frames=0):
        for frame in range(45):
            keys = (direction,) if frame < held_frames else ()
            if frame == 0:
                step(SPACE, *keys)
            else:
                step(*keys)
            state = app.game.state
            assert state.phase in (Phase.PLAYING, Phase.CLEAR), (destination, state.phase)
            if state.player.ground_id is not None:
                assert frame > 0 and state.player.ground_id == destination, (
                    destination, state.player.ground_id, frame
                )
                return
        raise AssertionError(f"Did not reach {destination}")

    def reach(platform, *, safe_waits):
        for destination, _, direction, held_frames in TO_P09:
            if safe_waits and destination == "P07":
                wait(112, "P06")
            if safe_waits and destination == "P09":
                wait(133, "P08")
            key = LEFT if direction.left else RIGHT if direction.right else None
            jump(destination, key, held_frames)
            if destination == platform:
                return

    def snapshot(name):
        build = ROOT / "build"
        build.mkdir(exist_ok=True)
        pyxel.screen.save(str(build / f"windows_replay_{name}.png"), 1)

    def key_label_visible():
        return any(pyxel.pget(x, y) == Ink.WHITE for x in range(438, 458) for y in range(30, 36))

    def await_hit(direction, *, jump_first):
        if jump_first:
            step(direction, SPACE)
        for _ in range(45):
            if app.game.state.phase is Phase.HIT:
                return
            step(direction)
        assert app.game.state.phase is Phase.HIT

    def verify_restart(platform):
        state = app.game.state
        assert state.phase is Phase.HIT
        x, y = round(state.player.x), round(state.player.y)
        assert pyxel.pget(x - 2, y - 2) == Ink.ORANGE
        snapshot(f"hit_{platform.lower()}")
        for _ in range(29):
            step(SPACE)
            assert app.game.state.phase is Phase.HIT
        step(SPACE)
        assert app.game.state.phase is Phase.PLAYING and app.game.state.player.ground_id == "P01"
        step(SPACE)
        assert app.game.state.player.ground_id == "P01"
        step()
        step(SPACE)
        assert app.game.state.player.ground_id is None
        print(f"PASS: {platform} HIT frame, 30-update restart, held SPACE ignored until re-pressed", flush=True)

    step()
    start_x = app.game.state.player.x
    for _ in range(22):
        step(RIGHT)
        assert app.raw.keys == frozenset({Key.RIGHT})
    assert app.game.state.player.x > start_x
    assert key_label_visible()
    snapshot("keys")
    step()
    assert not app.raw.keys and not key_label_visible()
    print("PASS: RIGHT held for 22 updates, displayed by RuntimeProbe, then released", flush=True)

    step(RESET)
    reach("P09", safe_waits=True)
    jump("P10", RIGHT, 10)
    wait(111, "P10")
    jump("P11", RIGHT, 17)
    jump("P12", RIGHT, 13)
    assert app.game.state.phase is Phase.CLEAR and pyxel.pget(282, 145) == Ink.WHITE
    snapshot("standard_clear")
    print("PASS: standard route, CLEAR in the Pyxel framebuffer", flush=True)

    step(RESET)
    reach("P09", safe_waits=True)
    jump("P16", RIGHT, 29)
    jump("P12")
    assert app.game.state.phase is Phase.CLEAR and pyxel.pget(282, 145) == Ink.WHITE
    snapshot("p16_clear")
    print("PASS: P16 route, CLEAR in the Pyxel framebuffer", flush=True)

    step(RESET)
    reach("P06", safe_waits=False)
    wait(25, "P06")
    await_hit(LEFT, jump_first=True)
    verify_restart("P06")

    step(RESET)
    reach("P08", safe_waits=True)
    wait(36, "P08")
    await_hit(RIGHT, jump_first=True)
    verify_restart("P08")

    step(RESET)
    reach("P09", safe_waits=True)
    jump("P10", RIGHT, 10)
    await_hit(RIGHT, jump_first=False)
    verify_restart("P10")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--window", action="store_true", help="open the native game window")
    arguments = parser.parse_args()
    if arguments.window:
        print("Mode: Windows window, Pyxel replay input", flush=True)
        window = open_window(pyxel)
        try:
            replay(RuntimeProbe(pyxel, window, XInput()))
        finally:
            window.close()
    else:
        print("Mode: headless Pyxel, no Windows window", flush=True)
        pyxel.init(WIDTH, HEIGHT, fps=FPS, capture_sec=0, headless=True)
        for index, color in enumerate(PALETTE):
            pyxel.colors[index] = color
        replay(RuntimeProbe(pyxel, HeadlessWindow(), XInput()))
