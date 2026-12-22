from collections.abc import Iterator
from dataclasses import dataclass, field

from .blocks import Block

Coord = tuple[int, int, int]


@dataclass
class Circuit:
    blocks: dict[Coord, Block] = field(default_factory=dict)
    ports: dict[str, Coord] = field(default_factory=dict)

    def place(self, x: int, y: int, z: int, block: Block) -> "Circuit":
        self.blocks[(x, y, z)] = block
        return self

    def fill(self, c0: Coord, c1: Coord, block: Block) -> "Circuit":
        x0, y0, z0 = c0
        x1, y1, z1 = c1
        for x in range(min(x0, x1), max(x0, x1) + 1):
            for y in range(min(y0, y1), max(y0, y1) + 1):
                for z in range(min(z0, z1), max(z0, z1) + 1):
                    self.blocks[(x, y, z)] = block
        return self

    def get(self, x: int, y: int, z: int) -> Block | None:
        return self.blocks.get((x, y, z))

    def remove(self, x: int, y: int, z: int) -> None:
        self.blocks.pop((x, y, z), None)

    def set_port(self, name: str, x: int, y: int, z: int) -> "Circuit":
        self.ports[name] = (x, y, z)
        return self

    def port(self, name: str) -> Coord:
        return self.ports[name]

    def merge(self, other: "Circuit", offset: Coord = (0, 0, 0),
              port_prefix: str = "") -> "Circuit":
        ox, oy, oz = offset
        for (x, y, z), block in other:
            p = (x + ox, y + oy, z + oz)
            if self.blocks.get(p, block) != block:
                raise ValueError(f"{block.name} would replace {self.blocks[p].name} at {p}")
            self.blocks[p] = block
        for name, (x, y, z) in other.ports.items():
            p = (x + ox, y + oy, z + oz)
            if self.ports.get(port_prefix + name, p) != p:
                raise ValueError(f"there is already a port called {port_prefix + name}")
            self.ports[port_prefix + name] = p
        return self

    def mirrored(self) -> "Circuit":
        swap = {"north": "south", "south": "north"}
        out = Circuit(ports={n: (x, y, -z) for n, (x, y, z) in self.ports.items()})
        for (x, y, z), b in self:
            props = {swap.get(k, k): swap.get(v, v) for k, v in b.properties}
            out.place(x, y, -z, Block.make(b.name, **props))
        return out

    def bbox(self) -> tuple[Coord, Coord]:
        if not self.blocks:
            return ((0, 0, 0), (0, 0, 0))
        xs = [c[0] for c in self.blocks]
        ys = [c[1] for c in self.blocks]
        zs = [c[2] for c in self.blocks]
        return ((min(xs), min(ys), min(zs)), (max(xs), max(ys), max(zs)))

    def size(self) -> Coord:
        (x0, y0, z0), (x1, y1, z1) = self.bbox()
        return (x1 - x0 + 1, y1 - y0 + 1, z1 - z0 + 1)

    def normalize(self) -> "Circuit":
        if not self.blocks:
            return self
        (x0, y0, z0), _ = self.bbox()
        if (x0, y0, z0) == (0, 0, 0):
            return self
        self.blocks = {
            (x - x0, y - y0, z - z0): b for (x, y, z), b in self.blocks.items()
        }
        self.ports = {
            n: (x - x0, y - y0, z - z0) for n, (x, y, z) in self.ports.items()
        }
        return self

    def __iter__(self) -> Iterator[tuple[Coord, Block]]:
        return iter(self.blocks.items())

    def __len__(self) -> int:
        return len(self.blocks)
