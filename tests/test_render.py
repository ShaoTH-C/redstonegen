import re
import xml.etree.ElementTree as ET

from redstonegen import Circuit, blocks
from redstonegen.bench import on_bench
from redstonegen.gates import XOR
from redstonegen.render import LAMP_OFF, LAMP_ON, animate, to_svg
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


def film():
    sim = Simulator(on_bench(XOR(), ["in_a", "in_b"], ["out"]))
    sim.settle()
    steps = [(sim.snapshot(), 1, "0 & 0")]
    sim.set("in_a", True)
    sim.settle()
    return [*steps, (sim.snapshot(), 3, "1 & 0")]


def test_animation_changes_colors_on_time():
    svg = animate(film())
    assert re.search(rf"@keyframes \w+{{0%{{fill:{LAMP_OFF[1]};[^}}]+}}25%{{fill:{LAMP_ON[1]};[^}}]+}}}}", svg)
    assert " 4s step-end infinite" in svg


def test_animation_draws_only_what_moves_twice():
    steps = film()
    still, moving = to_svg(steps[0][0]).count("<path"), animate(steps).count("<path")
    assert moving == still + 4  # one lever: handle and knob


def test_captions_take_turns():
    root = ET.fromstring(animate(film()))
    style = root.find(f"{SVG}style").text
    first, second = root.findall(f"{SVG}text")
    assert (first.text, second.text) == ("0 & 0", "1 & 0")
    assert f"@keyframes {first.get('class')}{{0%{{fill:#" in style
    assert f"@keyframes {second.get('class')}{{0%{{fill:none" in style
