from redstonegen import settled, truth_table
from redstonegen.bench import on_bench
from redstonegen.exporters import save
from redstonegen.gates import NOT

c = on_bench(NOT(), ["in"], ["out"])
for inputs, outputs in truth_table(c, ["in"], ["out"]).items():
    print(inputs, "->", outputs)

for path in save(settled(c), "build/not_gate", "not_gate"):
    print(path)
