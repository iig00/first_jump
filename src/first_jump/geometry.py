from dataclasses import dataclass

WIDTH = 640
HEIGHT = 360


@dataclass(frozen=True)
class Rectangle:
    x: int
    y: int
    width: int
    height: int

    def contains(self, point: tuple[float, float] | None) -> bool:
        if point is None:
            return False
        x, y = point
        return self.x <= x < self.x + self.width and self.y <= y < self.y + self.height
