import gzip
import re
import struct

from redstonegen.blocks import Block

COMMAND = re.compile(r"(setblock|fill) ((?:~?-?\d* ){3,6})(minecraft:[a-z_]+)(?:\[([a-z_=,0-9]+)\])?$")


def read_function(text, origin=(0, 0, 0)):
    world = {}
    for line in text.splitlines():
        verb, where, name, state = COMMAND.match(line).groups()
        nums = [int(n.lstrip("~") or 0) + (origin[i % 3] if n[0] == "~" else 0)
                for i, n in enumerate(where.split())]
        block = Block.make(name, **dict(p.split("=") for p in state.split(","))) if state else Block(name)
        if verb == "setblock":
            assert len(nums) == 3
            world[tuple(nums)] = block
        else:
            x0, y0, z0, x1, y1, z1 = nums
            assert (x1 - x0 + 1) * (y1 - y0 + 1) * (z1 - z0 + 1) <= 32768
            for x in range(x0, x1 + 1):
                for y in range(y0, y1 + 1):
                    for z in range(z0, z1 + 1):
                        world[x, y, z] = block
    return {p: b for p, b in world.items() if b.name != "minecraft:air"}


class Nbt:
    NUMBERS = {1: ">b", 2: ">h", 3: ">i", 4: ">q", 5: ">f", 6: ">d"}
    ARRAYS = {7: "b", 11: "i", 12: "q"}

    def __init__(self, path):
        self.data, self.at = gzip.open(path).read(), 0
        assert self.number(">b") == 10
        self.text()
        self.root = self.value(10)
        assert self.at == len(self.data)

    def number(self, fmt):
        value, = struct.unpack_from(fmt, self.data, self.at)
        self.at += struct.calcsize(fmt)
        return value

    def text(self):
        size = self.number(">H")
        self.at += size
        return self.data[self.at - size:self.at].decode("utf-8")

    def value(self, tag):
        if tag in self.NUMBERS:
            return self.number(self.NUMBERS[tag])
        if tag in self.ARRAYS:
            return [self.number(">" + self.ARRAYS[tag]) for _ in range(self.number(">i"))]
        if tag == 8:
            return self.text()
        if tag == 9:
            inner = self.number(">b")
            return [self.value(inner) for _ in range(self.number(">i"))]
        found = {}
        while inner := self.number(">b"):
            name = self.text()
            found[name] = self.value(inner)
        return found


def read_litematic(path):
    root = Nbt(path).root
    region, = root["Regions"].values()
    sx, sy, sz = (region["Size"][k] for k in "xyz")
    palette = [Block.make(b["Name"], **b.get("Properties", {})) for b in region["BlockStatePalette"]]
    width = max(2, (len(palette) - 1).bit_length())
    bits = sum((n & (1 << 64) - 1) << 64 * i for i, n in enumerate(region["BlockStates"]))
    world = {}
    for i in range(sx * sy * sz):
        block = palette[bits >> i * width & (1 << width) - 1]
        world[i % sx, i // (sx * sz), i // sx % sz] = block
    return root, {p: b for p, b in world.items() if b.name != "minecraft:air"}
