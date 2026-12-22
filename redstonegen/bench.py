from .blocks import Direction, lamp, lever, stone
from .circuit import Circuit
from .simulator import step


def add_lever(c: Circuit, port: str, side: Direction = Direction.WEST) -> None:
    p = step(c.ports[port], side)
    c.place(*p, lever(facing=side))
    c.place(*step(p, Direction.DOWN), stone())
    c.ports[port] = p


def add_lamp(c: Circuit, port: str, side: Direction = Direction.EAST) -> None:
    p = step(c.ports[port], side)
    c.place(*p, lamp())
    c.ports[port] = p


def on_bench(gate: Circuit, inputs: list[str], outputs: list[str]) -> Circuit:
    c = Circuit().merge(gate)
    for port in inputs:
        add_lever(c, port)
    for port in outputs:
        add_lamp(c, port)
    return c
