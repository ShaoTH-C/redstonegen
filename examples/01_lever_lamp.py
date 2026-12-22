from redstonegen import Circuit, blocks, settled
from redstonegen.exporters import save

c = Circuit()
c.place(0, 0, 0, blocks.lamp())
c.place(0, 1, 0, blocks.lever())

for path in save(settled(c), "build/lever_lamp", "lever_lamp"):
    print(path)
