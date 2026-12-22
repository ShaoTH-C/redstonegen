from .circuit import Circuit
from . import blocks
from .blocks import Direction


def NOT() -> Circuit:
    c = Circuit()
    c.place(0, -1, 0, blocks.stone())
    c.place(1, -1, 0, blocks.stone())
    c.place(0, 0, 0, blocks.dust())
    c.place(1, 0, 0, blocks.stone())
    c.place(2, 0, 0, blocks.wall_torch(Direction.EAST))
    c.set_port("in",  0, 0, 0)
    c.set_port("out", 2, 0, 0)
    return c


def OR() -> Circuit:
    c = Circuit()
    for x in range(2):
        for z in range(3):
            c.place(x, -1, z, blocks.stone())
    c.place(0, 0, 0, blocks.dust())
    c.place(0, 0, 1, blocks.dust())
    c.place(0, 0, 2, blocks.dust())
    c.place(1, 0, 1, blocks.dust())
    c.set_port("in_a", 0, 0, 0)
    c.set_port("in_b", 0, 0, 2)
    c.set_port("out",  1, 0, 1)
    return c


def AND() -> Circuit:
    c = Circuit()
    for x in range(5):
        for z in range(3):
            c.place(x, -1, z, blocks.stone())
    c.place(0, 0, 0, blocks.dust())
    c.place(0, 0, 2, blocks.dust())
    c.place(1, 0, 0, blocks.stone())
    c.place(1, 0, 2, blocks.stone())
    c.place(2, 0, 0, blocks.wall_torch(Direction.EAST))
    c.place(2, 0, 2, blocks.wall_torch(Direction.EAST))
    c.place(3, 0, 0, blocks.dust())
    c.place(3, 0, 1, blocks.dust())
    c.place(3, 0, 2, blocks.dust())
    c.place(4, 0, 1, blocks.stone())
    c.place(5, 0, 1, blocks.wall_torch(Direction.EAST))
    c.set_port("in_a", 0, 0, 0)
    c.set_port("in_b", 0, 0, 2)
    c.set_port("out",  5, 0, 1)
    return c


def XOR() -> Circuit:
    c = Circuit()
    and1 = AND()
    and2 = AND()
    not_a = NOT()
    not_b = NOT()
    or_g = OR()

    c.merge(not_b, offset=(0, 0, 0),  port_prefix="not_b_")
    c.merge(not_a, offset=(0, 0, 4),  port_prefix="not_a_")
    c.merge(and1,  offset=(6, 0, 0),  port_prefix="and1_")
    c.merge(and2,  offset=(6, 0, 4),  port_prefix="and2_")
    c.merge(or_g,  offset=(14, 0, 2), port_prefix="or_")

    c.set_port("in_a_raw",  *c.ports["and1_in_a"])
    c.set_port("in_a_inv",  *c.ports["not_a_in"])
    c.set_port("in_b_raw",  *c.ports["and2_in_b"])
    c.set_port("in_b_inv",  *c.ports["not_b_in"])
    c.set_port("out",       *c.ports["or_out"])
    return c
