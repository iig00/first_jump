from collections.abc import Iterable
from dataclasses import dataclass
from math import sqrt

from ..geometry import WIDTH
from .model import Enemy, EnemyMotion, Platform, Player
from .stage import GRAVITY, PLAYER_HEIGHT, PLAYER_WIDTH


def horizontal_overlap(x: float, platform: Platform) -> bool:
    return x < platform.right and x + PLAYER_WIDTH > platform.x


def overlaps(player: Player, platform: Platform) -> bool:
    return (
        horizontal_overlap(player.x, platform)
        and player.y < platform.y + platform.height
        and player.y + PLAYER_HEIGHT > platform.y
    )


def horizontal_position(player: Player, seconds: float) -> float:
    return min(max(player.x + player.vx * seconds, 0.0), WIDTH - PLAYER_WIDTH)


def vertical_position(player: Player, seconds: float) -> float:
    return player.y + player.vy * seconds + GRAVITY * seconds**2 / 2


def _descending_time(player: Player, top: int, seconds: float) -> float | None:
    distance = top - (player.y + PLAYER_HEIGHT)
    discriminant = player.vy**2 + 2 * GRAVITY * distance
    if discriminant <= 0:
        return None
    time = (sqrt(discriminant) - player.vy) / GRAVITY
    # Snap to the end of the interval when the quadratic solution rounds
    # just before or just after it.
    if 0 < time <= seconds + 1e-12:
        return seconds if time >= seconds - 1e-12 else time
    return None


def rose_clear_of(player: Player, platform: Platform, seconds: float) -> bool:
    apex = min(max(-player.vy / GRAVITY, 0.0), seconds)
    return vertical_position(player, apex) + PLAYER_HEIGHT <= platform.y


def first_landing(
    player: Player,
    seconds: float,
    platforms: Iterable[Platform],
    excluded: set[str],
) -> tuple[float, Platform] | None:
    best = None
    for platform in platforms:
        time = _descending_time(player, platform.y, seconds)
        if time is None or not horizontal_overlap(horizontal_position(player, time), platform):
            continue
        # Horizontal motion is monotonic in a step. An overlapping excluded
        # platform can only be reentered by rising clear of it before landing.
        if platform.id in excluded and not rose_clear_of(player, platform, time):
            continue
        if best is None or (time, platform.id) < (best[0], best[1].id):
            best = (time, platform)
    return best


@dataclass(frozen=True)
class PlayerMotion:
    start: float
    end: float
    x: float
    y: float
    vx: float
    vy: float
    gravity: float
    ground_id: str | None

    def position(self, time: float) -> tuple[float, float]:
        elapsed = time - self.start
        return self.x + self.vx * elapsed, self.y + self.vy * elapsed + self.gravity * elapsed**2 / 2


def player_motion(player: Player, start: float, seconds: float) -> Iterable[PlayerMotion]:
    if seconds <= 0:
        return
    gravity = GRAVITY if player.ground_id is None else 0.0
    speed_y = player.vy if player.ground_id is None else 0.0
    end = start + seconds
    wall = WIDTH - PLAYER_WIDTH if player.vx > 0 else 0.0
    until_wall = (wall - player.x) / player.vx if player.vx else seconds
    moving = min(seconds, max(0.0, until_wall))
    if moving > 0:
        yield PlayerMotion(
            start, start + moving, player.x, player.y, player.vx, speed_y, gravity, player.ground_id,
        )
    if moving < seconds:
        yield PlayerMotion(
            start + moving, end, wall, player.y + speed_y * moving + gravity * moving**2 / 2,
            0.0, speed_y + gravity * moving, gravity, player.ground_id,
        )


def first_enemy_contact(
    player_path: list[PlayerMotion], enemy_paths: list[list[EnemyMotion]],
) -> float | None:
    return min(
        (
            time
            for player in player_path
            for path in enemy_paths
            for enemy in path
            if (time := _contact_time(player, enemy)) is not None
        ),
        default=None,
    )


def enters_enemy_on_landing(player: Player, enemy: Enemy, enemy_vx: float) -> bool:
    spec = enemy.spec
    if not -PLAYER_HEIGHT < player.y - spec.y < spec.height:
        return False

    player_vx = player.vx
    if (player.x == 0 and player_vx < 0) or (player.x == WIDTH - PLAYER_WIDTH and player_vx > 0):
        player_vx = 0.0
    dx = player.x - enemy.x
    relative_vx = player_vx - enemy_vx
    return (
        -PLAYER_WIDTH < dx < spec.width
        or (dx == -PLAYER_WIDTH and relative_vx > 0)
        or (dx == spec.width and relative_vx < 0)
    )


def _contact_time(player: PlayerMotion, motion: EnemyMotion) -> float | None:
    start = max(player.start, motion.start)
    duration = min(player.end, motion.end) - start
    if duration <= 0:
        return None

    enemy = motion.enemy
    spec = enemy.spec
    x, y = player.position(start)
    dx = x - (enemy.x + motion.vx * (start - motion.start))
    vx = player.vx - motion.vx
    enter, leave = 0.0, duration
    if vx:
        edges = sorted(((-PLAYER_WIDTH - dx) / vx, (spec.width - dx) / vx))
        enter, leave = max(enter, edges[0]), min(leave, edges[1])
    elif not -PLAYER_WIDTH < dx < spec.width:
        return None
    if enter >= leave:
        return None

    dy = y - spec.y
    vy = player.vy + player.gravity * (start - player.start)
    # Between roots the player's vertical overlap cannot change. Checking
    # the interior of each interval excludes edge-only and tangent contacts.
    boundaries = [enter, leave]
    for edge in (-PLAYER_HEIGHT, spec.height):
        boundaries.extend(
            root for root in _vertical_crossings(dy - edge, vy, player.gravity)
            if enter < root < leave
        )
    boundaries.sort()
    for left, right in zip(boundaries, boundaries[1:]):
        middle = (left + right) / 2
        distance = dy + vy * middle + player.gravity * middle**2 / 2
        if left < right and -PLAYER_HEIGHT < distance < spec.height:
            return start + left
    return None


def _vertical_crossings(distance: float, speed: float, gravity: float) -> tuple[float, ...]:
    if gravity == 0:
        return (-distance / speed,) if speed else ()
    discriminant = speed**2 - 2 * gravity * distance
    if discriminant < 0:
        return ()
    root = sqrt(discriminant)
    return (-speed - root) / gravity, (-speed + root) / gravity
