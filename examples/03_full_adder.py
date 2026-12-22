from redstonegen import Circuit, settled, truth_table
from redstonegen.adders import full_adder
from redstonegen.bench import on_bench
from redstonegen.exporters import save

two = Circuit()
two.merge(full_adder(), offset=(0, 0, 0), port_prefix="low_")
two.merge(full_adder(), offset=(0, 0, 8), port_prefix="high_")

inputs = ["low_a", "low_b", "high_a", "high_b"]
outputs = ["low_sum", "high_sum"]
c = on_bench(two, inputs, outputs)

for (a0, b0, a1, b1), (s0, s1) in truth_table(c, inputs, outputs).items():
    print(f"{a1}{a0} + {b1}{b0} = {s1}{s0} (mod 4)")

for path in save(settled(c), "build/two_bits", "two_bits"):
    print(path)
