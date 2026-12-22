from pathlib import Path
from ..circuit import Circuit


def write_litematic(circuit: Circuit, path: str | Path,
                    name: str = "circuit",
                    author: str = "RedstoneGen",
                    description: str = "Generated circuit") -> Path:
    try:
        from litemapy import Schematic, Region, BlockState
    except ImportError as e:
        raise ImportError(
            "litemapy is required for .litematic export. "
            "Install with: pip install litemapy"
        ) from e

    if not circuit.blocks:
        raise ValueError("circuit is empty — nothing to export")

    (x0, y0, z0), (x1, y1, z1) = circuit.bbox()
    width = x1 - x0 + 1
    height = y1 - y0 + 1
    length = z1 - z0 + 1

    region = Region(x0, y0, z0, width, height, length)
    schematic = Schematic(name=name, author=author, description=description)
    schematic.regions[name] = region

    for (x, y, z), block in circuit.blocks.items():
        bs = BlockState(block.name, **block.props_dict())
        region[x - x0, y - y0, z - z0] = bs

    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    schematic.save(str(path))
    return path
