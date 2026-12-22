import json
from pathlib import Path
from ..circuit import Circuit


def to_mcfunction(circuit: Circuit, origin: str = "~ ~ ~") -> str:
    if origin != "~ ~ ~":
        try:
            ox, oy, oz = (int(p) for p in origin.split())
        except ValueError as e:
            raise ValueError(
                f"origin must be '~ ~ ~' or three integers, got {origin!r}"
            ) from e
        coord_fn = lambda x, y, z: f"{ox + x} {oy + y} {oz + z}"
    else:
        coord_fn = _relative_coord

    lines = []
    sorted_blocks = sorted(circuit.blocks.items(),
                           key=lambda kv: (kv[0][1], kv[0][0], kv[0][2]))
    for (x, y, z), block in sorted_blocks:
        lines.append(f"setblock {coord_fn(x, y, z)} {block.state_string()}")
    return "\n".join(lines) + ("\n" if lines else "")


def _relative_coord(x: int, y: int, z: int) -> str:
    return f"{_rel(x)} {_rel(y)} {_rel(z)}"


def _rel(n: int) -> str:
    if n == 0:
        return "~"
    return f"~{n}" if n > 0 else f"~{n}"


def write_datapack(circuit: Circuit, out_dir: str | Path,
                   namespace: str = "redstonegen",
                   function_name: str = "build",
                   description: str = "RedstoneGen output",
                   pack_format: int = 48) -> Path:
    out_dir = Path(out_dir)
    body = to_mcfunction(circuit)

    for sub in ("function", "functions"):
        d = out_dir / "data" / namespace / sub
        d.mkdir(parents=True, exist_ok=True)
        (d / f"{function_name}.mcfunction").write_text(body, encoding="utf-8")

    meta = {"pack": {"pack_format": pack_format, "description": description}}
    (out_dir / "pack.mcmeta").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    return out_dir
