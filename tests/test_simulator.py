import pytest

from redstonegen import blocks
from redstonegen.blocks import Direction as D
from redstonegen.circuit import Circuit
from redstonegen.simulator import Simulator, Unstable, settled

LEVER = (-1, 0, 0)


def floor(length, width=1):
    c = Circuit().fill((-1, -1, 0), (length - 1, -1, width - 1), blocks.stone())
    return c.place(*LEVER, blocks.lever())


def run(c, on=True):
    sim = Simulator(c)
    sim.settle()
    sim.set(LEVER, on)
    sim.settle()
    return sim


def rest(c):
    sim = Simulator(c)
    sim.settle()
    return sim


def test_dust_reaches_15_blocks():
    c = floor(17).fill((0, 0, 0), (16, 0, 0), blocks.dust())
    sim = run(c)
    assert [sim.strength((x, 0, 0)) for x in range(17)] == [*range(15, 0, -1), 0, 0]


def test_torch_inverts_after_one_tick():
    c = floor(3).place(0, 0, 0, blocks.dust()).place(1, 0, 0, blocks.stone())
    c.place(2, 0, 0, blocks.wall_torch(D.EAST))
    sim = Simulator(c)
    assert sim.settle() == 0 and sim.read((2, 0, 0))
    sim.set(LEVER, True)
    assert sim.read((2, 0, 0))
    assert sim.settle() == 1 and not sim.read((2, 0, 0))


def test_torch_does_not_power_what_it_hangs_on():
    c = Circuit().place(0, 0, 0, blocks.lamp()).place(1, 0, 0, blocks.wall_torch(D.EAST))
    assert not rest(c).read((0, 0, 0))


def test_torch_powers_the_block_above_but_not_beside():
    c = Circuit().place(0, 0, 0, blocks.stone()).place(0, 1, 0, blocks.torch())
    c.place(0, 2, 0, blocks.stone()).place(0, 3, 0, blocks.dust())
    c.place(1, 1, 0, blocks.stone()).place(1, 2, 0, blocks.torch())
    sim = rest(c)
    assert sim.strength((0, 3, 0)) == 15
    assert sim.read((1, 2, 0)), "the stone beside the torch must stay unpowered"


def through_a_block(first, second):
    c = floor(4).place(0, 0, 0, blocks.dust()).place(1, 0, 0, first)
    return c.place(2, 0, 0, blocks.stone()).place(3, 0, 0, second)


def test_repeater_goes_through_a_block():
    sim = run(through_a_block(blocks.repeater(D.EAST), blocks.dust()))
    assert sim.strength((3, 0, 0)) == 15


def test_dust_does_not_go_through_a_block():
    sim = run(through_a_block(blocks.dust(), blocks.dust()))
    assert sim.strength((1, 0, 0)) == 14 and sim.strength((3, 0, 0)) == 0


def test_repeater_reads_a_block_powered_by_dust():
    assert run(through_a_block(blocks.dust(), blocks.repeater(D.EAST))).read((3, 0, 0))


def test_lamp_lights_beside_a_block_powered_by_dust():
    assert run(through_a_block(blocks.dust(), blocks.lamp())).read((3, 0, 0))


def test_dust_only_powers_what_it_points_at():
    c = floor(3, 2).fill((0, 0, 0), (1, 0, 0), blocks.dust())
    c.place(2, 0, 0, blocks.lamp()).place(1, 0, 1, blocks.lamp())
    sim = run(c)
    assert sim.read((2, 0, 0)) and not sim.read((1, 0, 1))


def test_dust_powers_the_block_below():
    c = floor(2).fill((0, 0, 0), (1, 0, 0), blocks.dust()).place(1, -1, 0, blocks.lamp())
    assert run(c).read((1, -1, 0))


def test_lone_dust_is_a_cross():
    c = Circuit().place(0, -1, 0, blocks.block_of_redstone()).place(0, 0, 0, blocks.dust())
    for d in (D.NORTH, D.EAST, D.SOUTH, D.WEST):
        c.place(*d.offset, blocks.lamp())
    sim = rest(c)
    assert all(sim.read(d.offset) for d in (D.NORTH, D.EAST, D.SOUTH, D.WEST))


def stairs(step_block):
    c = floor(2).place(0, 0, 0, blocks.dust())
    return c.place(1, 0, 0, step_block).place(1, 1, 0, blocks.dust())


def test_dust_climbs_a_block():
    assert run(stairs(blocks.stone())).strength((1, 1, 0)) == 14


def test_block_overhead_cuts_the_climb():
    assert run(stairs(blocks.stone()).place(0, 1, 0, blocks.stone())).strength((1, 1, 0)) == 0


def test_glass_carries_dust_up_but_not_down():
    glass = blocks.Block("minecraft:glass")
    assert run(stairs(glass)).strength((1, 1, 0)) == 14

    down = Circuit().place(0, 0, 0, glass).place(0, 1, 0, blocks.dust())
    down.place(-1, 0, 0, blocks.stone()).place(-1, 1, 0, blocks.lever())
    down.place(1, -1, 0, blocks.stone()).place(1, 0, 0, blocks.dust())
    sim = rest(down)
    sim.set((-1, 1, 0), True)
    assert sim.strength((0, 1, 0)) == 15 and sim.strength((1, 0, 0)) == 0


@pytest.mark.parametrize("delay", [1, 2, 3, 4])
def test_repeater_delay_and_refresh(delay):
    c = floor(18).fill((0, 0, 0), (14, 0, 0), blocks.dust())
    c.place(15, 0, 0, blocks.repeater(D.EAST, delay)).place(16, 0, 0, blocks.dust())
    sim = Simulator(c)
    sim.set(LEVER, True)
    assert sim.strength((14, 0, 0)) == 1
    assert sim.settle() == delay
    assert sim.strength((16, 0, 0)) == 15


def test_repeater_is_one_way():
    c = floor(3).place(0, 0, 0, blocks.dust()).place(1, 0, 0, blocks.repeater(D.WEST))
    sim = run(c.place(2, 0, 0, blocks.dust()))
    assert sim.strength((2, 0, 0)) == 0


def test_repeater_stretches_a_short_pulse():
    c = floor(2).place(0, 0, 0, blocks.dust()).place(1, 0, 0, blocks.repeater(D.EAST, 3))
    sim = Simulator(c)
    sim.set(LEVER, True)
    sim.tick()
    sim.set(LEVER, False)
    seen = []
    for _ in range(8):
        sim.tick()
        seen.append(sim.read((1, 0, 0)))
    assert seen == [False, True, True, True, False, False, False, False]


def test_dust_does_not_join_the_side_of_a_repeater():
    c = floor(3, 2).fill((0, 0, 0), (1, 0, 0), blocks.dust())
    c.place(1, 0, 1, blocks.repeater(D.EAST)).place(2, 0, 1, blocks.lamp())
    sim = run(c)
    assert not sim.read((1, 0, 1)) and not sim.read((2, 0, 1))


def test_powered_repeater_locks_its_neighbour():
    c = floor(3).place(0, 0, 0, blocks.dust()).place(1, 0, 0, blocks.repeater(D.EAST))
    c.place(2, 0, 0, blocks.dust())
    c.place(1, -1, 1, blocks.stone()).place(1, 0, 1, blocks.repeater(D.NORTH))
    c.place(1, -1, 2, blocks.stone()).place(1, 0, 2, blocks.lever())
    sim = Simulator(c)
    sim.set((1, 0, 2), True)
    sim.settle()
    sim.set(LEVER, True)
    sim.settle()
    assert not sim.read((1, 0, 0))
    sim.set((1, 0, 2), False)
    sim.settle()
    assert sim.read((1, 0, 0))


def test_lamp_is_on_at_once_and_off_after_two_ticks():
    c = floor(2).place(0, 0, 0, blocks.dust()).place(1, 0, 0, blocks.lamp())
    sim = Simulator(c)
    sim.set(LEVER, True)
    assert sim.read((1, 0, 0))
    sim.set(LEVER, False)
    sim.tick()
    assert sim.read((1, 0, 0))
    sim.tick()
    assert not sim.read((1, 0, 0))


def test_lever_powers_the_block_it_is_on():
    c = Circuit().place(0, 0, 0, blocks.stone()).place(0, 1, 0, blocks.lever())
    c.place(1, -1, 0, blocks.stone()).place(1, 0, 0, blocks.dust())
    sim = Simulator(c)
    sim.set((0, 1, 0), True)
    assert sim.strength((1, 0, 0)) == 15


def test_torch_feeding_itself_never_settles():
    c = Circuit().place(0, 0, 0, blocks.stone()).place(0, 1, 0, blocks.dust())
    c.place(1, 0, 0, blocks.wall_torch(D.EAST)).place(1, 1, 0, blocks.stone())
    with pytest.raises(Unstable):
        Simulator(c).settle()


def test_unknown_and_floating_blocks_are_refused():
    with pytest.raises(ValueError, match="no simulation rules"):
        Simulator(Circuit().place(0, 0, 0, blocks.observer(D.UP)))
    with pytest.raises(ValueError, match="no block to sit on"):
        Simulator(Circuit().place(0, 0, 0, blocks.dust()))


def test_settled_writes_the_resting_states():
    c = floor(3).place(0, 0, 0, blocks.dust()).place(1, 0, 0, blocks.stone())
    c.place(2, 0, 0, blocks.wall_torch(D.EAST)).place(2, 1, 0, blocks.lamp())
    out = settled(c)
    assert out.get(0, 0, 0).state_string() == (
        "minecraft:redstone_wire[east=side,north=none,power=0,south=none,west=side]")
    assert out.get(2, 1, 0).props_dict() == {"lit": "true"}
