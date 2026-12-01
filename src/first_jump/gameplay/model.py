from dataclasses import dataclass, field
from enum import Enum, auto


class Color(Enum):
    RED = auto()
    BLUE = auto()
    ALWAYS = auto()


class Role(Enum):
    START = auto()
    REST = auto()
    GOAL = auto()


class Phase(Enum):
    PLAYING = auto()
    FALLING = auto()
    HIT = auto()
    CLEAR = auto()


class EnemyKind(Enum):
    REVERSER = auto()
    DASHER = auto()
    CRAWLER = auto()


class EnemyPhase(Enum):
    PATROL = auto()
    REST = auto()
    WARNING = auto()
    DASH = auto()


@dataclass(frozen=True)
class EnemySpec:
    kind: EnemyKind
    left: float
    right: float
    y: float
    width: int
    height: int
    speed: float
    rest_seconds: float = 0.0
    warning_seconds: float = 0.0


@dataclass(frozen=True)
class Enemy:
    spec: EnemySpec
    x: float
    direction: int = 1
    phase: EnemyPhase = EnemyPhase.PATROL
    elapsed: float = 0.0


@dataclass(frozen=True)
class EnemyMotion:
    start: float
    end: float
    enemy: Enemy
    vx: float


@dataclass(frozen=True)
class Platform:
    id: str
    x: int
    y: int
    width: int
    height: int
    color: Color
    role: Role | None = None

    @property
    def right(self) -> int:
        return self.x + self.width

    def is_enabled(self, active_color: Color) -> bool:
        return self.color in (Color.ALWAYS, active_color)


@dataclass
class Player:
    x: float
    y: float
    vx: float = 0.0
    vy: float = 0.0
    ground_id: str | None = None


@dataclass
class GameState:
    player: Player
    phase: Phase = Phase.PLAYING
    active_color: Color = Color.RED
    fall_steps: int = 0
    excluded: set[str] = field(default_factory=set)
    enemies: tuple[Enemy, ...] = ()
