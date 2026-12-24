import random
from itertools import product

import pytest

from redstonegen.bench import on_bench
from redstonegen.simulator import Simulator, truth_table
from redstonegen.table import lookup_table


def run(rows, n, k):
    inputs, outputs = [f"in{i}" for i in range(n)], [f"out{i}" for i in range(k)]
    return truth_table(on_bench(lookup_table(rows), inputs, outputs), inputs, outputs)


@pytest.mark.parametrize("n, k", [(1, 1), (2, 3), (3, 7), (4, 1), (4, 9), (5, 3), (6, 2)])
def test_random_tables(n, k):
    rng = random.Random(10 * n + k)
    rows = {bits: tuple(rng.randint(0, 1) for _ in range(k)) for bits in product((0, 1), repeat=n)}
    rows[(1,) * n] = (1,) * k
    assert run(rows, n, k) == rows


def test_missing_rows_are_zero():
    assert run({(0, 1): (1,), (1, 0): (1,)}, 2, 1) == {(0, 0): (0,), (0, 1): (1,), (1, 0): (1,), (1, 1): (0,)}


def test_all_zeros():
    assert run({(0, 0): (0, 0), (1, 1): (0, 0)}, 2, 2) == {bits: (0, 0) for bits in product((0, 1), repeat=2)}


def test_none_matches_both():
    table = run({(1, None, None): (1,), (None, 1, 1): (1,)}, 3, 1)
    assert table == {(a, b, c): (a | b & c,) for a, b, c in product((0, 1), repeat=3)}


def test_inputs_are_buffered():
    c = lookup_table({(1, 0): (1,)})
    sim = Simulator(on_bench(c, ["in0"], ["out0"]))
    sim.set("in0", True)
    sim.settle()
    assert sim.strength(c.port("in1")) == 0
