from graphlib import TopologicalSorter

import pytest
from readers import read_function

from redstonegen.__main__ import main
from redstonegen.blocks import lamp
from redstonegen.builds import BUILDS, check
from redstonegen.simulator import Simulator


@pytest.mark.parametrize("name", BUILDS)
def test_every_build_is_right(name):
    build = BUILDS[name](2)
    assert check(build) == (2 ** len(build.inputs),) * 2
    assert {build.circuit.blocks[build.circuit.port(p)] for p in build.outputs} == {lamp()}


@pytest.mark.parametrize("name", BUILDS)
def test_no_loops(name):
    sim = Simulator(BUILDS[name](4).circuit)
    graph = {net: {q for p in cells for q in sim.feeds[p]} for net, cells in sim.nets.items()}
    for p, sources in sim.inputs.items():
        graph[p] = {sim.net_of.get(q, q) for q in (*sources, *sim.locks.get(p, ()))}
    TopologicalSorter(graph).prepare()


def test_check_notices_a_wrong_circuit():
    build = BUILDS["and"](4)
    build.expected = lambda a, b: (a | b,)
    assert check(build) == (2, 4)


def test_adder_command(tmp_path, capsys):
    assert main(["adder", "--bits", "2", "--on", "a0", "b0", "--out", str(tmp_path)]) == 0
    assert "simulated all 32 inputs, 32 right" in capsys.readouterr().out
    world = read_function((tmp_path / "datapack/data/redstonegen/function/adder.mcfunction").read_text())
    lit = [p for p, b in world.items() if b.name == "minecraft:redstone_lamp" and dict(b.properties)["lit"] == "true"]
    assert len(lit) == 1
    assert (tmp_path / "adder.svg").read_text().startswith("<svg")


def test_widest_adder():
    assert check(BUILDS["adder"](32), limit=8) == (8, 8)


def test_bad_arguments(capsys):
    with pytest.raises(SystemExit):
        main(["adder", "--on", "a9"])
    assert "no lever a9" in capsys.readouterr().err
    with pytest.raises(SystemExit):
        main(["adder", "--bits", "0"])
