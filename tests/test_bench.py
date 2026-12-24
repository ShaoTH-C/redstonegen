import pytest

from redstonegen import Circuit, blocks, truth_table
from redstonegen.bench import on_bench
from redstonegen.blocks import Direction
from redstonegen.wire import wire


@pytest.mark.parametrize("corners", [
    [(9, 0, 0)], [(9, 4, 0)],
    [(5, 0, 4)], [(5, 4, 4)],
    [(5, 0, 4), (1, 0, 4)], [(5, 0, 4), (1, 4, 4)],
    [(5, 0, -4)], [(5, 4, -4)],
])
def test_lamp_lights_at_the_end_of_a_wire(corners):
    c = Circuit()
    wire(c, [(0, 0, 0), (5, 0, 0), *corners])
    c.set_port("in", 0, 0, 0).set_port("out", *corners[-1])
    assert truth_table(on_bench(c, ["in"], ["out"]), ["in"], ["out"]) == {(0,): (0,), (1,): (1,)}


@pytest.mark.parametrize("d", [d for d in Direction if d.is_horizontal])
def test_lamp_goes_in_front_of_a_repeater(d):
    c = Circuit().place(0, -1, 0, blocks.stone()).place(0, 0, 0, blocks.repeater(d)).set_port("out", 0, 0, 0)
    assert on_bench(c, [], ["out"]).port("out") == d.offset


def test_no_place_for_a_lamp():
    c = Circuit()
    wire(c, [(0, 0, 0), (4, 0, 0)])
    with pytest.raises(ValueError, match="no free side where out"):
        on_bench(c.set_port("out", 2, 0, 0), [], ["out"])
