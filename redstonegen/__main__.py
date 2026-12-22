import argparse
import sys
from pathlib import Path

from .builds import BUILDS, check
from .exporters import save
from .simulator import Simulator


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="redstonegen", description="Build a redstone circuit, check it and write the files.")
    parser.add_argument("name", choices=BUILDS, help="what to build")
    parser.add_argument("--bits", type=int, default=4, help="width of the adder (default 4)")
    parser.add_argument("--on", nargs="+", default=[], metavar="LEVER",
                        help="levers that start switched on, for example a0 b2 cin")
    parser.add_argument("--out", type=Path, help="output folder (default build/<name>)")
    args = parser.parse_args(argv)
    if not 1 <= args.bits <= 32:
        parser.error("--bits must be between 1 and 32")

    build = BUILDS[args.name](args.bits)
    unknown = [name for name in args.on if name not in build.inputs]
    if unknown:
        parser.error(f"no lever {unknown[0]}, there is {' '.join(build.inputs)}")

    right, tried = check(build)
    everything = tried == 2 ** len(build.inputs)
    print(f"{args.name}: {len(build.circuit)} blocks, {' x '.join(map(str, build.circuit.size()))}")
    print(f"simulated {'all' if everything else 'a sample of'} {tried} inputs, {right} right")
    if right < tried:
        return 1

    sim = Simulator(build.circuit)
    for name in args.on:
        sim.set(name, True)
    sim.settle()
    for path in save(sim.snapshot(), args.out or Path("build") / args.name, args.name.replace("-", "_")):
        print(f"wrote {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
