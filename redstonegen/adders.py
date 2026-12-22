from . import blocks
from .blocks import Direction
from .circuit import Circuit
from .gates import XOR, cell, rails


def half_adder(a: str = "light_blue", b: str = "orange", out: str = "lime") -> Circuit:
    c = rails(7, blocks.concrete(a), blocks.concrete(b)).merge(XOR(a, b, out))
    cell(c, 6, 1, 1)
    c.place(7, 0, 3, blocks.wall_torch(Direction.EAST))
    c.place(8, -1, 3, blocks.stone()).place(8, 0, 3, blocks.dust())
    c.fill((6, 2, 3), (7, 2, 3), blocks.concrete(out))
    c.fill((6, 3, 3), (7, 3, 3), blocks.dust())
    c.ports = {"a": (0, 1, 0), "b": (0, 1, 6), "sum": (7, 3, 3), "carry": (8, 0, 3)}
    return c


def full_adder() -> Circuit:
    carry = blocks.concrete("yellow")
    c = half_adder(out="white")
    c.merge(half_adder(a="yellow", b="white"), (7, 2, -3), "second_")

    def wire(*cells):
        for x, y, z in cells:
            c.place(x, y - 1, z, carry).place(x, y, z, blocks.dust())

    wire((14, 3, -3), (16, 3, -3))
    c.place(15, 2, -3, carry).place(15, 3, -3, blocks.repeater(Direction.WEST))
    wire(*((x, 0, 3) for x in range(8, 15)), (15, 1, 3), (16, 2, 3))
    wire(*((x, 2, 0) for x in (15, 16)), (16, 2, 1), (16, 2, 2))
    wire((16, 2, 4), (16, 3, 5))

    c.fill((15, 4, 0), (17, 4, 0), blocks.concrete("lime"))
    c.fill((15, 5, 0), (17, 5, 0), blocks.dust())
    c.ports = {"a": (0, 1, 0), "b": (0, 1, 6), "cin": (16, 3, -3),
               "sum": (17, 5, 0), "cout": (16, 3, 5)}
    return c


def ripple_adder(bits: int = 4) -> Circuit:
    c = Circuit()
    for i in range(bits):
        c.merge(full_adder(), (0, 0, 8 * i), f"{i}_")
    z = 8 * bits - 3
    c.place(17, 2, z, blocks.concrete("yellow")).place(17, 3, z, blocks.dust())
    ports = {f"{name}{i}": c.ports[f"{i}_{name}"] for i in range(bits) for name in ("a", "b", "sum")}
    c.ports = {**ports, "cin": c.ports["0_cin"], "cout": (17, 3, z)}
    return c.mirrored()
