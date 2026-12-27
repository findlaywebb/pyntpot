"""Painting a set butterfly from the drawing of its right wings: colour, strokes along the veins, scales, body and pin.

`Specimen` is one butterfly in the drawer. `paint_specimen` paints it in the order a miniaturist would: the shadow, each wing
washed, then hatched along its veins in a darker colour, then touched along them in body colour where the light catches
it, then the veins; and last the furry body, the feelers and the pin. The left wings are the right ones turned over, and each
wing is then `vary`-ed for itself, so no two match. A worn specimen has pieces out of its edges and its scales rubbed off.

It is a helper, not a picture.
"""

import dataclasses
from collections.abc import Callable, Sequence

import numpy as np
from form_kit import as_one_wash
from nature_kit import Patch, Plate, paint, soft_noise

from pyntpot.ink import (
    Colour,
    Handling,
    Looseness,
    Pen,
    PigmentLayer,
    Recipe,
    Selector,
    Shape,
    Sheet,
    Variation,
    WashOptions,
    blurred,
    drawing_layers,
    hatch,
    ink_lines,
    misfit,
    placed,
    select,
    vary,
    wash,
)

type Placer = Callable[[object], np.ndarray]
#: How far the edge of a colour strays from the drawing, and how much one wing differs from the other.
EDGE = Looseness(sway_px=1.5, sway_cell_px=46, tremor_px=0.35, tremor_cell_px=8)
PAIR = Variation(turn_deg=1.3, scale=0.012, stretch=0.012, form=0.010)
#: The way the light falls across every wing alike, in degrees: from the top left.
LIGHT = 48.0
#: A layer that says nothing of how much it hides is a density and a colour.
PLAIN = 2
#: A shadow fainter than this is wash alone: no stroke is laid so far out.
FAINT = 0.16
#: How wide a set butterfly is, in hundredths of a forewing.
SPAN = 196.0
#: Each kind of ground, by the class the drawing gives a wing: what it is washed with, what is hatched along its veins, and the light laid over it.
GROUNDS: dict[str, tuple[dict[str, float], str, str]] = {
    "red": ({"#a8412a": 0.92, "raw_sienna": 0.15}, "perylene_maroon", "#dd9a72"),
    "orange": ({"#dd7426": 0.95, "yellow_ochre": 0.12}, "burnt_sienna", "naples_yellow"),
    "copper": ({"#e2741a": 0.98, "quinacridone_rose": 0.05}, "burnt_sienna", "naples_yellow"),
    "black": ({"#33292a": 0.95, "burnt_sienna": 0.18}, "indigo", "#8a7a6e"),
    "yellow": ({"#ecd269": 0.90, "raw_sienna": 0.06}, "raw_sienna", "lead_white"),
    "sulphur": ({"#e6d640": 0.88, "sap_green": 0.05}, "#a08a2a", "lead_white"),
    "white": ({"#d9d3c4": 0.42, "yellow_ochre": 0.03}, "#9a927f", "titanium_white"),
    "cream": ({"#e6d9b4": 0.55, "yellow_ochre": 0.05}, "#a48f66", "lead_white"),
    "brown": ({"#5b4332": 0.92, "indigo": 0.12}, "indigo", "#a08a6c"),
    "blue": ({"#6474c8": 0.88, "ultramarine": 0.20}, "ultramarine", "#c9d6ee"),
}
#: How the thick colour of a wing dries, and what share of the scales of a fringe are dark.
THICK = WashOptions(wobble=0.9, dry=0.5, rim_px=3.0, gran=0.18, uneven=0.34, tooth=0.30)
DARK_FRINGE = 0.72
#: The parts of a wing that are dark, whatever its ground.
_DARK = ".dark, .dusk, .brown"


def _laid(cover: np.ndarray, strength: np.ndarray, sheet: Sheet, seed: int) -> np.ndarray:
    """A small wash as thick colour dries: crisp at its edge, a little darker there, and never level across."""
    rng = np.random.default_rng(seed)
    pool = float(rng.uniform(0.18, 0.42))
    return wash(cover, sheet, body=strength, pool=strength * pool, options=THICK)


def _washes(ground: str, shapes: Sequence[Shape]) -> Recipe:
    """Every part washed in its own colour, thicker towards the shade, its edge never quite the drawing's."""
    parts: dict[Selector, Handling] = {
        "*": Handling(
            fill=as_one_wash(_laid),
            stroke="none",
            body=(0.72, 1.0),
            toward_deg=LIGHT,
            loose_colour=EDGE,
        )
    }
    for colour in {shape.fill for shape in shapes if shape.fill is not None}:
        parts[_filled_in(colour)] = Handling(pigment={str(colour): 0.96})
    parts[".ground"] = Handling(pigment=GROUNDS[ground][0], body=(0.66, 1.0))
    parts[".moss"] = Handling(pigment={"#8f9a68": 0.55}, body=0.5)
    return Recipe(parts=parts)


def _filled_in(colour: Colour) -> Callable[[Shape], bool]:
    """What picks the shapes the drawing fills in a colour."""
    return lambda shape: shape.fill == colour


def _inked_in(colour: Colour) -> Callable[[Shape], bool]:
    """What picks the lines the drawing has in a colour."""
    return lambda shape: shape.stroke == colour


def _strokes(ground: str) -> Recipe:
    """The darker hatching: fine strokes along the veins, closer away from the light, and closer still on the dark parts."""
    along = Handling(
        fill="hatch",
        pigment=GROUNDS[ground][1],
        body=(0.25, 0.85),
        toward_deg=LIGHT,
        spacing_px=(2.3, 7.5),
        length_px=70,
        follow=".vein",
        brush=Pen.pointed(0.9),
        loose_colour=EDGE,
    )
    dark = dataclasses.replace(along, pigment="indigo", length_px=34)
    warm = dataclasses.replace(along, pigment="burnt_sienna", body=(0.05, 0.6), length_px=22)
    return Recipe(
        parts={
            "*": Handling(body=0, stroke="none"),
            ".cream, .scarlet, .orange": warm,
            ".ground": along,
            _DARK: dark,
        }
    )


def _lights(ground: str) -> Recipe:
    """The scales that catch the light: long fine touches of body colour along the veins, most at the top left of each wing."""
    light = Handling(
        fill="hatch",
        pigment=GROUNDS[ground][2],
        body=(1.0, 0.06),
        toward_deg=LIGHT,
        spacing_px=(2.4, 9.0),
        length_px=60,
        follow=".vein",
        brush=Pen.pointed(1.0),
        loose_colour=EDGE,
    )
    grey = dataclasses.replace(light, pigment="#a08b76", body=(0.8, 0.0), length_px=30)
    pale = dataclasses.replace(light, pigment="lead_white", body=(0.75, 0.05), length_px=24)
    return Recipe(
        parts={
            "*": Handling(body=0, stroke="none"),
            _DARK: grey,
            ".light, .cream, .white": pale,
            ".ground": light,
        }
    )


def _veined(shapes: Sequence[Shape]) -> Recipe:
    """The veins and the edge of the wing, each line in its own ink."""
    loose = Looseness(sway_px=0.9, sway_cell_px=60, tremor_px=0.3, ends_px=5)
    parts: dict[Selector, Handling] = {"*": Handling(fill="none", loose_line=loose)}
    for colour in {shape.stroke for shape in shapes if shape.stroke is not None}:
        parts[_inked_in(colour)] = Handling(ink=str(colour))
    parts[".vein"] = Handling(width=0.62)
    parts[".fringe"] = Handling(width=0.7)
    return Recipe(parts=parts)


@dataclasses.dataclass(frozen=True, kw_only=True)
class Specimen:
    """One butterfly in the drawer: which it is, where, how large, and how it has lasted.

    `span` is its width in pixels, `fur` the colours of the hairs on its body, from dark to light, and `bites` how many
    pieces are out of the edge of each wing. `raised` is how the setter left each wing, in degrees above where it is drawn: the left
    forewing, the right, the left hindwing and the right.
    """

    name: str
    at: tuple[float, float]
    span: float
    turn: float = 0.0
    raised: tuple[float, float, float, float] = (0.0, 0.0, 0.0, 0.0)
    fur: tuple[str, str, str] = ("#33261f", "#7a5a3e", "#b0906a")
    bites: int = 0
    seed: int = 1


def paint_specimen(
    plate: Plate, one: Specimen, wings: Sequence[Shape], home: tuple[float, float], units: float
) -> None:
    """Paint a butterfly whose right wings are drawn about `home`, `units` pixels to a hundredth of a forewing."""
    size = one.span / SPAN / units
    half = one.span * 0.56
    x, y = one.at
    patch = plate.patch(x - half, y - half * 0.98, x + half, y + half * 1.08)
    put = _wings(patch, one, wings, home, size * plate.sheet.scale)
    covers = {key: _cover(shapes[0], patch) for key, shapes in put.items()}
    if one.bites:
        for n, key in enumerate(put):
            covers[key] = covers[key] * _worn(put[key][0], patch, one, n)
    solid = [shapes[0].mask(w=patch.sheet.w, h=patch.sheet.h) for shapes in put.values()]
    _shadow(patch, np.max(list(covers.values()), axis=0), np.max(solid, axis=0), one)
    for n, (part, side) in enumerate(put):
        kept = covers[part, side]
        if part == "hind":
            over = put["fore", side][0].mask(w=patch.sheet.w, h=patch.sheet.h)
            kept = kept * (1 - over)
        kept = blurred(kept, 0.6 * patch.sheet.scale)
        _paint_wing(*_near(patch, put[part, side], kept), one, seed=one.seed * 31 + n)
    paint_body(plate, one, size * units)


def _wings(
    patch: Patch, one: Specimen, wings: Sequence[Shape], home: tuple[float, float], scale: float
) -> dict[tuple[str, str], list[Shape]]:
    """The four wings in place, the hind ones first, each a little unlike its fellow."""
    x, y = patch.inside(np.array([one.at]))[0]
    put = {}
    for part, first in (("hind", 2), ("fore", 0)):
        for side, flip in (("right", 1), ("left", -1)):
            turn = one.turn - flip * one.raised[first + (flip > 0)]
            whole = placed(wings, about=home, to=(x, y), scale=(flip * scale, scale), turn_deg=turn)
            shapes = [shape for thing in select(whole, f".{part}") for shape in thing]
            put[part, side] = vary(shapes, PAIR, seed=one.seed * 7 + flip)
    return put


def _near(
    patch: Patch, shapes: Sequence[Shape], kept: np.ndarray
) -> tuple[Patch, list[Shape], np.ndarray]:
    """One wing in a window of its own, cut from the butterfly's, with its shapes and its cover."""
    scale = patch.sheet.scale
    corner = np.array([patch.columns.start, patch.rows.start])
    ring = np.concatenate([np.asarray(line, float) for shape in shapes for line in shape.lines])
    (left, top), (right, foot) = ((end + corner) / scale for end in (ring.min(0), ring.max(0)))
    own = patch.plate.patch(left, top, right, foot)
    dx, dy = corner - (own.columns.start, own.rows.start)
    rows = slice(own.rows.start - patch.rows.start, own.rows.stop - patch.rows.start)
    columns = slice(own.columns.start - patch.columns.start, own.columns.stop - patch.columns.start)
    return own, placed(shapes, to=(float(dx), float(dy))), kept[rows, columns]


def _cover(shape: Shape, patch: Patch) -> np.ndarray:
    """The whole of a wing, and its fringe with it."""
    inside = shape.mask(w=patch.sheet.w, h=patch.sheet.h)
    return np.clip(blurred(inside, 2.2 * patch.sheet.scale) * 2.2, 0, 1)


def _paint_wing(
    patch: Patch, shapes: Sequence[Shape], kept: np.ndarray, one: Specimen, seed: int
) -> None:
    """One wing: washed, hatched, touched with body colour, and veined."""
    if one.bites:
        rubbed = (soft_noise(patch, 26, seed) > 0).astype(np.float32)
        kept = kept * (0.88 - 0.42 * blurred(rubbed, 5 * patch.sheet.scale))
    ground = next(kind for kind in shapes[0].classes if kind in GROUNDS)
    patches = 0.75 + 0.5 * soft_noise(patch, 34, seed + 5)
    for recipe, strength, covers in (
        (_washes(ground, shapes), 1.0, None),
        (_strokes(ground), 0.62 * patches, None),
        (_veined(shapes), 0.85, None),
        (_lights(ground), 0.60 * patches, 0.88),
    ):
        layers = drawing_layers(shapes, recipe, patch.sheet, seed=seed)
        patch.glaze([_held(layer, kept * strength, covers) for layer in layers])
    _fringe(patch, shapes, kept, seed)


def _held(layer: PigmentLayer, kept: np.ndarray, covers: float | None) -> PigmentLayer:
    """A layer laid only where the wing is, and as body colour if it covers."""
    density, colour = layer[0], layer[1]
    laid = np.clip(density * kept, 0, 1).astype(np.float32)
    if covers is None:
        return (laid, colour) if len(layer) == PLAIN else (laid, colour, layer[2])
    return laid, colour, covers


def _fringe(patch: Patch, shapes: Sequence[Shape], kept: np.ndarray, seed: int) -> None:
    """The fringe of the outer margin, scale by scale: dark ones and pale ones, lying outwards."""
    rng = np.random.default_rng(seed)
    scale = patch.sheet.scale
    middle = np.asarray(shapes[0].lines[0], float).mean(axis=0)
    for edge in (shape for shape in shapes if "fringe" in shape.classes):
        line = np.asarray(edge.lines[0], float)
        run = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(line, axis=0).T))])
        at = np.arange(0, run[-1], 1.15 * scale)
        at = at + rng.normal(0, 0.5 * scale, len(at))
        foot = np.stack([np.interp(at, run, line[:, axis]) for axis in (0, 1)], -1)
        out = (foot - middle) / np.hypot(*(foot - middle).T)[:, None]
        long = rng.uniform(1.0, 4.2, (len(at), 1)) * scale
        tips = foot + out * long + rng.normal(0, 0.9 * scale, foot.shape)
        hairs = [
            np.array([a - b * 2 * scale, a, c]) for a, b, c in zip(foot, out, tips, strict=True)
        ]
        dark = rng.random(len(hairs)) < DARK_FRINGE
        near = np.clip(blurred(kept, 5 * scale) * 3, 0, 1)
        for some, colour in ((dark, str(edge.stroke)), (~dark, "#e4d8c0")):
            drawn = ink_lines(
                [h for h, on in zip(hairs, some, strict=True) if on],
                Pen.pointed(0.9),
                patch.sheet,
                seed=seed,
            )
            patch.glaze([paint(drawn * near * 0.7, colour, 0.85)])


def _worn(wing: Shape, patch: Patch, one: Specimen, n: int) -> np.ndarray:
    """What a season has left of a wing: 1, and 0 where a piece is out of its edge."""
    rng = np.random.default_rng(one.seed * 13 + n)
    scale = patch.sheet.scale
    ring = np.asarray(wing.lines[0], float)
    middle = ring.mean(axis=0)
    far = np.hypot(*(ring - middle).T)
    body = np.hypot(*(ring - patch.inside(np.array([one.at]))[0]).T)
    outer = np.flatnonzero(body > np.quantile(body, 0.62))
    s = np.linspace(-1, 1, 9)
    out = []
    for at in rng.choice(outer, one.bites):
        inward = (middle - ring[at]) / far[at]
        aside = np.array([-inward[1], inward[0]])
        deep, wide = rng.uniform(10, 46) * scale, rng.uniform(5, 15) * scale
        jag = np.clip(1 - np.abs(s) ** 1.3 + rng.normal(0, 0.16, 9), 0, 1.2) * deep
        jag[[0, -1]] = -8 * scale
        out.append(ring[at] + s[:, None] * wide * aside + jag[:, None] * inward)
    corner = np.array([patch.columns.start, patch.rows.start])
    return 1 - patch.filled([(piece + corner) / scale for piece in out])


def _shadow(patch: Patch, cover: np.ndarray, solid: np.ndarray, one: Specimen) -> None:
    """The shadow on the lining: the wings stand clear of it, so it lies off to the right and below, and is soft."""
    scale = patch.sheet.scale
    across, down = round(one.span * 0.026 * scale), round(one.span * 0.034 * scale)
    fallen = np.zeros_like(cover)
    fallen[down:, across:] = cover[: cover.shape[0] - down, : cover.shape[1] - across]
    edge = blurred(misfit(fallen, miss_px=4.5, scale=scale, seed=one.seed), 0.8 * scale)
    deep = blurred(fallen, one.span * 0.012 * scale)
    tone = edge * (0.55 + 0.45 * deep) * (1 - solid)
    tone = np.clip(tone * (1 + 0.2 * soft_noise(patch, 50, one.seed)), 0, 1).astype(np.float32)
    brush_shadow(patch, tone, 0.34, one.seed)


def brush_shadow(patch: Patch, tone: np.ndarray, strength: float, seed: int) -> None:
    """A shadow as a miniaturist lays one: a thin grey wash, and fine strokes of a nearly dry brush over it, all one way."""
    scale = patch.sheet.scale
    brushed = np.clip((tone - FAINT) / (1 - FAINT), 0, 1).astype(np.float32)
    strokes = hatch(
        brushed,
        angle=0.86,
        spacing_px=(2.6 * scale, 5.5 * scale),
        length_px=24 * scale,
        seed=seed,
    )
    drawn = ink_lines(strokes, Pen.pointed(1.7), patch.sheet, seed=seed)
    soft = blurred(drawn, 0.9 * scale) * np.sqrt(brushed)
    laid = wash(
        np.clip(tone, 0, 1).astype(np.float32), patch.sheet, body=0.9, pool=0.34, options=THICK
    )
    patch.glaze([paint(laid * strength, "#6e6459"), paint(soft * strength * 0.80, "#4d463f")])


def paint_body(plate: Plate, one: Specimen, unit: float) -> None:
    """The body, hair by hair, the feelers with their clubs, and the pin through the thorax."""
    x, y = one.at
    turn = np.radians(one.turn)
    spin = np.array([[np.cos(turn), np.sin(turn)], [-np.sin(turn), np.cos(turn)]])

    def on(points: object) -> np.ndarray:
        """Points in hundredths of a forewing, on the plate."""
        return (np.asarray(points, float) * unit) @ spin + (x, y)

    patch = plate.patch(x - 42 * unit, y - 86 * unit, x + 42 * unit, y + 60 * unit)
    a = np.linspace(0, 2 * np.pi, 40, endpoint=False)
    thorax = np.stack([6.0 * np.cos(a), -5 + 12.5 * np.sin(a)], -1)
    head = np.stack([3.5 * np.cos(a), -19.4 + 3.0 * np.sin(a)], -1)
    down = np.linspace(0, 1, 24)
    waist = 3.9 * np.sin(np.pi * (0.24 + 0.76 * down)) ** 0.55 + 0.4
    sides = np.stack([waist, 6 + 40 * down], -1)
    belly = np.concatenate([sides, (sides * (-1, 1))[::-1]])
    base = np.max([patch.filled([on(part)]) for part in (belly, thorax, head)], axis=0)
    across, _ = patch.grid()
    solid = np.clip(0.75 + (across - x) / (9 * unit), 0.5, 1.0)
    fallen = blurred(patch.filled([on(belly) + 7, on(thorax) + 7]), 3 * patch.sheet.scale)
    patch.glaze(
        [paint(fallen * (1 - base) * 0.5, "#3f3830"), paint(base * solid * 0.95, one.fur[0])]
    )
    bow = np.linspace(-1, 1, 9)
    rings = [
        on(np.stack([bow * waist[k], 6 + 40 * down[k] + 1.3 * (1 - bow**2)], -1))
        for k in range(3, 23, 3)
    ]
    ringed = patch.inked(rings, Pen.pointed(max(0.45 * unit, 0.9)), seed=one.seed)
    patch.glaze([paint(ringed * 0.7, "indigo")])
    lit = np.clip(0.75 - (across - x) / (11 * unit), 0.15, 1.0)
    for n, colour in enumerate((one.fur[0], one.fur[1], one.fur[2], one.fur[0])):
        hairs = [on(hair) for hair in _hairs(waist, 300 - 40 * n, seed=one.seed + 900 + n)]
        drawn = patch.inked(hairs, Pen.pointed(max(0.2 * unit, 0.8)), seed=one.seed + n)
        patch.glaze([paint(drawn * (0.8 if n in (0, 3) else 0.75 * lit), colour, 0.9)])
    _feelers(patch, on, unit, one)
    _pin(patch, on)


def _hairs(waist: np.ndarray, count: int, seed: int) -> list[np.ndarray]:
    """The hairs of the thorax, which lie back over it, and some down the abdomen, in hundredths of a forewing."""
    rng = np.random.default_rng(seed)
    out = []
    for n in range(count):
        if n % 3:
            r, spot = np.sqrt(rng.random()), rng.uniform(0, 2 * np.pi)
            root = np.array([5.8 * r * np.cos(spot), -7 + 14 * r * np.sin(spot)])
        else:
            k = int(rng.integers(0, 14))
            root = np.array([rng.uniform(-0.9, 0.9) * waist[k], 6 + 40 * k / 23])
        way = np.array([root[0] * 0.16 + rng.normal(0, 0.25), 0.9]) * rng.uniform(1.8, 4.6)
        out.append(np.array([root, root + way / 2, root + way + (root[0] * 0.1, 0)]))
    return out


def _feelers(patch: Patch, on: Placer, unit: float, one: Specimen) -> None:
    """The antennae and their clubs, and the two eyes. A worn specimen has lost half of one."""
    lines: list[np.ndarray] = []
    clubs: list[np.ndarray] = []
    for flip in (-1, 1):
        broken = one.bites > 0 and flip > 0
        s = np.linspace(0, 0.42 if broken else 1.0, 14)
        line = np.stack(
            [flip * (1.4 + (24 + 3 * flip) * s + 3 * np.sin(np.pi * s)), -22 - 44 * s**0.9], -1
        )
        lines.append(on(line))
        if not broken:
            clubs.append(on(line[-1] + (line[-1] - line[-2]) * np.linspace(-0.5, 0.9, 5)[:, None]))
    thin = Pen.pointed(max(0.42 * unit, 1.1))
    club = dataclasses.replace(Pen.pointed(max(1.5 * unit, 2.4)), lift_px=2, lift_to=0.7)
    fallen = [line + one.span * np.array([0.03, 0.04]) for line in lines]
    soft = blurred(patch.inked(fallen, thin, seed=one.seed), 1.5 * patch.sheet.scale)
    patch.glaze([paint(soft * 0.3, "#57504a")])
    drawn = np.maximum(
        patch.inked(lines, thin, seed=one.seed), patch.inked(clubs, club, seed=one.seed)
    )
    patch.glaze([paint(drawn * 0.92, "#33271f")])
    eyes = [on(_oval(flip * 3.5, -20.6, 1.35, 1.7)) for flip in (-1, 1)]
    glint = [on(_oval(flip * 3.5 - 0.5, -21.4, 0.35, 0.35)) for flip in (-1, 1)]
    patch.glaze(
        [
            paint(patch.filled(eyes) * 0.95, "#1f1a18"),
            paint(patch.filled(glint) * 0.8, "chinese_white"),
        ]
    )


def _pin(patch: Patch, on: Placer) -> None:
    """A brass pin, its head a little nearer the eye than the thorax it goes through, and its shadow."""
    foot = on([[0, -6]])[0]
    top = foot + np.array([-9, -30])
    shade = foot + np.array([[0, 0], [22, 29], [52, 66]])
    fallen = blurred(patch.inked([shade], Pen.ruling(2.8), seed=1), 1.4 * patch.sheet.scale)
    patch.glaze([paint(fallen * 0.6, "#2f2722")])
    shaft = patch.inked([np.array([foot, top])], Pen.ruling(3.0), seed=2)
    light = patch.inked([np.array([foot, top]) - (0.8, 0)], Pen.ruling(1.0), seed=3)
    patch.glaze([paint(shaft, "#5c4a2c", 0.9), paint(light * 0.8, "naples_yellow")])
    rim = patch.filled([_oval(top[0] + 0.6, top[1] + 0.8, 8.4, 8.0)])
    knob = patch.filled([_oval(top[0] - 0.4, top[1] - 0.6, 6.9, 6.5)])
    patch.glaze([paint(rim, "#4d3a1c", 0.92), paint(knob * 0.95, "#b98f3e", 0.9)])
    glint = patch.filled([_oval(top[0] - 2.4, top[1] - 2.6, 2.1, 1.7)])
    patch.glaze([paint(glint * 0.9, "titanium_white")])


def _oval(x: float, y: float, across: float, down: float) -> np.ndarray:
    """An oval about a place, by its two half widths."""
    a = np.linspace(0, 2 * np.pi, 20, endpoint=False)
    return np.stack([x + across * np.cos(a), y + down * np.sin(a)], -1)
