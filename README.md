<img align="right" src="docs/logo.svg" alt="logo" width="76">

# redstonegen

> Build Minecraft redstone circuits in Python and export them as data packs.

![The 4-bit adder goes from 15 + 0 to 15 + 1 and the carry runs through all four bits](docs/adder.svg)

This is the 4-bit adder working out 15 + 1. Blue and orange carry the two numbers, yellow the carry and green the sum. The result is ready after 12 redstone ticks, and the picture is slowed down.

**Features**

- Logic gates, adders of up to 32 bits, a hex display and a 4-bit calculator
- Turns any truth table into a circuit
- Simulates dust, torches, repeaters, levers and lamps tick by tick, by the rules of Java Edition
- Exports data packs for Java Edition 1.21 to 26.4.1, and `.litematic` files for [Litematica](https://modrinth.com/mod/litematica)
- Draws circuits as SVG, still or switching
- Pure Python with no required dependencies

## Installation

redstonegen needs Python 3.11 or newer. The `litematic` extra adds [litemapy](https://pypi.org/project/litemapy/), which writes the `.litematic` files.

```console
$ git clone https://github.com/ShaoTH-C/redstonegen
$ cd redstonegen
$ pip install -e ".[litematic]"
```

## Command-line interface

`redstonegen` builds a circuit by name, simulates it with up to 512 combinations of its levers and writes the files. `--on` lists the levers that start switched on.

```console
$ redstonegen adder --on a0 a1 a2 b1 b2
adder: 739 blocks, 20 x 7 x 34
simulated all 512 inputs, 512 right
wrote build/adder/datapack
wrote build/adder/adder.litematic
wrote build/adder/adder.svg
```

<table>
  <tr>
    <td align="center" valign="bottom"><img src="docs/not.svg" width="180" alt="NOT gate"><br><code>not</code></td>
    <td align="center" valign="bottom"><img src="docs/or.svg" width="180" alt="OR gate"><br><code>or</code></td>
    <td align="center" valign="bottom"><img src="docs/and.svg" width="180" alt="AND gate"><br><code>and</code></td>
    <td align="center" valign="bottom"><img src="docs/xor.svg" width="180" alt="XOR gate"><br><code>xor</code></td>
  </tr>
</table>

There are also `half-adder`, `full-adder`, `adder` (4 bits unless `--bits` says otherwise), `display`, which shows four levers as a hex digit, and `calculator`, which puts that display behind the adder.

### Placing it in a world

Copy `build/adder/datapack` to `<world>/datapacks/adder`. Then, with cheats on, stand on a flat spot and type

```
/reload
/function redstonegen:adder
```

The circuit appears on the ground, starting two blocks east of you. The space it needs is cleared first.

![The calculator with the digit d on its display](docs/calculator.svg)

This is `redstonegen calculator --on a0 a1 a2 b1 b2`, which shows 7 + 6 as d, 13 in hex. The digit lies flat on the ground, so fly up and face north to read it.

## Basic usage

### Truth tables

`lookup_table` turns a truth table into a circuit, and `on_bench` puts levers on its inputs and lamps on its outputs. `None` matches both 0 and 1.

```python
from redstonegen.bench import on_bench
from redstonegen.table import lookup_table

# on when at least two of the three levers are on
rows = {(1, 1, None): (1,), (1, None, 1): (1,), (None, 1, 1): (1,)}

majority = on_bench(lookup_table(rows), ["in0", "in1", "in2"], ["out0"])
```

### Simulating

```python
from redstonegen import Simulator

sim = Simulator(majority)
sim.set("in0", True)
sim.set("in2", True)
sim.settle()
assert sim.read("out0")
```

`settle` runs until nothing changes any more and returns how many redstone ticks that took, `tick` advances by one. The simulator knows dust, torches, repeaters, levers, lamps, redstone blocks, stone, smooth stone, glass, concrete, wool, planks and colored terracotta, and raises an error for anything else.

### Exporting

```python
from redstonegen.exporters import save

save(sim.snapshot(), "build/majority", "majority")
```

This writes the same three files as the command line. The levers and lamps start in the state they have in the snapshot.

### Combining circuits

A `Circuit` is a grid of blocks with named ports. `place` and `fill` set blocks, `merge` copies in another circuit at an offset, and `wire` from `redstonegen.wire` lays dust along a path with repeaters where the signal would run out. As in the game, x goes east, y up and z south.

```python
from redstonegen import Circuit, truth_table
from redstonegen.gates import AND, NOT

nand = Circuit()
nand.merge(AND(), (0, 0, 0), "and_")
nand.merge(NOT(), (7, 0, 1), "not_")

inputs, outputs = ["and_in_a", "and_in_b"], ["not_out"]
table = truth_table(on_bench(nand, inputs, outputs), inputs, outputs)
assert table == {(0, 0): (1,), (0, 1): (1,), (1, 0): (1,), (1, 1): (0,)}
```

### Drawing

`to_svg` draws one circuit. `animate` takes a list of steps, each with a snapshot, the seconds it stays and a caption.

```python
from redstonegen.render import animate

sim.set("in2", False)
steps = [(sim.snapshot(), 1, "in2 off")]
while sim.due:
    sim.tick()
    steps.append((sim.snapshot(), 0.25, "in2 off"))

with open("build/majority.svg", "w") as f:
    f.write(animate(steps))
```

[`examples/05_carry.py`](examples/05_carry.py) draws the adder at the top of this page.

---

License - [MIT](LICENSE)
