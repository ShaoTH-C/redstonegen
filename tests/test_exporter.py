import json
from pathlib import Path

import pytest
from readers import read_function, read_litematic

from redstonegen import blocks
from redstonegen.blocks import Direction, repeater, stone
from redstonegen.builds import BUILDS
from redstonegen.circuit import Circuit
from redstonegen.exporters import save
from redstonegen.exporters.datapack import MAX_COMMANDS, to_mcfunction, write_datapack
from redstonegen.exporters.litematic import write_litematic
from redstonegen.simulator import Simulator, settled

STATES = json.loads((Path(__file__).parent / "block_states.json").read_text())


@pytest.fixture(scope="module", params=BUILDS)
def circuit(request):
    return settled(BUILDS[request.param](4).circuit)


def corner_at(circuit, x, y, z):
    (x0, y0, z0), _ = circuit.bbox()
    return Circuit().merge(circuit, (x - x0, y - y0, z - z0)).blocks


def test_mcfunction_relative_coords():
    c = Circuit()
    c.place(0, 0, 0, stone())
    c.place(1, 0, 0, repeater(Direction.EAST, delay=2))
    c.place(-3, 0, 12, stone())
    body = to_mcfunction(c)
    assert "setblock ~ ~ ~ minecraft:stone\n" in body
    assert "setblock ~1 ~ ~ minecraft:repeater[delay=2,facing=west," in body
    assert "setblock ~-3 ~ ~12 minecraft:stone\n" in body


def test_mcfunction_absolute_origin():
    c = Circuit()
    c.place(0, 0, 0, stone())
    c.place(2, 1, -1, stone())
    body = to_mcfunction(c, origin="100 64 -50")
    assert "setblock 100 64 -50 minecraft:stone" in body
    assert "setblock 102 65 -51 minecraft:stone" in body
    with pytest.raises(ValueError, match="three whole numbers"):
        to_mcfunction(c, origin="100 64")


def test_function_rebuilds_the_circuit(circuit, tmp_path):
    root = write_datapack(circuit, tmp_path / "pack", function_name="it")
    text = (root / "data/redstonegen/function/it.mcfunction").read_text()
    world = read_function(text, origin=(100, 64, -7))
    assert world == corner_at(circuit, 102, 64, -7 - circuit.size()[2] // 2)


def test_support_is_there_before_the_part_on_it(circuit):
    placed = set()
    mount = Simulator(circuit).mount
    for line in to_mcfunction(circuit).splitlines():
        (p,) = read_function(line)
        assert p not in mount or mount[p] in placed, line
        placed.add(p)


def test_exported_world_is_at_rest(circuit):
    sim = Simulator(Circuit(read_function(to_mcfunction(circuit))))
    assert sim.settle() == 0
    assert sim.snapshot().blocks == circuit.blocks


def test_every_state_exists_in_the_game(circuit):
    parts = [blocks.dust(), blocks.torch(), blocks.lamp(), blocks.lever("wall"), blocks.button(),
             blocks.block_of_redstone(), blocks.observer(Direction.UP), blocks.piston(Direction.UP, sticky=True),
             blocks.piston(Direction.DOWN), blocks.comparator(Direction.EAST, "subtract")]
    for block in {*circuit.blocks.values(), *parts}:
        for key, value in block.properties:
            assert value in STATES[block.name][key], block


def test_states_leave_nothing_to_defaults(circuit):
    for block in set(circuit.blocks.values()):
        assert set(block.props_dict()) == set(STATES[block.name]), block


def test_pack_mcmeta(tmp_path):
    root = write_datapack(Circuit().place(0, 0, 0, stone()), tmp_path)
    pack = json.loads((root / "pack.mcmeta").read_text())["pack"]
    assert (pack["min_format"], pack["max_format"]) == (48, 129)
    assert pack["supported_formats"] == [48, 81] and pack["pack_format"] == 48


@pytest.mark.parametrize("name", ["MyAdder", "my adder", "gates/adder", ""])
def test_names_with_other_characters_are_refused(name, tmp_path):
    c = Circuit().place(0, 0, 0, stone())
    with pytest.raises(ValueError, match="a-z, 0-9"):
        write_datapack(c, tmp_path, function_name=name)
    with pytest.raises(ValueError, match="a-z, 0-9"):
        write_datapack(c, tmp_path, namespace=name)
    assert not list(tmp_path.iterdir())


def test_save_leaves_nothing_behind_when_it_fails(tmp_path):
    with pytest.raises(ValueError, match="no simulation rules"):
        save(Circuit().place(0, 0, 0, blocks.observer(Direction.UP)), tmp_path, "it")
    assert not list(tmp_path.iterdir())


def test_big_clears_are_split_and_long_functions_refused():
    wide = Circuit().place(0, 0, 0, stone()).place(299, 1, 199, stone())
    text = to_mcfunction(wide, clear=True)
    assert text.count("fill ") == 4
    assert read_function(text) == wide.blocks

    huge = Circuit().fill((0, 0, 0), (MAX_COMMANDS, 0, 0), stone())
    with pytest.raises(ValueError, match="commands"):
        to_mcfunction(huge)


def test_litematic_read_by_our_own_decoder(circuit, tmp_path):
    pytest.importorskip("litemapy")
    root, world = read_litematic(write_litematic(circuit, tmp_path / "it.litematic", name="it"))
    assert world == corner_at(circuit, 0, 0, 0)
    assert root["MinecraftDataVersion"] == 3953
    assert root["Metadata"]["TotalBlocks"] == len(circuit)
    assert tuple(root["Metadata"]["EnclosingSize"][k] for k in "xyz") == circuit.size()


def test_litematic_read_by_litemapy(circuit, tmp_path):
    litemapy = pytest.importorskip("litemapy")
    path = write_litematic(circuit, tmp_path / "it.litematic", name="it")
    region = litemapy.Schematic.load(str(path)).regions["it"]
    world = {p: blocks.Block.make(region[p].id, **dict(region[p].properties()))
             for p in region.block_positions() if region[p].id != "minecraft:air"}
    assert world == corner_at(circuit, 0, 0, 0)


def test_empty_circuit_has_no_litematic(tmp_path):
    pytest.importorskip("litemapy")
    with pytest.raises(ValueError, match="empty"):
        write_litematic(Circuit(), tmp_path / "x.litematic")
