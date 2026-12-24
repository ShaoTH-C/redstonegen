from . import blocks
from .blocks import Direction
from .circuit import Circuit

EAST, SOUTH = Direction.EAST, Direction.SOUTH


def lookup_table(rows: dict[tuple, tuple]) -> Circuit:
    # inputs run east, plain and inverted, above one line per row that runs south
    n, k = len(next(iter(rows))), len(next(iter(rows.values())))
    rows = {bits: out for bits, out in rows.items() if any(out)}
    first, end, turn = 8, 8 + 2 * len(rows), 4 * n
    c = Circuit()

    def wire(p, block):
        c.place(*p, blocks.dust())
        c.place(p[0], p[1] - 1, p[2], block)

    def boost(p, towards):
        c.place(*p, blocks.repeater(towards))

    plain, inverted = blocks.concrete("light_blue"), blocks.concrete("white")
    for i in range(n):
        z = 4 * i
        for x in range(end - 1):
            wire((x, 2, z), plain)
        for x in (*range(2, 4), *range(6, end - 1)):
            wire((x, 2, z + 2), inverted)
        wire((2, 2, z + 1), inverted)
        c.fill((4, 1, z + 2), (5, 1, z + 2), inverted)
        c.place(4, 2, z + 2, inverted).place(5, 2, z + 2, blocks.wall_torch(EAST))
        boost((1, 2, z), EAST)
        # between two row lines, the block under a repeater is not powered
        for x in range(13, end - 1, 12):
            boost((x, 2, z), EAST)
            boost((x, 2, z + 2), EAST)
        c.set_port(f"in{i}", 0, 2, z)

    row_block, out_block = blocks.concrete("orange"), blocks.concrete("lime")
    for x, (bits, out) in zip(range(first, end, 2), rows.items()):
        taps = [4 * i + (1 if bit else 3) for i, bit in enumerate(bits) if bit is not None]
        for z in taps:
            c.place(x, 1, z, blocks.wall_torch(SOUTH))
        start = min(taps, default=turn - 1)
        for z in range(start, turn + 2):
            wire((x, 0, z), blocks.stone())
        for z in range(12, turn + 1, 12):
            if z > start:
                boost((x, 0, z), SOUTH)
        wire((x, 1, turn + 2), row_block)
        for z in range(turn + 3, turn + 5 + 2 * max(o for o in range(k) if out[o])):
            wire((x, 2, z), row_block)
            if (z - turn) % 12 == 5:
                boost((x, 2, z), SOUTH)
        for o in range(k):
            if out[o]:
                c.place(x + 1, 1, turn + 4 + 2 * o, blocks.wall_torch(EAST))

    for o in range(k):
        z = turn + 4 + 2 * o
        used = [x for x, out in zip(range(first, end, 2), rows.values()) if out[o]]
        for x in range(min(used, default=end) + 1, end + 2):
            wire((x, 0, z), out_block)
            if x in (*range(18, end, 12), end):
                boost((x, 0, z), EAST)
        wire((end + 1, 0, z), out_block)
        c.set_port(f"out{o}", end + 1, 0, z)
    return c
