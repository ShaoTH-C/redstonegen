from .blocks import Direction, air, lamp, lever, stone
from .circuit import Circuit
from .simulator import Simulator, step


def add_lever(c: Circuit, port: str, side: Direction = Direction.WEST) -> None:
    p = step(c.ports[port], side)
    c.place(*p, lever(facing=side))
    c.place(*step(p, Direction.DOWN), stone())
    c.ports[port] = p


def add_lamp(c: Circuit, port: str, side: Direction) -> None:
    p = step(c.ports[port], side)
    c.place(*p, lamp())
    c.ports[port] = p


def lamp_side(sim: Simulator, port: str) -> Direction:
    c = sim.circuit
    for side in (Direction.EAST, Direction.SOUTH, Direction.WEST, Direction.NORTH):
        p = step(c.ports[port], side)
        # over dust it would cut a wire that climbs
        over_dust = sim.kind.get(step(p, Direction.DOWN)) == "dust"
        if c.get(*p) in (None, air()) and not over_dust and sim.can_power(port, side):
            return side
    raise ValueError(f"there is no free side where {port} would light a lamp")


def on_bench(gate: Circuit, inputs: list[str], outputs: list[str]) -> Circuit:
    c = Circuit().merge(gate)
    for port in inputs:
        add_lever(c, port)
    if outputs:
        sim = Simulator(c)
        for port in outputs:
            add_lamp(c, port, lamp_side(sim, port))
    return c
