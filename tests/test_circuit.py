from redstonegen.blocks import dust, stone
from redstonegen.circuit import Circuit


def test_place_and_get():
    c = Circuit()
    c.place(0, 0, 0, stone())
    assert c.get(0, 0, 0) == stone()
    assert c.get(1, 0, 0) is None


def test_bbox_and_size():
    c = Circuit()
    c.place(2, 3, -1, stone())
    c.place(-1, 0, 4, stone())
    assert c.bbox() == ((-1, 0, -1), (2, 3, 4))
    assert c.size() == (4, 4, 6)


def test_merge_with_offset_and_prefix():
    a = Circuit()
    a.place(0, 0, 0, stone()).set_port("p", 0, 0, 0)

    parent = Circuit()
    parent.merge(a, offset=(5, 0, 0), port_prefix="left_")
    parent.merge(a, offset=(10, 0, 0), port_prefix="right_")

    assert parent.get(5, 0, 0) == stone()
    assert parent.get(10, 0, 0) == stone()
    assert parent.ports["left_p"] == (5, 0, 0)
    assert parent.ports["right_p"] == (10, 0, 0)


def test_normalize_shifts_to_origin():
    c = Circuit()
    c.place(5, 2, 7, dust())
    c.place(8, 2, 7, dust())
    c.set_port("in", 5, 2, 7)
    c.normalize()
    assert c.bbox() == ((0, 0, 0), (3, 0, 0))
    assert c.ports["in"] == (0, 0, 0)


def test_fill():
    c = Circuit()
    c.fill((0, 0, 0), (2, 0, 1), stone())
    assert len(c) == 6
    assert c.get(1, 0, 1) == stone()
