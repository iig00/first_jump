from dataclasses import replace

from ..contracts import InputFrame
from ..geometry import HEIGHT
from .collision import (
    PlayerMotion,
    enters_enemy_on_landing,
    first_enemy_contact,
    first_landing,
    horizontal_overlap,
    horizontal_position,
    overlaps,
    player_motion,
    rose_clear_of,
    vertical_position,
)
from .enemy import advance_enemy, enemy_during, enemy_velocity, initial_enemy
from .model import Color, EnemySpec, GameState, Phase, Platform, Player, Role
from .stage import (
    FALL_STEPS,
    GRAVITY,
    JUMP_SPEED,
    MOVE_SPEED,
    PLATFORMS,
    PLAYER_HEIGHT,
    PLAYER_WIDTH,
    START_ID,
    START_X,
    START_Y,
    STEP,
)


class Game:
    def __init__(
        self, platforms: tuple[Platform, ...] = PLATFORMS, *, enemies: tuple[EnemySpec, ...] = (),
    ) -> None:
        self.platforms = platforms
        self._platforms_by_id = {platform.id: platform for platform in platforms}
        self._enemy_specs = enemies
        self.reset()

    def reset(self) -> None:
        self.state = GameState(
            Player(START_X, START_Y, ground_id=START_ID),
            enemies=tuple(initial_enemy(spec) for spec in self._enemy_specs),
        )

    def update(self, frame: InputFrame, *, retry_clicked: bool = False) -> bool:
        """Advance a fixed step and report whether the input adapter must resync."""
        state = self.state
        if frame.reset_pressed or (
            state.phase is Phase.CLEAR and (frame.start_pressed or retry_clicked)
        ):
            self.reset()
            return True
        if state.phase is Phase.CLEAR:
            return False
        if state.phase in (Phase.FALLING, Phase.HIT):
            state.fall_steps += 1
            if state.fall_steps == FALL_STEPS:
                self.reset()
                return True
            return False

        player = state.player
        player.vx = MOVE_SPEED * (frame.right - frame.left)
        self._remove_separated_exclusions()
        jumped = player.ground_id is not None and frame.jump_pressed
        if jumped:
            self._jump()
        path = []
        seconds = self._move_on_ground(STEP, path)
        self._remove_separated_exclusions()
        goal = self._move_in_air(seconds, path) if seconds > 0 else None

        enemy_steps = [advance_enemy(enemy, STEP, jumped) for enemy in state.enemies]
        contact = first_enemy_contact(path, [motion for _, motion in enemy_steps])
        # A landing at the end of the step has no ground segment. Use the
        # velocities immediately after landing and any enemy phase change.
        if goal is not None and goal[0] == STEP and contact is None:
            if any(
                enters_enemy_on_landing(player, enemy, enemy_velocity(enemy))
                for enemy, _ in enemy_steps
            ):
                contact = STEP

        if contact is not None and (goal is None or contact <= goal[0] + 1e-12):
            if goal is not None and abs(contact - goal[0]) <= 1e-12:
                stop, state.player = goal
            else:
                motion = next(part for part in reversed(path) if part.start <= contact)
                player.x, player.y = motion.position(contact)
                player.ground_id = motion.ground_id
                player.vx = player.vy = 0.0
                stop = contact
            state.phase = Phase.HIT
        elif goal is not None:
            stop, state.player = goal
            state.phase = Phase.CLEAR
        else:
            stop = STEP
            if player.y >= HEIGHT:
                state.phase = Phase.FALLING

        state.enemies = tuple(
            enemy_during(next(part for part in reversed(motion) if part.start <= stop), stop)
            if stop < STEP else enemy
            for enemy, motion in enemy_steps
        )
        self._remove_separated_exclusions()
        return False

    def _jump(self) -> None:
        state = self.state
        player = state.player
        player.ground_id = None
        player.vy = -JUMP_SPEED
        state.active_color = Color.BLUE if state.active_color is Color.RED else Color.RED
        state.excluded.update(
            platform.id
            for platform in self.platforms
            if platform.color is state.active_color and overlaps(player, platform)
        )

    def _remove_separated_exclusions(self) -> None:
        state = self.state
        state.excluded.intersection_update(
            platform.id
            for platform in self.platforms
            if platform.id in state.excluded and overlaps(state.player, platform)
        )

    def _move_on_ground(self, seconds: float, path: list[PlayerMotion]) -> float:
        player = self.state.player
        if player.ground_id is None:
            return seconds

        ground = self._platforms_by_id[player.ground_id]
        target_x = horizontal_position(player, seconds)
        if horizontal_overlap(target_x, ground):
            path.extend(player_motion(player, STEP - seconds, seconds))
            player.x = target_x
            return 0.0

        # The exact edge is unsupported. Apply gravity only after reaching it.
        edge = ground.right if player.vx > 0 else ground.x - PLAYER_WIDTH
        time_to_edge = (edge - player.x) / player.vx
        path.extend(player_motion(player, STEP - seconds, time_to_edge))
        player.x = edge
        player.ground_id = None
        return max(0.0, seconds - time_to_edge)

    def _move_in_air(
        self, seconds: float, path: list[PlayerMotion],
    ) -> tuple[float, Player] | None:
        state = self.state
        player = state.player
        landing = first_landing(
            player,
            seconds,
            (platform for platform in self.platforms if platform.is_enabled(state.active_color)),
            state.excluded,
        )
        elapsed = seconds if landing is None else landing[0]
        path.extend(player_motion(player, STEP - seconds, elapsed))
        state.excluded.difference_update(
            platform.id
            for platform in self.platforms
            if platform.id in state.excluded and rose_clear_of(player, platform, elapsed)
        )
        player.x = horizontal_position(player, elapsed)
        if landing is None:
            player.y = vertical_position(player, elapsed)
            player.vy += GRAVITY * elapsed
            return

        ground = landing[1]
        player.y = ground.y - PLAYER_HEIGHT
        player.vy = 0.0
        player.ground_id = ground.id
        goal = None
        if ground.role is Role.GOAL:
            arrival = STEP if elapsed == seconds else STEP - seconds + elapsed
            goal = (arrival, replace(player, vx=0.0))

        # Preserve the remaining horizontal motion on the landing frame.
        # A second landing cannot occur in this remainder: platform heights
        # are integral and the fall from rest in a frame is less than one pixel.
        # Keep the path past a goal landing to distinguish entering an enemy
        # at the landing time from merely touching its edge.
        airborne = self._move_on_ground(seconds - elapsed, path)
        if airborne > 0:
            path.extend(player_motion(player, STEP - airborne, airborne))
            player.x = horizontal_position(player, airborne)
            player.y = vertical_position(player, airborne)
            player.vy = GRAVITY * airborne
        return goal
