import random
from collections.abc import Callable
from dataclasses import dataclass

from .adders import full_adder, half_adder, ripple_adder
from .bench import add_lever, on_bench
from .blocks import Direction
from .circuit import Circuit
from .display import DIGITS, SEGMENTS, calculator, hex_display
from .gates import AND, NOT, OR, XOR
from .simulator import Simulator


@dataclass
class Build:
    circuit: Circuit
    inputs: list[str]
    outputs: list[str]
    expected: Callable[..., tuple]


def _gate(make, expected) -> Build:
    gate = make()
    inputs = [p for p in gate.ports if p.startswith("in")]
    return Build(on_bench(gate, inputs, ["out"]), inputs, ["out"], lambda *bits: (expected(*bits),))


def _half_adder() -> Build:
    inputs, outputs = ["a", "b"], ["sum", "carry"]
    return Build(on_bench(half_adder(), inputs, outputs), inputs, outputs, lambda a, b: (a ^ b, a & b))


def _full_adder() -> Build:
    c = on_bench(full_adder(), ["a", "b"], ["sum", "cout"])
    add_lever(c, "cin", Direction.EAST)
    return Build(c, ["a", "b", "cin"], ["sum", "cout"], lambda *bits: (sum(bits) % 2, sum(bits) // 2))


def adder(bits: int = 4) -> Build:
    inputs = [f"{n}{i}" for n in "ab" for i in range(bits)]
    outputs = [f"sum{i}" for i in range(bits)] + ["cout"]
    c = on_bench(ripple_adder(bits), inputs, outputs)
    add_lever(c, "cin", Direction.EAST)

    def expected(*levers):
        total = sum(bit << i % bits for i, bit in enumerate(levers[:-1])) + levers[-1]
        return tuple(total >> i & 1 for i in range(bits + 1))
    return Build(c, inputs + ["cin"], outputs, expected)


def _lamps(digit: int) -> tuple:
    return tuple(int(name in DIGITS[digit]) for name, cells in SEGMENTS.items() for _ in cells)


def _display() -> Build:
    inputs = [f"in{i}" for i in range(4)]
    c = on_bench(hex_display(), inputs, [])
    outputs = [port for port in c.ports if port.startswith("seg_")]
    return Build(c, inputs, outputs, lambda *bits: _lamps(sum(bit << i for i, bit in enumerate(bits))))


def _calculator() -> Build:
    plain = adder(4)
    c = on_bench(calculator(), plain.inputs[:-1], ["cout"])
    add_lever(c, "cin", Direction.EAST)
    outputs = [port for port in c.ports if port.startswith("seg_")] + ["cout"]

    def expected(*levers):
        *low, carry = plain.expected(*levers)
        return (*_lamps(sum(bit << i for i, bit in enumerate(low))), carry)
    return Build(c, plain.inputs, outputs, expected)


BUILDS = {
    "not": lambda bits: _gate(NOT, lambda a: 1 - a),
    "or": lambda bits: _gate(OR, lambda a, b: a | b),
    "and": lambda bits: _gate(AND, lambda a, b: a & b),
    "xor": lambda bits: _gate(XOR, lambda a, b: a ^ b),
    "half-adder": lambda bits: _half_adder(),
    "full-adder": lambda bits: _full_adder(),
    "adder": adder,
    "display": lambda bits: _display(),
    "calculator": lambda bits: _calculator(),
}


def check(build: Build, limit: int = 512) -> tuple[int, int]:
    sim = Simulator(build.circuit)
    count = 2 ** len(build.inputs)
    rng = random.Random(0)
    cases = range(count) if count <= limit else [rng.getrandbits(len(build.inputs)) for _ in range(limit)]
    right = 0
    for n in cases:
        bits = [n >> i & 1 for i in range(len(build.inputs))]
        for name, bit in zip(build.inputs, bits):
            sim.set(name, bit)
        sim.settle()
        right += tuple(map(sim.read, build.outputs)) == build.expected(*bits)
    return right, len(cases)
