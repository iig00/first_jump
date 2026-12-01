from dataclasses import replace

from .model import Enemy, EnemyKind, EnemyMotion, EnemyPhase, EnemySpec


def initial_enemy(spec: EnemySpec) -> Enemy:
    phase = EnemyPhase.REST if spec.kind is EnemyKind.DASHER else EnemyPhase.PATROL
    return Enemy(spec, spec.left, phase=phase)


def enemy_velocity(enemy: Enemy) -> float:
    spec = enemy.spec
    if enemy.phase in (EnemyPhase.REST, EnemyPhase.WARNING) or spec.left >= spec.right:
        return 0.0
    return spec.speed * enemy.direction


def advance_enemy(
    enemy: Enemy, seconds: float, color_changed: bool,
) -> tuple[Enemy, list[EnemyMotion]]:
    spec = enemy.spec
    if color_changed and spec.kind is EnemyKind.REVERSER:
        enemy = replace(enemy, direction=-enemy.direction)

    motions = []
    start = 0.0
    while start < seconds:
        remaining = seconds - start
        end = seconds
        vx = enemy_velocity(enemy)
        next_enemy = None
        if enemy.phase in (EnemyPhase.REST, EnemyPhase.WARNING):
            resting = enemy.phase is EnemyPhase.REST
            duration = spec.rest_seconds if resting else spec.warning_seconds
            until_change = max(0.0, duration - enemy.elapsed)
            if until_change <= remaining + 1e-12:
                end = seconds if until_change >= remaining - 1e-12 else start + until_change
                phase = EnemyPhase.WARNING if resting else EnemyPhase.DASH
                next_enemy = replace(enemy, phase=phase, elapsed=0.0)
        elif vx:
            edge = spec.right if vx > 0 else spec.left
            until_edge = abs(edge - enemy.x) / spec.speed
            if until_edge <= remaining + 1e-12:
                end = seconds if until_edge >= remaining - 1e-12 else start + until_edge
                phase = EnemyPhase.REST if enemy.phase is EnemyPhase.DASH else EnemyPhase.PATROL
                next_enemy = replace(
                    enemy, x=edge, direction=-enemy.direction, phase=phase, elapsed=0.0,
                )

        motion = EnemyMotion(start, end, enemy, vx)
        if start < end:
            motions.append(motion)
        enemy = next_enemy if next_enemy is not None else enemy_during(motion, end)
        start = end
    return enemy, motions


def enemy_during(motion: EnemyMotion, time: float) -> Enemy:
    elapsed = time - motion.start
    enemy = motion.enemy
    return replace(enemy, x=enemy.x + motion.vx * elapsed, elapsed=enemy.elapsed + elapsed)
