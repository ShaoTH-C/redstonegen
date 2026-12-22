from dataclasses import dataclass
from enum import Enum


class Direction(Enum):
    NORTH = "north"
    SOUTH = "south"
    EAST = "east"
    WEST = "west"
    UP = "up"
    DOWN = "down"

    @property
    def offset(self) -> tuple[int, int, int]:
        return _OFFSETS[self]

    def opposite(self) -> "Direction":
        return _OPPOSITES[self]

    @property
    def is_horizontal(self) -> bool:
        return self not in (Direction.UP, Direction.DOWN)


_OFFSETS = {
    Direction.NORTH: (0, 0, -1),
    Direction.SOUTH: (0, 0, 1),
    Direction.EAST: (1, 0, 0),
    Direction.WEST: (-1, 0, 0),
    Direction.UP: (0, 1, 0),
    Direction.DOWN: (0, -1, 0),
}

_OPPOSITES = {
    Direction.NORTH: Direction.SOUTH,
    Direction.SOUTH: Direction.NORTH,
    Direction.EAST: Direction.WEST,
    Direction.WEST: Direction.EAST,
    Direction.UP: Direction.DOWN,
    Direction.DOWN: Direction.UP,
}


def _serialize(v) -> str:
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, Direction):
        return v.value
    return str(v)


@dataclass(frozen=True)
class Block:
    name: str
    properties: tuple = ()

    @classmethod
    def make(cls, name: str, **props) -> "Block":
        items = tuple(sorted((k, _serialize(v)) for k, v in props.items()))
        return cls(name=name, properties=items)

    def state_string(self) -> str:
        if not self.properties:
            return self.name
        body = ",".join(f"{k}={v}" for k, v in self.properties)
        return f"{self.name}[{body}]"

    def props_dict(self) -> dict[str, str]:
        return dict(self.properties)

    def but(self, **props) -> "Block":
        return Block.make(self.name, **{**self.props_dict(), **props})


def air() -> Block:
    return Block.make("minecraft:air")


def stone() -> Block:
    return Block.make("minecraft:stone")


def concrete(color: str) -> Block:
    return Block.make(f"minecraft:{color}_concrete")


def dust() -> Block:
    return Block.make("minecraft:redstone_wire")


# in the game facing points from the output back to the input, towards is the way the signal goes

def repeater(towards: Direction, delay: int = 1) -> Block:
    if not towards.is_horizontal:
        raise ValueError("repeaters only point sideways")
    if not 1 <= delay <= 4:
        raise ValueError("repeater delay must be 1..4")
    return Block.make("minecraft:repeater", facing=towards.opposite(), delay=delay,
                      locked=False, powered=False)


def comparator(towards: Direction, mode: str = "compare") -> Block:
    if not towards.is_horizontal:
        raise ValueError("comparators only point sideways")
    if mode not in ("compare", "subtract"):
        raise ValueError("mode must be 'compare' or 'subtract'")
    return Block.make("minecraft:comparator", facing=towards.opposite(), mode=mode,
                      powered=False)


def torch() -> Block:
    return Block.make("minecraft:redstone_torch", lit=True)


def wall_torch(facing: Direction) -> Block:
    if not facing.is_horizontal:
        raise ValueError("wall torch facing must be horizontal")
    return Block.make("minecraft:redstone_wall_torch", facing=facing, lit=True)


def lever(face: str = "floor", facing: Direction = Direction.NORTH) -> Block:
    if face not in ("floor", "wall", "ceiling"):
        raise ValueError("face must be 'floor', 'wall', or 'ceiling'")
    return Block.make("minecraft:lever", face=face, facing=facing, powered=False)


def lamp() -> Block:
    return Block.make("minecraft:redstone_lamp", lit=False)


def block_of_redstone() -> Block:
    return Block.make("minecraft:redstone_block")


def observer(facing: Direction) -> Block:
    return Block.make("minecraft:observer", facing=facing, powered=False)


def piston(facing: Direction, sticky: bool = False) -> Block:
    name = "minecraft:sticky_piston" if sticky else "minecraft:piston"
    return Block.make(name, facing=facing, extended=False)


def button(face: str = "floor", facing: Direction = Direction.NORTH,
           material: str = "stone") -> Block:
    return Block.make(f"minecraft:{material}_button", face=face, facing=facing, powered=False)
