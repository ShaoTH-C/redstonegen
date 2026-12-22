from pathlib import Path

from ..circuit import Circuit

DATA_VERSION = 3953  # Java 1.21, newer versions upgrade it on load


def write_litematic(circuit: Circuit, path: str | Path, name: str = "circuit",
                    author: str = "redstonegen", description: str = "") -> Path:
    from litemapy import BlockState, Region, Schematic

    if not circuit.blocks:
        raise ValueError("nothing to export, the circuit is empty")
    (x0, y0, z0), _ = circuit.bbox()
    region = Region(0, 0, 0, *circuit.size())
    for (x, y, z), block in circuit:
        region[x - x0, y - y0, z - z0] = BlockState(block.name, **block.props_dict())

    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    Schematic(name=name, author=author, description=description, regions={name: region},
              mc_version=DATA_VERSION).save(str(path))
    return path
