from . import blocks
from .blocks import Block, Direction
from .circuit import Circuit, Coord


def path(corners: list[Coord]) -> list[Coord]:
    cells = [corners[0]]
    for x1, y1, z1 in corners[1:]:
        x, y, z = cells[-1]
        if (x == x1) == (z == z1):
            raise ValueError(f"{(x, y, z)} to {(x1, y1, z1)} is not a straight line")
        if abs(y1 - y) > abs(x1 - x) + abs(z1 - z):
            raise ValueError(f"{(x, y, z)} to {(x1, y1, z1)} is too steep")
        while (x, z) != (x1, z1):
            x += (x1 > x) - (x1 < x)
            y += (y1 > y) - (y1 < y)
            z += (z1 > z) - (z1 < z)
            cells.append((x, y, z))
    return cells


def wire(c: Circuit, corners: list[Coord], block: Block | None = None, strength: int = 15) -> None:
    cells = path(corners)
    for x, y, z in cells:
        c.place(x, y - 1, z, block or blocks.stone()).place(x, y, z, blocks.dust())

    here, spot = 0, None
    while len(cells) - 1 - here >= strength:
        for i in range(here + 1, here + strength):
            (x0, y0, z0), (x1, y1, z1), (x2, y2, z2) = cells[i - 1:i + 2]
            if y0 == y1 == y2 and (x0 == x2 or z0 == z2):
                spot = i, next(d for d in Direction if d.offset == (x2 - x1, 0, z2 - z1))
        if spot is None or spot[0] <= here:
            raise ValueError(f"no room for a repeater after {cells[here]}")
        here, towards = spot
        c.place(*cells[here], blocks.repeater(towards))
        strength = 16
