from html import escape
from itertools import accumulate
from math import cos, radians

from .blocks import Block, Direction
from .circuit import Circuit
from .simulator import FULL, Simulator, step

UNIT = 20
SPREAD = cos(radians(30))
STROKE = 'stroke-width=".6" stroke-linejoin="round"'

COLORS = {
    "stone": "#c3c6cc",
    "smooth_stone": "#d2d4d8",
    "glass": "#dcebf0",
    "redstone_block": "#c0281c",
    "white_concrete": "#f2f1ec",
    "black_concrete": "#34373f",
    "light_blue_concrete": "#6fb3dc",
    "orange_concrete": "#ef9b4f",
    "lime_concrete": "#9ac468",
    "yellow_concrete": "#f0cb52",
}
DUST_OFF, DUST_LOW, DUST_HIGH = "#6b3a3a", "#a3281f", "#ff3b1f"
WOOD, IRON = "#7a5c3e", "#8d9199"
TORCH_ON, TORCH_OFF = "#ff5a2a", "#5a3230"
LAMP_ON, LAMP_OFF = ("#ffd15c", "#fff0b8"), ("#7d5a3c", "#93704e")
INK, LETTERS = "#7d8590", 26


def mix(a: str, b: str, t: float) -> str:
    pairs = ((int(a[i:i + 2], 16), int(b[i:i + 2], 16)) for i in (1, 3, 5))
    return "#" + "".join(f"{round(p + (q - p) * t):02x}" for p, q in pairs)


def shade(color: str, light: float) -> str:
    return mix("#1c1f26", color, light)


class Canvas:
    def __init__(self):
        self.shapes = []

    def face(self, color: str, *corners) -> None:
        points = tuple((round((x + z) * SPREAD * UNIT, 1), round(((z - x) / 2 - y) * UNIT, 1))
                       for x, y, z in corners)
        self.shapes.append((color, points))

    def box(self, lo, hi, color: str, top=True, west=True, south=True, inset=None) -> None:
        (x0, y0, z0), (x1, y1, z1) = lo, hi
        m = 0.2
        if top:
            self.face(color, (x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1))
            if inset:
                self.face(inset, (x0 + m, y1, z0 + m), (x1 - m, y1, z0 + m),
                          (x1 - m, y1, z1 - m), (x0 + m, y1, z1 - m))
        if west:
            self.face(shade(color, .84), (x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0))
            if inset:
                self.face(shade(inset, .9), (x0, y0 + m, z0 + m), (x0, y0 + m, z1 - m),
                          (x0, y1 - m, z1 - m), (x0, y1 - m, z0 + m))
        if south:
            self.face(shade(color, .68), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1))
            if inset:
                self.face(shade(inset, .78), (x0 + m, y0 + m, z1), (x1 - m, y0 + m, z1),
                          (x1 - m, y1 - m, z1), (x0 + m, y1 - m, z1))


def _path(points) -> str:
    (x, y), *rest = points
    out = f"M{x:g},{y:g}l"
    for nx, ny in rest:
        out += f"{nx - x:.3g},{ny - y:.3g} "
        x, y = nx, ny
    return out.rstrip() + "z"


def _paint(color: str | None) -> str:
    return f"fill:{color};stroke:{shade(color, .8)}" if color else "fill:none;stroke:none"


def _draw(circuit: Circuit) -> list:
    kind = Simulator(circuit).kind
    canvas = Canvas()
    for p, block in sorted(circuit, key=lambda item: (item[0][2] - item[0][0] + item[0][1], item[0][1])):
        if kind.get(p) in FULL:
            _full(canvas, p, block, kind)
        elif p in kind:
            PARTS[kind[p]](canvas, p, block)
    return canvas.shapes


def to_svg(circuit: Circuit, title: str = "Redstone circuit") -> str:
    return animate([(circuit, 1, "")], title)


def animate(steps: list[tuple[Circuit, float, str]], title: str = "Redstone circuit") -> str:
    # steps: (snapshot, seconds, caption), all of the same circuit
    circuits, seconds, captions = zip(*steps)
    *starts, total = accumulate(seconds, initial=0)
    frames = [_draw(circuit) for circuit in circuits]
    names, rules, body = {}, [], []

    def look(colors) -> str:
        if colors not in names:
            rule = _paint(colors[0])
            if len(set(colors)) == 1:
                name = f"r{colors[0][1:]}"
            else:
                name = f"a{len(names)}"
                rule += f";animation:{name} {total:g}s step-end infinite"
                cuts = (f"{100 * t / total:.4g}%{{{_paint(c)}}}"
                        for t, c, before in zip(starts, colors, ("", *colors)) if c != before)
                rules.append(f"@keyframes {name}{{{''.join(cuts)}}}")
            names[colors] = name
            rules.append(f".{name}{{{rule}}}")
        return names[colors]

    for layer in zip(*frames, strict=True):
        for points in dict.fromkeys(points for _, points in layer):
            colors = tuple(color if at == points else None for color, at in layer)
            body.append(f'<path class="{look(colors)}" d="{_path(points)}"/>')

    xs, ys = zip(*(point for shapes in frames for _, points in shapes for point in points))
    x0, y0, x1, y1 = min(xs) - UNIT, min(ys) - UNIT, max(xs) + UNIT, max(ys) + UNIT
    left, bottom = x1 - UNIT - 0.6 * LETTERS * max(map(len, captions)), y1 - UNIT
    for words in dict.fromkeys(captions):
        if words:
            colors = tuple(INK if caption == words else None for caption in captions)
            body.append(f'<text class="{look(colors)}" x="{left:.0f}" y="{bottom:.0f}">{escape(words)}</text>')
    if any(captions):
        rules.append(f"text{{font:600 {LETTERS}px ui-monospace,Consolas,monospace;stroke-width:0}}")
    if len(steps) > 1:
        rules.append("@media(prefers-reduced-motion:reduce){*{animation:none!important}}")

    view = f"{x0:.0f} {y0:.0f} {x1 - x0:.0f} {y1 - y0:.0f}"
    return "\n".join([
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{view}" role="img" {STROKE}>',
        f"<title>{escape(title)}</title>", f"<style>{''.join(rules)}</style>", *body, "</svg>", ""])


def _full(canvas: Canvas, p, block: Block, kind) -> None:
    x, y, z = p
    hidden = {d: kind.get(step(p, d)) in FULL for d in (Direction.UP, Direction.WEST, Direction.SOUTH)}
    inset = None
    if kind[p] == "lamp":
        color, inset = LAMP_ON if ("lit", "true") in block.properties else LAMP_OFF
    else:
        color = COLORS.get(block.name.removeprefix("minecraft:"), "#b9bcc4")
    canvas.box(p, (x + 1, y + 1, z + 1), color, top=not hidden[Direction.UP],
               west=not hidden[Direction.WEST], south=not hidden[Direction.SOUTH], inset=inset)


def _dust(canvas: Canvas, p, block: Block) -> None:
    x, y, z = p
    props = block.props_dict()
    power = int(props.get("power", 0))
    color = mix(DUST_LOW, DUST_HIGH, power / 15) if power else DUST_OFF
    y += 0.03
    a, b = 0.36, 0.64
    arms = {d: props.get(d, "none") for d in ("north", "east", "south", "west")}
    x0, x1 = (0 if arms["west"] != "none" else a), (1 if arms["east"] != "none" else b)
    z0, z1 = (0 if arms["north"] != "none" else a), (1 if arms["south"] != "none" else b)
    if (x0, x1) != (a, b) or (z0, z1) == (a, b):
        canvas.face(color, (x + x0, y, z + a), (x + x1, y, z + a), (x + x1, y, z + b), (x + x0, y, z + b))
    if (z0, z1) != (a, b):
        canvas.face(color, (x + a, y, z + z0), (x + b, y, z + z0), (x + b, y, z + z1), (x + a, y, z + z1))
    if arms["east"] == "up":
        canvas.face(color, (x + 1, y, z + a), (x + 1, y, z + b), (x + 1, y + 1, z + b), (x + 1, y + 1, z + a))
    if arms["north"] == "up":
        canvas.face(color, (x + a, y, z), (x + b, y, z), (x + b, y + 1, z), (x + a, y + 1, z))


def _torch(canvas: Canvas, p, block: Block) -> None:
    x, y, z = p[0] + 0.5, p[1], p[2] + 0.5
    props = block.props_dict()
    if "facing" in props:
        dx, _, dz = Direction(props["facing"]).offset
        x, y, z = x - dx * 0.34, y + 0.2, z - dz * 0.34
    _stick(canvas, x, y, z, props.get("lit") == "true")


def _stick(canvas: Canvas, x, y, z, lit: bool, height: float = 0.42) -> None:
    r = 0.09
    canvas.box((x - r, y, z - r), (x + r, y + height, z + r), WOOD, top=False)
    r = 0.14
    canvas.box((x - r, y + height, z - r), (x + r, y + height + 0.24, z + r), TORCH_ON if lit else TORCH_OFF)


def _repeater(canvas: Canvas, p, block: Block) -> None:
    x, y, z = p
    props = block.props_dict()
    canvas.box(p, (x + 1, y + 0.14, z + 1), "#dfe0e3")
    dx, _, dz = Direction(props["facing"]).offset
    lit = props.get("powered") == "true"
    spots = [-0.3, 0.02 + 0.09 * (int(props.get("delay", 1)) - 1)]
    spots = [(x + 0.5 + dx * s, z + 0.5 + dz * s) for s in spots]
    for sx, sz in sorted(spots, key=lambda s: s[1] - s[0]):
        _stick(canvas, sx, y + 0.14, sz, lit, height=0.1)


def _lever(canvas: Canvas, p, block: Block) -> None:
    x, y, z = p[0] + 0.5, p[1], p[2] + 0.5
    on = block.props_dict()["powered"] == "true"
    canvas.box((x - 0.3, y, z - 0.2), (x + 0.3, y + 0.2, z + 0.2), IRON)
    lean = 0.3 if on else -0.3
    r = 0.07
    canvas.face(WOOD, (x - r, y + 0.2, z + r), (x + r, y + 0.2, z + r),
                (x + lean + r, y + 0.85, z + r), (x + lean - r, y + 0.85, z + r))
    canvas.box((x + lean - 0.11, y + 0.8, z - 0.11), (x + lean + 0.11, y + 1.0, z + 0.11),
               TORCH_ON if on else "#a9876a")


PARTS = {"dust": _dust, "torch": _torch, "repeater": _repeater, "lever": _lever}
