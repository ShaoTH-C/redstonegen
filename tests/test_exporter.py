from redstonegen.circuit import Circuit
from redstonegen.blocks import stone, repeater, Direction
from redstonegen.exporters.datapack import to_mcfunction, write_datapack


def test_mcfunction_relative_coords():
    c = Circuit()
    c.place(0, 0, 0, stone())
    c.place(1, 0, 0, repeater(Direction.EAST, delay=2))
    body = to_mcfunction(c)
    assert "setblock ~ ~ ~ minecraft:stone" in body
    assert "setblock ~1 ~ ~ minecraft:repeater[delay=2,facing=west," in body


def test_mcfunction_absolute_origin():
    c = Circuit()
    c.place(0, 0, 0, stone())
    c.place(2, 1, -1, stone())
    body = to_mcfunction(c, origin="100 64 -50")
    assert "setblock 100 64 -50 minecraft:stone" in body
    assert "setblock 102 65 -51 minecraft:stone" in body


def test_mcfunction_orders_low_y_first():
    c = Circuit()
    c.place(0, 1, 0, stone())
    c.place(0, 0, 0, stone())
    body = to_mcfunction(c)
    lines = body.strip().split("\n")
    assert lines[0].startswith("setblock ~ ~ ~")
    assert lines[1].startswith("setblock ~ ~1 ~")


def test_write_datapack(tmp_path):
    c = Circuit()
    c.place(0, 0, 0, stone())
    root = write_datapack(c, tmp_path / "dp", function_name="t")
    assert (root / "pack.mcmeta").exists()
    assert (root / "data" / "redstonegen" / "function" / "t.mcfunction").exists()
    assert (root / "data" / "redstonegen" / "functions" / "t.mcfunction").exists()
