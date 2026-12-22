from pathlib import Path
from redstonegen.circuit import Circuit
from redstonegen import blocks
from redstonegen.exporters.datapack import write_datapack
from redstonegen.exporters.litematic import write_litematic

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "build" / "lever_lamp"


def build() -> Circuit:
    c = Circuit()
    c.place(0, 0, 0, blocks.lamp())
    c.place(0, 1, 0, blocks.lever(face="floor"))
    return c


if __name__ == "__main__":
    c = build()
    OUT.mkdir(parents=True, exist_ok=True)

    dp = write_datapack(c, OUT / "datapack",
                        namespace="redstonegen", function_name="lever_lamp")
    print(f"datapack: {dp}")

    try:
        lite = write_litematic(c, OUT / "lever_lamp.litematic", name="lever_lamp")
        print(f"litematic: {lite}")
    except ImportError as e:
        print(f"(skipped litematic — {e})")
