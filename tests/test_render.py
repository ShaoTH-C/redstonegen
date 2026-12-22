import re
import xml.etree.ElementTree as ET

from redstonegen import Circuit, blocks
from redstonegen.bench import on_bench
from redstonegen.gates import XOR
from redstonegen.render import LAMP_OFF, LAMP_ON, to_svg
from redstonegen.simulator import Simulator

SVG = "{http://www.w3.org/2000/svg}"


def draw(on):
    sim = Simulator(on_bench(XOR(), ["in_a", "in_b"], ["out"]))
    sim.set("in_a", on)
    sim.settle()
    return to_svg(sim.snapshot(), "xor")


def test_lamp_color_follows_the_state():
    lit, dark = f"r{LAMP_ON[1][1:]}", f"r{LAMP_OFF[1][1:]}"
    assert f'class="{lit}"' in draw(True) and f'class="{dark}"' not in draw(True)
    assert f'class="{dark}"' in draw(False) and f'class="{lit}"' not in draw(False)


def test_everything_is_inside_the_picture():
    root = ET.fromstring(draw(True))
    x, y, width, height = map(float, root.get("viewBox").split())
    styled = set(re.findall(r"\.(\w+){", root.find(f"{SVG}style").text))
    paths = root.findall(f"{SVG}path")
    assert len(paths) > 100
    for path in paths:
        assert path.get("class") in styled
        px, py = map(float, re.match(r"M([-\d.]+),([-\d.]+)l", path.get("d")).groups())
        assert x <= px <= x + width and y <= py <= y + height


def test_hidden_faces_are_left_out():
    cube = Circuit().fill((0, 0, 0), (2, 2, 2), blocks.stone())
    assert to_svg(cube).count("<path") == 3 * 9
