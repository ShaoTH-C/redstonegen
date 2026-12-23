from pathlib import Path

from redstonegen import Simulator
from redstonegen.builds import adder
from redstonegen.render import animate

sim = Simulator(adder(4).circuit)
for lever in ("a0", "a1", "a2", "a3"):
    sim.set(lever, True)
sim.settle()

steps = [(sim.snapshot(), 1.5, "15 + 0 = 15")]
for b in (1, 0):
    sim.set("b0", b)
    while sim.due:
        steps.append((sim.snapshot(), 0.25, f"15 + {b}"))
        sim.tick()
    steps.append((sim.snapshot(), 2, f"15 + {b} = {15 + b}"))

out = Path("build/carry.svg")
out.parent.mkdir(exist_ok=True)
out.write_text(animate(steps, "4-bit adder"), encoding="utf-8", newline="\n")
print(out)
