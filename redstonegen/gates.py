# no gate may push a signal back out of its inputs
from . import blocks
from .blocks import Block, Direction
from .circuit import Circuit

EAST, SOUTH, NORTH = Direction.EAST, Direction.SOUTH, Direction.NORTH


def NOT() -> Circuit:
    c = Circuit()
    c.fill((0, -1, 0), (1, -1, 0), blocks.stone())
    c.place(0, 0, 0, blocks.dust())
    c.place(1, 0, 0, blocks.stone())
    c.place(2, 0, 0, blocks.wall_torch(EAST))
    return c.set_port("in", 0, 0, 0).set_port("out", 2, 0, 0)


def OR() -> Circuit:
    # without the repeaters a would also power b
    c = Circuit()
    c.fill((0, -1, 0), (3, -1, 2), blocks.stone())
    for z in (0, 2):
        c.place(0, 0, z, blocks.dust())
        c.place(1, 0, z, blocks.repeater(EAST))
    c.fill((2, 0, 0), (2, 0, 2), blocks.dust())
    c.place(3, 0, 1, blocks.dust())
    return c.set_port("in_a", 0, 0, 0).set_port("in_b", 0, 0, 2).set_port("out", 3, 0, 1)


def AND() -> Circuit:
    c = Circuit()
    c.fill((0, -1, 0), (5, -1, 2), blocks.stone())
    for z in (0, 2):
        c.place(0, 0, z, blocks.dust())
        c.place(1, 0, z, blocks.stone())
        c.place(2, 0, z, blocks.wall_torch(EAST))
    c.fill((3, 0, 0), (3, 0, 2), blocks.dust())
    # the bus runs north-south, this dust makes it point at the block
    c.place(4, 0, 1, blocks.dust())
    c.place(5, 0, 1, blocks.stone())
    c.place(6, 0, 1, blocks.wall_torch(EAST))
    return c.set_port("in_a", 0, 0, 0).set_port("in_b", 0, 0, 2).set_port("out", 6, 0, 1)


def rails(length: int, a: Block, b: Block) -> Circuit:
    c = Circuit()
    for z, block in ((0, a), (6, b)):
        c.fill((0, 0, z), (length - 1, 0, z), block)
        c.fill((0, 1, z), (length - 1, 1, z), blocks.dust())
    return c.set_port("in_a", 0, 1, 0).set_port("in_b", 0, 1, 6)


def cell(c: Circuit, x: int, a: int, b: int) -> None:
    # loses power only for this a and b, so a torch on it is lit for exactly that input
    for want, z, inwards in ((a, 0, SOUTH), (b, 6, NORTH)):
        dz = inwards.offset[2]
        c.fill((x, -1, z + dz), (x, -1, z + 2 * dz), blocks.stone())
        c.place(x, 0, z + dz, blocks.wall_torch(inwards) if want else blocks.dust())
        c.place(x, 0, z + 2 * dz, blocks.dust())
    c.place(x, 0, 3, blocks.stone())


def XOR(a: str = "light_blue", b: str = "orange", out: str = "lime") -> Circuit:
    c = rails(5, blocks.concrete(a), blocks.concrete(b))
    for x, bits in ((2, (1, 0)), (4, (0, 1))):
        cell(c, x, *bits)
        c.place(x, 1, 3, blocks.torch())
    c.fill((2, 2, 3), (5, 2, 3), blocks.concrete(out))
    c.fill((2, 3, 3), (5, 3, 3), blocks.dust())
    return c.set_port("out", 5, 3, 3)
