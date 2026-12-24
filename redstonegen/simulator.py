# time in redstone ticks (2 game ticks), rules from the Minecraft Wiki for Java Edition
from itertools import product

from .blocks import Block, Direction
from .circuit import Circuit, Coord

UP, DOWN = Direction.UP, Direction.DOWN
SIDES = (Direction.NORTH, Direction.EAST, Direction.SOUTH, Direction.WEST)

KINDS = {
    "minecraft:redstone_wire": "dust",
    "minecraft:redstone_torch": "torch",
    "minecraft:redstone_wall_torch": "torch",
    "minecraft:repeater": "repeater",
    "minecraft:lever": "lever",
    "minecraft:redstone_lamp": "lamp",
    "minecraft:redstone_block": "source",
    "minecraft:glass": "glass",
    "minecraft:stone": "solid",
    "minecraft:smooth_stone": "solid",
}
SOLID_SUFFIXES = ("_concrete", "_wool", "_terracotta", "_planks")
CONDUCTS = {"solid", "lamp"}
FULL = {"solid", "lamp", "glass", "source"}
STATE_NAME = {"torch": "lit", "lamp": "lit", "repeater": "powered", "lever": "powered"}


class Unstable(RuntimeError):
    pass


def kind_of(block: Block) -> str:
    if block.name.endswith(SOLID_SUFFIXES):
        return "solid"
    if block.name not in KINDS:
        raise ValueError(f"no simulation rules for {block.name}")
    return KINDS[block.name]


def step(p: Coord, d: Direction) -> Coord:
    dx, dy, dz = d.offset
    return (p[0] + dx, p[1] + dy, p[2] + dz)


class Simulator:
    def __init__(self, circuit: Circuit):
        self.circuit = circuit
        self.props = {p: b.props_dict() for p, b in circuit}
        self.kind = {p: kind_of(b) for p, b in circuit if b.name != "minecraft:air"}
        self.mount = {p: self._mount(p) for p, k in self.kind.items()
                      if k in ("dust", "torch", "repeater", "lever")}

        self.on = {p: self.props[p].get(STATE_NAME[k], str(k == "torch").lower()) == "true"
                   for p, k in self.kind.items() if k in STATE_NAME}
        self.on.update({p: True for p, k in self.kind.items() if k == "source"})

        self.arms = {p: self._arms(p) for p, k in self.kind.items() if k == "dust"}
        self.power = dict.fromkeys(self.arms, 0)
        self._build_nets()

        self.inputs = {p: self._inputs(p) for p, k in self.kind.items()
                       if k in ("torch", "repeater", "lamp")}
        self.locks = {p: self._lock_inputs(p) for p, k in self.kind.items() if k == "repeater"}
        self.delay = {p: int(self.props[p].get("delay", 1)) for p in self.locks}

        self.users: dict[Coord, set[Coord]] = {}
        for p in self.inputs:
            for q in (*self.inputs[p], *self.locks.get(p, ())):
                self.users.setdefault(self.net_of.get(q, q), set()).add(p)

        self.time = 0
        self.due: dict[Coord, int] = {}
        self._react(list(self.on))

    def _facing(self, p: Coord) -> Direction:
        return Direction(self.props[p]["facing"])

    def _mount(self, p: Coord) -> Coord:
        block = self.circuit.blocks[p]
        face = self.props[p].get("face", "floor")
        if block.name == "minecraft:redstone_wall_torch" or face == "wall":
            base = step(p, self._facing(p).opposite())
        else:
            base = step(p, UP if face == "ceiling" else DOWN)
        if self.kind.get(base) not in FULL:
            raise ValueError(f"{block.name} at {p} has no block to sit on")
        return base

    def _front(self, p: Coord) -> Coord:
        return step(p, self._facing(p).opposite())

    def _conducts(self, p: Coord) -> bool:
        return self.kind.get(p) in CONDUCTS

    def _arm(self, p: Coord, d: Direction) -> str:
        side = step(p, d)
        kind = self.kind.get(side)
        if (kind in FULL and self.kind.get(step(side, UP)) == "dust"
                and not self._conducts(step(p, UP))):
            return "up"
        if kind in ("dust", "torch", "lever", "source"):
            return "side"
        if kind == "repeater" and self._facing(side) in (d, d.opposite()):
            return "side"
        if not self._conducts(side) and self.kind.get(step(side, DOWN)) == "dust":
            return "side"
        return "none"

    def _arms(self, p: Coord) -> dict[Direction, str]:
        north, east, south, west = arms = [self._arm(p, d) for d in SIDES]
        if north == south == "none":
            arms[1], arms[3] = east.replace("none", "side"), west.replace("none", "side")
        if east == west == "none":
            arms[0], arms[2] = north.replace("none", "side"), south.replace("none", "side")
        return dict(zip(SIDES, arms))

    def _weak(self, p: Coord, d: Direction, dust: bool = True) -> list[Coord]:
        kind = self.kind.get(p)
        receiver = step(p, d.opposite())
        if kind == "torch":
            return [p] if self.mount[p] != receiver else []
        if kind == "repeater":
            return [p] if self._front(p) == receiver else []
        if kind in ("lever", "source"):
            return [p]
        if kind == "dust" and dust and d is not DOWN:
            return [p] if d is UP or self.arms[p][d.opposite()] != "none" else []
        if kind in CONDUCTS:
            return self._strong(p, dust)
        return []

    def _strong(self, p: Coord, dust: bool) -> list[Coord]:
        found = []
        for d in Direction:
            n = step(p, d)
            kind = self.kind.get(n)
            if (kind == "torch" and d is DOWN
                    or kind == "lever" and self.mount[n] == p
                    or kind == "repeater" and self._front(n) == p):
                found.append(n)
            elif kind == "dust" and dust:
                found += self._weak(n, d)
        return found

    def _inputs(self, p: Coord) -> list[Coord]:
        kind = self.kind[p]
        if kind == "torch":
            base = self.mount[p]
            d = next(d for d in Direction if step(p, d) == base)
            return self._weak(base, d)
        if kind == "repeater":
            d = self._facing(p)
            back = step(p, d)
            # reads dust behind it even when the dust points elsewhere
            return [back] if self.kind.get(back) == "dust" else self._weak(back, d)
        return [q for d in Direction for q in self._weak(step(p, d), d)]

    def _lock_inputs(self, p: Coord) -> list[Coord]:
        along = (self._facing(p), self._facing(p).opposite())
        sides = [step(p, d) for d in SIDES if d not in along]
        return [q for q in sides if self.kind.get(q) == "repeater" and self._front(q) == p]

    def _build_nets(self) -> None:
        self.reach: dict[Coord, list[Coord]] = {p: [] for p in self.arms}
        parent = {p: p for p in self.arms}

        def root(p):
            while parent[p] != p:
                parent[p] = parent[parent[p]]
                p = parent[p]
            return p

        for p in self.arms:
            for d in SIDES:
                side = step(p, d)
                near = [side]
                if self._conducts(side):
                    if not self._conducts(step(p, UP)):
                        near.append(step(side, UP))
                else:
                    near.append(step(side, DOWN))
                for q in near:
                    if q in self.arms:
                        self.reach[q].append(p)
                        parent[root(p)] = root(q)

        self.feeds = {p: [q for d in Direction for q in self._weak(step(p, d), d, dust=False)]
                      for p in self.arms}
        self.net_of = {p: root(p) for p in self.arms}
        self.nets: dict[Coord, list[Coord]] = {}
        self.fed_by: dict[Coord, set[Coord]] = {}
        for p, net in self.net_of.items():
            self.nets.setdefault(net, []).append(p)
            for source in self.feeds[p]:
                self.fed_by.setdefault(source, set()).add(net)

    def _live(self, p: Coord) -> bool:
        return self.power[p] > 0 if p in self.power else self.on[p]

    def _driven(self, p: Coord) -> bool:
        return any(self._live(q) for q in self.inputs[p])

    def _locked(self, p: Coord) -> bool:
        return any(self.on[q] for q in self.locks[p])

    def _flood(self, net: Coord) -> None:
        cells = self.nets[net]
        edge = [p for p in cells if any(self.on[q] for q in self.feeds[p])]
        self.power.update(dict.fromkeys(cells, 0))
        self.power.update(dict.fromkeys(edge, 15))
        for level in range(14, 0, -1):
            edge = [p for q in edge for p in self.reach[q] if self.power[p] < level]
            self.power.update(dict.fromkeys(edge, level))

    def _react(self, changed: list[Coord]) -> None:
        nets = {net for p in changed for net in self.fed_by.get(p, ())}
        for net in nets:
            self._flood(net)
        touched = {p for q in (*changed, *nets) for p in self.users.get(q, ())}
        for p in touched.union(p for p in changed if p in self.inputs):
            kind = self.kind[p]
            want = self._driven(p) != (kind == "torch")
            if want == self.on[p] or p in self.due:
                continue
            if kind == "lamp":
                if want:
                    self.on[p] = True
                else:
                    self.due[p] = self.time + 2
            elif kind == "torch":
                self.due[p] = self.time + 1
            elif not self._locked(p):
                self.due[p] = self.time + self.delay[p]

    def tick(self) -> None:
        self.time += 1
        flips = []
        for p in [p for p, t in self.due.items() if t == self.time]:
            del self.due[p]
            kind, driven = self.kind[p], self._driven(p)
            if kind == "repeater":
                if self._locked(p):
                    continue
                state = driven or not self.on[p]
                if state and not driven:
                    # input shorter than the delay, still a full pulse
                    self.due[p] = self.time + self.delay[p]
            else:
                state = driven != (kind == "torch")
            if state != self.on[p]:
                flips.append(p)
        for p in flips:
            self.on[p] = not self.on[p]
        self._react(flips)

    def settle(self, limit: int = 400) -> int:
        start = self.time
        while self.due:
            if self.time - start >= limit:
                raise Unstable(f"still switching after {limit} ticks")
            self.tick()
        return self.time - start

    def _at(self, where: str | Coord) -> Coord:
        return self.circuit.ports[where] if isinstance(where, str) else where

    def set(self, where: str | Coord, on: bool) -> None:
        p = self._at(where)
        if self.kind.get(p) != "lever":
            raise ValueError(f"no lever at {where}")
        if self.on[p] != bool(on):
            self.on[p] = bool(on)
            self._react([p])

    def read(self, where: str | Coord) -> bool:
        return self._live(self._at(where))

    def strength(self, where: str | Coord) -> int:
        return self.power[self._at(where)]

    def can_power(self, where: str | Coord, side: Direction) -> bool:
        return bool(self._weak(self._at(where), side.opposite()))

    def snapshot(self) -> Circuit:
        out = Circuit(ports=dict(self.circuit.ports))
        for p, block in self.circuit:
            kind = self.kind.get(p)
            if kind == "dust":
                arms = {d.value: arm for d, arm in self.arms[p].items()}
                block = block.but(power=self.power[p], **arms)
            elif kind in STATE_NAME:
                block = block.but(**{STATE_NAME[kind]: self.on[p]})
            if kind == "repeater":
                block = block.but(locked=self._locked(p))
            out.place(*p, block)
        return out


def settled(circuit: Circuit) -> Circuit:
    sim = Simulator(circuit)
    sim.settle()
    return sim.snapshot()


def truth_table(circuit: Circuit, inputs: list[str], outputs: list[str]) -> dict[tuple, tuple]:
    sim = Simulator(circuit)
    sim.settle()
    rows = {}
    for bits in product((0, 1), repeat=len(inputs)):
        for name, bit in zip(inputs, bits):
            sim.set(name, bit)
        sim.settle()
        rows[bits] = tuple(int(sim.read(name)) for name in outputs)
    return rows
