from pathlib import Path
from redstonegen.adders import full_adder
from redstonegen.exporters.datapack import write_datapack
from redstonegen.exporters.litematic import write_litematic

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "build" / "full_adder"


if __name__ == "__main__":
    c = full_adder()
    OUT.mkdir(parents=True, exist_ok=True)

    print(f"size: {c.size()}, blocks: {len(c)}")
    print(f"ports: {sorted(c.ports.keys())}")

    dp = write_datapack(c, OUT / "datapack",
                        namespace="redstonegen", function_name="full_adder")
    print(f"datapack: {dp}")

    try:
        lite = write_litematic(c, OUT / "full_adder.litematic", name="full_adder")
        print(f"litematic: {lite}")
    except ImportError as e:
        print(f"(skipped litematic — {e})")
