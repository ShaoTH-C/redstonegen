from . import blocks
from .adders import ripple_adder
from .circuit import Circuit
from .table import lookup_table
from .wire import wire

SEGMENTS = {
    "a": [(2, 0), (3, 0)], "g": [(2, 4), (3, 4)], "d": [(2, 8), (3, 8)],
    "f": [(1, 1), (1, 2), (1, 3)], "b": [(4, 1), (4, 2), (4, 3)],
    "e": [(1, 5), (1, 6), (1, 7)], "c": [(4, 5), (4, 6), (4, 7)],
}
# the order in which their lines reach the digit without crossing
LINES = "bafgedc"
DIGITS = ["abcdef", "bc", "abdeg", "abcdg", "bcfg", "acdfg", "acdefg", "abc",
          "abcdefg", "abcdfg", "abcefg", "cdefg", "adef", "bcdeg", "adefg", "aefg"]


def seven_segment() -> Circuit:
    # a lamp that dust points at also lights the lamps next to it
    c = Circuit()
    back = blocks.concrete("black")
    c.fill((1, 0, 0), (4, 0, 8), back)
    for name, cells in SEGMENTS.items():
        for i, (x, z) in enumerate(cells, 1):
            c.place(x, 0, z, blocks.lamp()).set_port(f"seg_{name}{i}", x, 0, z)

    def dust(*cells):
        for x, z in cells:
            c.place(x, -1, z, blocks.concrete("lime")).place(x, 0, z, blocks.dust())

    for i, name in enumerate(LINES):
        dust((0, 2 * i - 2))
        c.set_port(name, 0, 0, 2 * i - 2)
    dust((1, 0), (1, 4), (1, 8))
    dust(*((x, -2) for x in range(1, 7)), *((6, z) for z in range(-1, 3)), (5, 2))
    dust(*((x, 10) for x in range(1, 7)), *((6, z) for z in range(6, 10)), (5, 6))
    return c


def hex_display() -> Circuit:
    rows = {tuple(n >> i & 1 for i in (3, 2, 1, 0)): tuple(int(s in lit) for s in LINES)
            for n, lit in enumerate(DIGITS)}
    c = lookup_table(rows)
    x, y, z = c.ports["out0"]
    ports = {f"in{3 - i}": c.ports[f"in{i}"] for i in range(4)}
    c.ports = {}
    c.merge(seven_segment(), (x, y, z + 2))
    c.ports.update(ports)
    return c


def calculator() -> Circuit:
    c = ripple_adder(4)
    start = {i: c.ports.pop(f"sum{i}") for i in range(4)}
    x = start[0][0] + 11
    c.merge(hex_display(), (x, 0, start[3][2]))
    for i, turn in ((3, 0), (2, 5), (1, 7), (0, 9)):
        px, py, pz = start[i]
        _, y, z = c.ports.pop(f"in{i}")
        bends = [(px + turn, y, pz), (px + turn, y, z)] if turn else []
        # already 8 blocks from the torch here
        wire(c, [(px, py, pz), *bends, (x, y, z)], blocks.concrete("lime"), strength=7)
    return c
