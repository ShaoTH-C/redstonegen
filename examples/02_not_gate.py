from pathlib import Path
from redstonegen.circuit import Circuit
from redstonegen import blocks
from redstonegen.gates import NOT
from redstonegen.exporters.datapack import write_datapack
from redstonegen.exporters.litematic import write_litematic

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "build" / "not_gate"


def build() -> Circuit:
    c = Circuit()
    c.merge(NOT())

    in_x, in_y, in_z = c.ports["in"]
    out_x, out_y, out_z = c.ports["out"]

    c.place(in_x - 1, in_y - 1, in_z, blocks.stone())
    c.place(in_x - 1, in_y,     in_z, blocks.lever(face="floor"))

    c.place(out_x + 1, out_y, out_z, blocks.lamp())

    return c


if __name__ == "__main__":
    c = build()
    OUT.mkdir(parents=True, exist_ok=True)

    dp = write_datapack(c, OUT / "datapack",
                        namespace="redstonegen", function_name="not_gate")
    print(f"datapack: {dp}")

    try:
        lite = write_litematic(c, OUT / "not_gate.litematic", name="not_gate")
        print(f"litematic: {lite}")
    except ImportError as e:
        print(f"(skipped litematic — {e})")

    print(f"size: {c.size()}, blocks: {len(c)}")
