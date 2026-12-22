from collections import Counter

import pytest

from redstonegen import blocks
from redstonegen.builds import BUILDS
from redstonegen.circuit import Circuit
from redstonegen.display import SEGMENTS
from redstonegen.simulator import Simulator
from redstonegen.wire import path, wire

A = """\
 ##
#  #
#  #
#  #
 ##
#  #
#  #
#  #
 .."""


def test_hex_a_looks_like_an_a():
    build = BUILDS["display"](4)
    sim = Simulator(build.circuit)
    sim.set("in1", True)
    sim.set("in3", True)
    sim.settle()
    rows = [[" "] * 4 for _ in range(9)]
    for name, cells in SEGMENTS.items():
        for i, (x, z) in enumerate(cells, 1):
            rows[z][x - 1] = "#" if sim.read(f"seg_{name}{i}") else "."
    assert "\n".join("".join(row).rstrip() for row in rows) == A


def test_no_torch_comes_near_burning_out():
    # the game puts a torch out after 8 switches in 30 ticks
    build = BUILDS["calculator"](4)
    sim = Simulator(build.circuit)
    sim.settle()
    for levers in (["a0", "a1", "a2", "a3", "cin"], ["b0", "b2"], ["a1", "a3", "b1"], build.inputs):
        for name in levers:
            sim.set(name, not sim.read(name))
        offs = Counter()
        while sim.due:
            before = dict(sim.on)
            sim.tick()
            offs.update(p for p, on in before.items() if on and not sim.on[p] and sim.kind[p] == "torch")
        assert max(offs.values()) <= 4


def test_wire_reaches_the_far_end():
    c = Circuit().place(-1, 0, 0, blocks.stone()).place(-1, 1, 0, blocks.lever())
    wire(c, [(0, 1, 0), (20, 4, 0), (20, 4, 30), (0, 0, 30)])
    sim = Simulator(c)
    sim.set((-1, 1, 0), True)
    sim.settle()
    assert sim.strength((0, 0, 30)) > 0


def test_wire_refuses_what_it_cannot_do():
    assert path([(0, 0, 0), (2, 1, 0)]) == [(0, 0, 0), (1, 1, 0), (2, 1, 0)]
    with pytest.raises(ValueError, match="straight"):
        path([(0, 0, 0), (2, 0, 2)])
    with pytest.raises(ValueError, match="steep"):
        path([(0, 0, 0), (2, 3, 0)])
    with pytest.raises(ValueError, match="repeater"):
        wire(Circuit(), [(0, 0, 0), (20, 20, 0)])
