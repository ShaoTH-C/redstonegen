from redstonegen.blocks import Block, Direction, comparator, dust, repeater, stone, wall_torch


def test_block_state_string_no_props():
    assert stone().state_string() == "minecraft:stone"


def test_block_state_string_sorted_props():
    b = Block.make("minecraft:repeater", facing=Direction.NORTH, delay=2)
    assert b.state_string() == "minecraft:repeater[delay=2,facing=north]"


def test_dust_no_props():
    assert dust().state_string() == "minecraft:redstone_wire"


def test_repeater_validates_delay():
    import pytest
    with pytest.raises(ValueError):
        repeater(Direction.NORTH, delay=0)
    with pytest.raises(ValueError):
        repeater(Direction.NORTH, delay=5)


def test_wall_torch_rejects_vertical():
    import pytest
    with pytest.raises(ValueError):
        wall_torch(Direction.UP)


def test_block_is_hashable():
    s = {stone(), stone(), dust()}
    assert len(s) == 2


def test_direction_offset_and_opposite():
    assert Direction.EAST.offset == (1, 0, 0)
    assert Direction.NORTH.opposite() == Direction.SOUTH


def test_diodes_face_their_input():
    assert repeater(Direction.EAST).props_dict()["facing"] == "west"
    assert comparator(Direction.NORTH).props_dict()["facing"] == "south"
