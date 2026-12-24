import json
import re
from pathlib import Path

from ..circuit import Circuit

# Java 1.21 and 26.4.1
OLDEST, NEWEST = 48, 129
# 1.21.8, the last to read supported_formats
LAST_OLD_STYLE = 81

MAX_COMMANDS = 65536
MAX_FILL = 32768

NEEDS_SUPPORT = ("_wire", "_torch", "repeater", "comparator", "lever", "_button")


def to_mcfunction(circuit: Circuit, origin: str = "~ ~ ~", clear: bool = False) -> str:
    # full blocks go first, the parts that sit on them would drop as items
    if origin == "~ ~ ~":
        def at(p):
            return " ".join(f"~{n or ''}" for n in p)
    else:
        try:
            ox, oy, oz = map(int, origin.split())
        except ValueError:
            raise ValueError(f"origin must be '~ ~ ~' or three whole numbers, not {origin!r}") from None

        def at(p):
            return f"{ox + p[0]} {oy + p[1]} {oz + p[2]}"

    def order(item):
        (x, y, z), block = item
        return block.name.endswith(NEEDS_SUPPORT), y, x, z

    lines = [f"fill {at(a)} {at(b)} minecraft:air" for a, b in _boxes(circuit)] if clear else []
    lines += [f"setblock {at(p)} {block.state_string()}"
              for p, block in sorted(circuit, key=order)]
    if len(lines) > MAX_COMMANDS:
        raise ValueError(f"{len(lines)} commands, but the game stops a function after {MAX_COMMANDS}")
    return "".join(line + "\n" for line in lines)


def _boxes(circuit: Circuit):
    (x0, y0, z0), (x1, y1, z1) = circuit.bbox()
    width = max(1, MAX_FILL // (z1 - z0 + 1))
    for y in range(y1, y0 - 1, -1):
        for x in range(x0, x1 + 1, width):
            yield (x, y, z0), (min(x + width - 1, x1), y, z1)


def write_datapack(circuit: Circuit, out_dir: str | Path, namespace: str = "redstonegen",
                   function_name: str = "build", description: str = "Made with redstonegen") -> Path:
    for name in (namespace, function_name):
        if not re.fullmatch("[a-z0-9_.-]+", name):
            raise ValueError(f"names can only have a-z, 0-9, _, - and ., not {name!r}")

    (x0, y0, z0), _ = circuit.bbox()
    depth = circuit.size()[2]
    placed = Circuit().merge(circuit, (2 - x0, -y0, -z0 - depth // 2))

    out_dir = Path(out_dir)
    folder = out_dir / "data" / namespace / "function"
    folder.mkdir(parents=True, exist_ok=True)
    body = to_mcfunction(placed, clear=True)
    (folder / f"{function_name}.mcfunction").write_text(body, encoding="utf-8", newline="\n")

    pack = {
        "description": description,
        "pack_format": OLDEST,
        "supported_formats": [OLDEST, LAST_OLD_STYLE],
        "min_format": OLDEST,
        "max_format": NEWEST,
    }
    meta = json.dumps({"pack": pack}, indent=2) + "\n"
    (out_dir / "pack.mcmeta").write_text(meta, encoding="utf-8", newline="\n")
    return out_dir
