"""A godwit on the mud in pen and wash, as a naturalist leaves one in the corner of a sheet.

`study` paints the bird of `godwit_form` on a piece of the page: pencil to find it, a red wash worked wet, a drop of
colour for each dark feather with the paper left for its edge, and the pen last, which stops where a line would say nothing.

It is a helper, not a picture.
"""

import dataclasses
import math
from collections.abc import Callable, Sequence

import numpy as np
from godwit_form import (
    BILL,
    BODY,
    EYE,
    LEGS,
    RED,
    TOES,
    Feather,
    curve,
    feathers,
    streaks,
    tuft_lines,
    tufts,
)
from painting_kit import layer
from PIL import Image, ImageDraw

from pyntpot.ink import (
    Looseness,
    PaperStyle,
    Pen,
    PigmentLayer,
    Sheet,
    WashOptions,
    WetWash,
    composite,
    filled,
    ink_lines,
    ramp,
    redraw_line,
    rgb,
    wash,
)

INK, GRAPHITE = "#2a1e17", "#6d6a69"
#: The room there is round the bird, in its units: left, top, right and bottom.
ROOM = (60.0, 440.0, 1120.0, 560.0)
#: How many times finer than the page the feathers are laid out.
_FINE = 3
#: A feather longer than this, in the bird's units, has more notches than two.
_LONG = 110.0
#: A piece of a feather's edge with no more points than this is not drawn.
_SHORT = 5
#: A dry brush of colour: crisp, with a dark rim.
_CRISP = WashOptions(rim_px=3.0, gran=0.22, uneven=0.45, tooth=0.30, wobble=2.0, dry=2.4)


@dataclasses.dataclass(frozen=True)
class Place:
    """Where the bird stands on its piece of the page: how many full-size pixels one of its units is, and that piece's paper."""

    sheet: Sheet
    unit: float

    def put(self, points: object) -> np.ndarray:
        """Places of the bird as render pixels of the piece."""
        return (np.asarray(points, np.float64) + ROOM[:2]) * self.unit * self.sheet.scale

    def mask(self, *shapes: np.ndarray) -> np.ndarray:
        """The piece's pixels that some shapes cover."""
        return filled([self.put(shape) for shape in shapes], w=self.sheet.w, h=self.sheet.h)

    def near(
        self, at: tuple[float, float], reach: tuple[float, float], turn: float = 0.0
    ) -> np.ndarray:
        """A soft round patch, 1 in the middle, whose reach along and across is in the bird's units."""
        y, x = np.mgrid[: self.sheet.h, : self.sheet.w].astype(np.float32)
        cx, cy = self.put(at)
        k, a = self.unit * self.sheet.scale, math.radians(turn)
        u = ((x - cx) * math.cos(a) + (y - cy) * math.sin(a)) / (reach[0] * k)
        v = ((y - cy) * math.cos(a) - (x - cx) * math.sin(a)) / (reach[1] * k)
        return np.exp(-(u * u + v * v))

    def inked(
        self, lines: Sequence[np.ndarray], pen: Pen, seed: int, how: Looseness | None = None
    ) -> np.ndarray:
        """Lines of the bird drawn with a pen, as loosely as is said."""
        k = self.sheet.scale
        full = [self.put(line) / k for line in lines if len(line) > 1]
        loose = (
            [part for line in full for part in redraw_line(line, how, seed=seed)] if how else full
        )
        return ink_lines([line * k for line in loose], pen, self.sheet, seed=seed)


def piece(unit: float, scale: float, seed: int) -> Place:
    """A piece of cold-pressed paper with room for a bird whose units are so many full-size pixels."""
    w, h = (round((ROOM[n] + ROOM[n + 2]) * unit * scale) for n in (0, 1))
    sheet = Sheet(w=w, h=h, gran_px=3.5, seed=seed, kind="cold", scale=scale, damp=0.12)
    return Place(sheet, unit)


def study(page: np.ndarray, on: Place, style: PaperStyle, seed: int) -> np.ndarray:
    """A piece of the page with the bird painted and drawn on it."""
    laid = _pencil(on, seed)
    page = _covered(page, laid * 0.75, GRAPHITE)
    page = composite(_mud(on, seed) + _reds(on, seed), page, style)
    worn = feathers(seed)
    page = composite(_dark(on, worn, seed) + _shade(on), page, style)
    return _covered(page, _pen(on, worn, seed), INK)


def _covered(page: np.ndarray, density: np.ndarray, colour: str) -> np.ndarray:
    """The page with ink or graphite on it."""
    return page + (rgb(colour) - page) * density[..., None]


def _oval(
    at: tuple[float, float], a: float, b: float, turn: float, goes: tuple[float, float]
) -> np.ndarray:
    """A stretch of an oval, as a hand swings one to find a form."""
    t = np.linspace(*goes, 60) * math.tau
    c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    grow = 1 + 0.03 * (t - t[0]) / math.tau
    x, y = a * grow * np.cos(t), b * grow * np.sin(t)
    return np.stack([at[0] + c * x - s * y, at[1] + s * x + c * y], 1)


def _pencil(on: Place, seed: int) -> np.ndarray:
    """What the bird was found with: two ovals, the way it leans, and the line it stands on."""
    lines = [
        _oval((596, 4), 262, 138, 14, (0.05, 1.32)),
        _oval((320, -288), 66, 58, -8, (0.3, 1.5)),
        np.array([(1010, 62), (700, -34), (436, -132)]),
        np.array([(372, -270), (150, -222), (-24, -184)]),
        np.array([(604, 118), (594, 240), (554, 420)]),
        np.array([(300, 404), (560, 398), (860, 392)]),
        np.array([(330, -210), (332, -60), (424, 104)]),
    ]
    loose = Looseness(
        sway_px=1.6, sway_cell_px=70, tremor_px=0.25, ends_px=14, again=0.5, again_px=2.6
    )
    return on.inked(lines, dataclasses.replace(Pen.pencil(1.7), ink=0.5), seed, loose)


def _reds(on: Place, seed: int) -> list[PigmentLayer]:
    """The first washes, worked wet: red below and buff above, darker colour let in under the breast."""
    red = on.mask(curve(RED, closed=True), *tufts())
    back = on.mask(curve(BODY, closed=True)) * (1 - red)
    wet = WetWash(on.sheet, tilt=(0.02, 0.05), seed=seed)
    # Thinner where the light falls, on the breast and the cheek.
    lit = 1 - 0.62 * on.near((372, -30), (34, 96), 16) - 0.35 * on.near((300, -262), (40, 26))
    wet.fill(red, {"raw_sienna": 0.24 * lit, "burnt_sienna": 0.24 * lit}, water=0.8)
    wet.wait(0.07)
    low = (
        on.near((570, 96), (190, 36), 6)
        + 0.8 * on.near((374, -170), (22, 80), -14)
        + 0.6 * on.near((790, 72), (90, 16), -14)
    )
    wet.fill(
        ramp(low, 0.25, 0.6) * red, {"burnt_sienna": 0.34, "perylene_maroon": 0.06}, water=0.35
    )
    first = wet.dry()
    wet.fill(
        ramp(on.near((330, -330), (46, 15), 16), 0.3, 0.6) * red,
        {"burnt_sienna": 0.24, "indigo": 0.14},
        water=0.5,
    )
    first += wet.dry()
    wet.fill(back, {"raw_sienna": 0.13, "burnt_sienna": 0.05}, water=0.7)
    wet.wait(0.1)
    wet.fill(on.near((590, 24), (190, 30), 12) * back, {"paynes_grey": 0.18}, water=0.4)
    second = wet.dry()
    bill = on.mask(np.concatenate([curve(BILL[0]), curve(BILL[1])[::-1]]))
    x = np.mgrid[: on.sheet.h, : on.sheet.w][1].astype(np.float32)
    along = (x - on.put((18, 0))[0]) / (on.put((262, 0))[0] - on.put((18, 0))[0])
    pink, tip = np.clip(along, 0, 1) ** 1.6, 1 - ramp(along, 0.30, 0.86)
    paints = (
        ("quinacridone_rose", 0.20 * pink),
        ("raw_sienna", 0.42 * pink),
        ("indigo", 0.12 + 0.68 * tip),
    )
    return [
        *first,
        *second,
        *(
            layer(wash(bill, on.sheet, body=much, pool=0.05, options=_CRISP), name)
            for name, much in paints
        ),
    ]


def _laid_out(on: Place, worn: Sequence[Feather]) -> tuple[np.ndarray, np.ndarray]:
    """Which feather each fine pixel shows, from 1, and how dark its paint is there: what lies nearer the head covers what is behind."""
    size = on.sheet.w * _FINE, on.sheet.h * _FINE
    whose, dark = Image.new("I", size), Image.new("L", size)
    draw, tone = ImageDraw.Draw(whose), ImageDraw.Draw(dark)

    def shape(points: np.ndarray) -> list[tuple[float, float]]:
        return [(float(x), float(y)) for x, y in on.put(points) * _FINE]

    rng = np.random.default_rng(5)
    for n, feather in enumerate(worn, start=1):
        draw.polygon(shape(feather.outline()), fill=n)
        tone.polygon(shape(feather.outline()), fill=0)
        deep = {"scapular": 235, "covert": 120, "tertial": 175, "primary": 240, "tail": 0}[
            feather.kind
        ]
        inner = {"covert": 0.74, "tertial": 0.84, "scapular": 0.90}.get(feather.kind, 0.95)
        tone.polygon(shape(feather.outline(inner)), fill=round(deep * feather.dark))
        if feather.kind in ("scapular", "tertial"):
            _notched(tone, shape, feather, rng)
        if feather.kind == "tail":
            for up in np.arange(0.2, 0.86, 0.13):
                bar = feather.at(
                    np.array([up, up + 0.07, up + 0.07, up]),
                    np.array([-1, -1, 1, 1]) * feather.wide * 0.42,
                )
                tone.polygon(shape(bar), fill=110)
    return np.asarray(whose), np.asarray(dark, np.float32) / 255


def _notched(
    tone: ImageDraw.ImageDraw,
    shape: Callable[[np.ndarray], list[tuple[float, float]]],
    feather: Feather,
    rng: np.random.Generator,
) -> None:
    """The pale notches that bite into the edges of a dark feather, one side and the other."""
    count = 2 if feather.long < _LONG else 6
    for up in np.linspace(0.50, 0.86, count) + rng.normal(0, 0.03, count):
        for side in (-1, 1):
            half = 0.5 * feather.wide * side
            wide = min(5.0 / feather.long, 0.09)
            deep = 0.60 if feather.kind == "scapular" else 0.42
            tooth = feather.at(
                np.array([up - wide, up, up + wide]), np.array([1.1, deep, 1.1]) * half
            )
            tone.polygon(shape(tooth), fill=0)


def _brought_down(field: np.ndarray, on: Place) -> np.ndarray:
    """A fine field at the piece's own size."""
    return field.reshape(on.sheet.h, _FINE, on.sheet.w, _FINE).mean(axis=(1, 3)).astype(np.float32)


def _dark(on: Place, worn: Sequence[Feather], seed: int) -> list[PigmentLayer]:
    """A touch of dark in the middle of each feather, and the streaks of the crown and the nape."""
    _, fine = _laid_out(on, worn)
    tone = _brought_down(fine, on)
    cover = np.clip(tone * 4, 0, 1)
    body = np.divide(tone, np.maximum(cover, 1e-3))
    brown = wash(cover, on.sheet, body=0.55 * body, pool=0.16, options=_CRISP)
    cold = wash(cover, on.sheet, body=0.62 * body, pool=0.18, options=_CRISP)
    warm = wash(
        on.mask(*[f.outline() for f in worn if f.kind == "scapular"]),
        on.sheet,
        body=0.17,
        pool=0.0,
        options=_CRISP,
    )
    return [layer(warm, "raw_sienna"), layer(brown, "burnt_sienna"), layer(cold, "indigo")]


def _shade(on: Place) -> list[PigmentLayer]:
    """The shadow that makes it round: under the wing, along the belly, behind the cheek."""
    body = on.mask(curve(BODY, closed=True))
    dark = (
        0.34 * on.near((640, 122), (210, 24), 0)
        + 0.26 * on.near((600, 74), (170, 14), 8)
        + 0.20 * on.near((398, -190), (18, 80), -20)
    )
    return [layer(wash(body, on.sheet, body=dark, pool=0.0, options=_CRISP), "paynes_grey")]


def _mud(on: Place, seed: int) -> list[PigmentLayer]:
    """Wet mud under its feet: a few level pulls of a wide brush, and the bird's own dull shape in the shine."""
    rng = np.random.default_rng(seed + 7)
    pulls = []
    for n in range(7):
        middle, reach = 590 + rng.normal(0, 60), rng.uniform(120, 330) * (1 - 0.07 * n)
        x = np.linspace(-1, 1, 24)
        y = 402 + 15 * n + rng.normal(0, 4) + 3 * np.sin(2.2 * x + n) + rng.normal(0, 0.8, 24)
        half = (
            rng.uniform(3.5, 8)
            * np.clip(1.25 - np.abs(x) ** 3, 0.12, 1)
            * (1 + 0.2 * rng.normal(0, 1, 24))
        )
        along = middle + reach * x
        pulls.append(
            np.concatenate([np.stack([along, y - half], 1), np.stack([along, y + half], 1)[::-1]])
        )
    cover = on.mask(*pulls)
    wet = WetWash(on.sheet, seed=seed + 3)
    dry = np.clip(
        0.30 + 0.45 * on.near((880, 450), (190, 200)) + 0.3 * on.near((300, 470), (120, 200)), 0, 1
    )
    wet.fill(cover, {"raw_sienna": 0.12, "paynes_grey": 0.17}, dryness=dry)
    wet.wait(0.05)
    under = (
        on.near((600, 440), (90, 26))
        + 0.6 * on.near((552, 407), (40, 8))
        + 0.6 * on.near((662, 384), (34, 8))
    )
    wet.fill(ramp(under, 0.3, 0.7) * (cover > 0), {"burnt_sienna": 0.16, "indigo": 0.18}, water=0.4)
    return wet.dry()


def _pen(on: Place, worn: Sequence[Feather], seed: int) -> np.ndarray:
    """The lines: round the bird where it turns from the light, round each feather that shows, the bill, the legs and the eye."""
    fine = dataclasses.replace(Pen.pointed(1.5), ink=0.86, dip_px=700)
    firm = dataclasses.replace(Pen.pointed(2.2), ink=0.92, dip_px=900)
    loose = Looseness(
        sway_px=0.8, sway_cell_px=60, tremor_px=0.2, pull_px=150, pull_gap_px=8, ends_px=8
    )
    round_it = curve(BODY, closed=True)
    n = len(round_it)
    parts = [
        round_it[round(a * n) : round(b * n)]
        for a, b in ((0.0, 0.24), (0.27, 0.43), (0.50, 0.71), (0.78, 0.86), (0.89, 1.0))
    ]
    laid = on.inked(parts, firm, seed, loose)
    laid = np.maximum(laid, on.inked(_edges(on, worn), fine, seed + 1))
    bill = [curve(BILL[0]), curve(BILL[1]), curve([(240, -270), (150, -231), (70, -207)])]
    laid = np.maximum(laid, on.inked(bill, firm, seed + 2))
    laid = np.maximum(laid, _legs(on, seed) * (1 - on.mask(curve(BODY, closed=True), *tufts())))
    laid = np.maximum(laid, on.inked([*streaks(seed), *tuft_lines()], fine, seed + 4))
    return np.maximum(laid, _eye(on))


def _edges(on: Place, worn: Sequence[Feather]) -> list[np.ndarray]:
    """The edge of each feather where nothing lies over it, and the shafts of the long ones."""
    whose, _ = _laid_out(on, worn)
    lines = []
    for n, feather in enumerate(worn, start=1):
        for line in (_tip(feather), feather.at(np.linspace(0.45, 0.96, 12), np.zeros(12))):
            smooth = curve(line, each=6)
            x, y = (on.put(smooth) * _FINE).astype(int).T
            around = [
                whose[
                    np.clip(y + dy, 0, whose.shape[0] - 1), np.clip(x + dx, 0, whose.shape[1] - 1)
                ]
                == n
                for dx, dy in ((-3, 0), (3, 0), (0, -3), (0, 3))
            ]
            seen = np.any(around, axis=0)
            runs = np.split(np.arange(len(smooth)), np.flatnonzero(np.diff(seen.astype(int))) + 1)
            lines += [smooth[run] for run in runs if seen[run[0]] and len(run) > _SHORT]
    return lines


def _tip(feather: Feather) -> np.ndarray:
    """The edge of a feather's farther half: the nearer one is always under others."""
    line = curve(feather.outline(), each=4)
    return line[round(0.24 * len(line)) : round(0.76 * len(line))]


def _legs(on: Place, seed: int) -> np.ndarray:
    """The legs and the toes: two edges filled between, a knob at each joint, and the scales of the shank."""
    pen = dataclasses.replace(
        Pen.pointed(5.0), lift_px=3, lift_to=0.8, vary=0.2, swell=0.2, ink=0.93
    )
    toe = dataclasses.replace(Pen.pointed(4.2), lift_px=16, lift_to=0.3, ink=0.93)
    bones, toes = [], []
    for thigh, joint, foot in LEGS:
        bones += [np.array([thigh, joint]), np.array([joint, foot])]
        bones.append(np.array([np.subtract(joint, (3, 9)), np.add(joint, (2, 9))]))
    for at, each in TOES:
        for long, way in each:
            a = math.radians(way)
            mid = np.add(at, (0.55 * long * math.cos(a), 0.55 * long * math.sin(a) - 3))
            toes.append(curve([at, mid, np.add(at, (long * math.cos(a), long * math.sin(a)))]))
    widths = [
        np.array([1.25, 1.05, 1.0]),
        np.array([1.0, 0.82, 0.9]),
        np.array([1.0, 1.25, 1.0]),
    ] * len(LEGS)
    laid = ink_lines([on.put(line) for line in bones], pen, on.sheet, seed=seed, widths=widths)
    return np.maximum(
        laid, ink_lines([on.put(line) for line in toes], toe, on.sheet, seed=seed + 1)
    )


def _eye(on: Place) -> np.ndarray:
    """The eye: black, and the light in it is the paper."""
    y, x = np.mgrid[: on.sheet.h, : on.sheet.w].astype(np.float32)
    k = on.unit * on.sheet.scale
    cx, cy = on.put(EYE)
    ball = np.clip(8.5 * k - np.hypot(x - cx, (y - cy) * 1.06) + 0.5, 0, 1)
    light = np.clip(2.6 * k - np.hypot(x - cx + 2.8 * k, y - cy + 2.8 * k) + 0.5, 0, 1)
    return (ball * (1 - 0.9 * light)).astype(np.float32)
