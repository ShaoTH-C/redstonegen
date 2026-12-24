from importlib.util import find_spec
from pathlib import Path

from ..circuit import Circuit
from ..render import to_svg
from .datapack import to_mcfunction, write_datapack
from .litematic import write_litematic

__all__ = ["save", "to_mcfunction", "write_datapack", "write_litematic"]


def save(circuit: Circuit, folder: str | Path, name: str) -> list[Path]:
    folder = Path(folder)
    drawing = to_svg(circuit, name)
    written = [write_datapack(circuit, folder / "datapack", function_name=name)]
    if find_spec("litemapy"):
        written.append(write_litematic(circuit, folder / f"{name}.litematic", name=name))
    picture = folder / f"{name}.svg"
    picture.write_text(drawing, encoding="utf-8", newline="\n")
    return [*written, picture]
