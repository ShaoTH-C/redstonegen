from itertools import permutations, product

import pytest

from redstonegen.adders import full_adder, half_adder, ripple_adder
from redstonegen.bench import add_lever, on_bench
from redstonegen.blocks import Direction
from redstonegen.gates import AND, NOT, OR, XOR
from redstonegen.simulator import Simulator, truth_table

GATES = [
    (NOT, ["in"], lambda a: 1 - a),
    (OR, ["in_a", "in_b"], lambda a, b: a | b),
    (AND, ["in_a", "in_b"], lambda a, b: a & b),
    (XOR, ["in_a", "in_b"], lambda a, b: a ^ b),
]


@pytest.mark.parametrize("make, inputs, expected", GATES)
def test_truth_table(make, inputs, expected):
    table = truth_table(on_bench(make(), inputs, ["out"]), inputs, ["out"])
    assert table == {bits: (expected(*bits),) for bits in product((0, 1), repeat=len(inputs))}


def set_all(sim, inputs, bits):
    for name, bit in zip(inputs, bits):
        sim.set(name, bit)
    sim.settle()


@pytest.mark.parametrize("make, inputs, expected", GATES)
def test_every_change_of_inputs(make, inputs, expected):
    sim = Simulator(on_bench(make(), inputs, ["out"]))
    for before, after in permutations(product((0, 1), repeat=len(inputs)), 2):
        set_all(sim, inputs, before)
        set_all(sim, inputs, after)
        assert sim.read("out") == expected(*after), (before, after)


@pytest.mark.parametrize("make", [OR, AND, XOR])
@pytest.mark.parametrize("driven, quiet", [("in_a", "in_b"), ("in_b", "in_a")])
def test_inputs_do_not_leak_into_each_other(make, driven, quiet):
    gate = make()
    sim = Simulator(on_bench(gate, [driven], ["out"]))
    sim.set(driven, True)
    sim.settle()
    assert sim.strength(gate.port(driven)) == 15
    assert sim.strength(gate.port(quiet)) == 0


def test_half_adder():
    bench = on_bench(half_adder(), ["a", "b"], ["sum", "carry"])
    assert truth_table(bench, ["a", "b"], ["sum", "carry"]) == {
        (0, 0): (0, 0), (0, 1): (1, 0), (1, 0): (1, 0), (1, 1): (0, 1)}


def test_full_adder():
    adder = full_adder()
    bench = on_bench(adder, ["a", "b"], ["sum", "cout"])
    add_lever(bench, "cin", Direction.EAST)
    sim = Simulator(bench)
    for bits in product((0, 1), repeat=3):
        set_all(sim, ["a", "b", "cin"], bits)
        assert (sim.read("sum"), sim.read("cout")) == (sum(bits) % 2, sum(bits) > 1), bits


def adder_sim(bits):
    inputs = [f"{n}{i}" for n in "ab" for i in range(bits)]
    outputs = [f"sum{i}" for i in range(bits)] + ["cout"]
    bench = on_bench(ripple_adder(bits), inputs, outputs)
    add_lever(bench, "cin", Direction.EAST)
    sim = Simulator(bench)

    def add(a, b, cin):
        wanted = [n >> i & 1 for n in (a, b) for i in range(bits)]
        set_all(sim, inputs + ["cin"], wanted + [cin])
        return sum(sim.read(name) << i for i, name in enumerate(outputs))
    return add


def test_4_bit_adder_all_512_inputs():
    add = adder_sim(4)
    for a, b, cin in product(range(16), range(16), (0, 1)):
        assert add(a, b, cin) == a + b + cin


def test_8_bit_adder_sample():
    add = adder_sim(8)
    assert add(255, 0, 1) == 256 and add(0, 0, 0) == 0 and add(255, 255, 1) == 511
    for n in range(0, 65536, 257 * 3 + 1):
        a, b = divmod(n, 256)
        assert add(a, b, n % 2) == a + b + n % 2
