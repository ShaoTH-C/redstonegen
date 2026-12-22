from redstonegen import settled, truth_table
from redstonegen.bench import on_bench
from redstonegen.display import DIGITS
from redstonegen.exporters import save
from redstonegen.table import lookup_table

rows = {tuple(int(s in lit) for s in "abcdefg"): tuple(int(i == digit) for i in range(10))
        for digit, lit in enumerate(DIGITS[:10])}

levers, lamps = [f"in{i}" for i in range(7)], [f"out{i}" for i in range(10)]
c = on_bench(lookup_table(rows), levers, lamps)

for segments, lit in truth_table(c, levers, lamps).items():
    assert lit == rows.get(segments, (0,) * 10)
    if any(lit):
        print("".join(map(str, segments)), "is", lit.index(1))

for path in save(settled(c), "build/read_a_digit", "read_a_digit"):
    print(path)
