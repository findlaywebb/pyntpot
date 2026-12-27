"""The gaps in the belt of asteroids: thirty thousand of them in a stippled quarter turn about the Sun.

The Sun is at the lower left and each dot is one asteroid, as far from it as its orbit is on the average. The
dots run round in the order the asteroids were numbered, from the first at the foot, on the level line, to
the last at the top: the angle is that order and no direction in the sky. A dot is larger for a
brighter asteroid, and so the dots shrink as they go round, because the large ones were found first.

Daniel Kirkwood saw in 1866 that they keep clear of certain distances. An asteroid there would go round in a
simple share of Jupiter's year, and Jupiter would pull it the same way again and again. Those distances are
struck with a compass in red ink, and are worked out from Jupiter's own. Under the level line the asteroids
at each distance are counted, a pair of pen strokes for each hundredth of the Earth's distance from the Sun.

At three turns to two of Jupiter's the same pull holds them together, and there the Hildas are.

The orbits are JPL's; `astronomy.toml` says where they are. It takes `size=`, the picture's width in
pixels. Run it with `uv run python examples/pictures/asteroid_gaps.py out/`; it writes
`out/asteroid-gaps.png`.
"""

import dataclasses
import math
from pathlib import Path

import numpy as np
from observatory_kit import Folio, bowed, dots
from painting_kit import paint_from_command

from pyntpot.ink import Looseness, Pen, WashOptions, filled, redraw_line, ruled, wash
from pyntpot.letters import Align, Setting, paragraph

#: The picture's width and height in pixels.
SIZE, TALL = 3300, 2820
SEED = 1866
DATA = Path(__file__).parent / "data" / "astronomy" / "asteroids.npz"
#: Where the Sun is, and pixels to the Earth's distance from it.
SUN, UNIT = np.array([356.0, 2286.0]), 540.0
#: Each planet's mean distance, in the Earth's, and the angles its orbit is drawn between.
PLANETS = {
    "Mercury": (0.387, -4, 97),
    "Venus": (0.723, -4, 97),
    "the Earth": (1.0, -4, 97),
    "Mars": (1.524, -4, 97),
    "Jupiter": (5.203, -4, 36),
}
#: The gaps: how many times an asteroid there goes round while Jupiter goes round how many.
GAPS = ((3, 1), (5, 2), (7, 3), (2, 1))
#: On which side of its red line each gap is lettered under the count, and how far over.
LOW: dict[str, tuple[Align, float]] = {
    "3 : 1": ("middle", 0),
    "5 : 2": ("end", 14),
    "7 : 3": ("start", -14),
    "2 : 1": ("middle", 0),
}
#: The bands of the wash, each from one distance to another, clear of the gaps.
BANDS = ((2.13, 2.482), (2.522, 2.808), (2.846, 2.942), (2.976, 3.258))
FOOT_WORDS = (
    "Each dot is one asteroid, at its mean distance from the Sun. They run round in the order they were numbered, from the first at the foot to "
    "the last at the top, and no direction in the sky is meant. The brighter are larger. In red, where one would go round 3 times to Jupiter's once, "
    "5 to 2, 7 to 3 and 2 to 1. The scale is in the Earth's distance from the Sun, and the strokes under it are the count."
)
#: A red ink, thin and pooled.
RED_INK = ("#c25a3c", "#8d2a1c")
#: How deep the longest stroke of the count is, and how wide each is counted, in the Earth's distance.
DEEPEST, STEP = 236.0, 0.01


@dataclasses.dataclass(frozen=True)
class Belt:
    """The asteroids in the order of their numbers: how far each is from the Sun, and its magnitude."""

    number: np.ndarray
    far: np.ndarray
    bright: np.ndarray


def _round(distance: float, start: float, stop: float) -> np.ndarray:
    """A compass stroke about the Sun, between two angles in degrees up from the level line."""
    a = np.radians(np.linspace(start, stop, max(int(abs(stop - start) * 4), 8)))
    return SUN + distance * UNIT * np.stack([np.cos(a), -np.sin(a)], 1)


def _gap(times: int, turns: int) -> float:
    """How far from the Sun an asteroid is that goes round so often to Jupiter's turns: Kepler's third law."""
    return float(PLANETS["Jupiter"][0] * (turns / times) ** (2 / 3))


def _compass(page: Folio) -> Folio:
    """The orbits of the planets, and the gaps in red."""
    loose = Looseness(sway_px=0.45, sway_cell_px=260, pull_px=1500, pull_gap_px=4)
    orbits = [_round(*orbit) for orbit in PLANETS.values()]
    strokes = [s for line in orbits for s in redraw_line(line, loose, seed=1)]
    page = page.ink(strokes, dataclasses.replace(Pen.ruling(1.7), skip=0.1), seed=1, body=0.75)
    struck = [_round(_gap(*gap), 0, 92.6) for gap in GAPS]
    # Each is let fall through the count to its name, where the strokes are short.
    for gap in GAPS:
        x = SUN[0] + UNIT * _gap(*gap)
        struck.append(np.array([[x, SUN[1]], [x, SUN[1] + DEEPEST + 22]]))
    red = [s for line in struck for s in redraw_line(line, loose, seed=2)]
    nib = dataclasses.replace(Pen.ruling(1.9), dip_px=2600, drain=0.5, skip=0.1)
    return page.ink(red, nib, ink=RED_INK, seed=2)


def _tint(page: Folio, far: np.ndarray) -> Folio:
    """A thin wash between one gap and the next, each band brushed by itself, darker where more asteroids are."""
    k = page.sheet.scale
    loose = Looseness(shift_px=3, sway_px=5, sway_cell_px=210, tremor_px=0.8)
    # The sheet is nearly dry, so that a band ends crisply and with a rim.
    dry = dataclasses.replace(page.sheet, damp=0.15)
    layers = []
    for n, (near, off) in enumerate(BANDS):
        first, last = -0.4 + 0.5 * (n % 2), 90.6 + 0.7 * (n % 3)
        ring = np.concatenate([_round(near, first, last), _round(off, last, first)])
        edge = redraw_line(np.concatenate([ring, ring[:1]]), loose, seed=30 + n)[0]
        cover = filled([edge * k], w=page.sheet.w, h=page.sheet.h)
        crowd = ((far > near) & (far < off)).sum() / (off - near) / 60_000
        body = 0.17 * crowd * (0.15 + 1.7 * page.noise((170, 420), 40 + n))
        options = WashOptions(rim_px=4, gran=0.35, uneven=0.4)
        laid = wash(cover, dry, body=body, pool=0.16, options=options)
        layers.append((laid, "#a07a48", 0.1))
    return page.glaze(layers)


def _belt(page: Folio, belt: Belt) -> Folio:
    """The asteroids, dot by dot over their wash."""
    far, bright = belt.far, belt.bright
    turn = np.radians(90 * belt.number / belt.number[-1])
    places = SUN + UNIT * far[:, None] * np.stack([np.cos(turn), -np.sin(turn)], 1)
    rng = np.random.default_rng(SEED)
    radius = (1.12 + 10.5 * 10 ** (-(bright - 3.2) / 5.6)) * np.exp(rng.normal(0, 0.17, len(far)))
    # A stippler fills a patch and goes on to the next, so the ink runs low by patches and not by numbers.
    across, up = (np.floor((places + rng.normal(0, 26, places.shape)) / 150)).T
    order = np.lexsort((rng.random(len(far)), up, across))
    marks, widths = dots(places[order], radius[order], seed=5)
    nib = Pen(width_px=1, vary=0.2, ink=0.97, ragged_px=0.7, dip_px=1300, drain=0.42, skip=0.25)
    return _tint(page, far).ink(marks, nib, seed=5, widths=widths)


def _sun(page: Folio) -> Folio:
    """The Sun: a small ring, and rays of a pen pulled outward, long and short by turns."""
    rng = np.random.default_rng(SEED + 1)
    rays = []
    for n in range(56):
        a = 2 * math.pi * n / 56 + rng.normal(0, 0.02)
        way = np.array([math.cos(a), math.sin(a)])
        reach = (92 if n % 4 == 0 else 64 if n % 2 == 0 else 50) * rng.uniform(0.9, 1.1)
        rays.append(np.stack([SUN + (31 + rng.normal(0, 1.2)) * way, SUN + reach * way]))
    loose = Looseness(sway_px=0.6, sway_cell_px=40, ends_px=8)
    ring = redraw_line(_round(23 / UNIT, 0, 372), loose, seed=6)
    page = page.ink(ring, Pen.pointed(2.6), seed=6)
    return page.ink(rays, dataclasses.replace(Pen.pointed(2.4), lift_px=40, lift_to=0.15), seed=7)


def _count(page: Folio, far: np.ndarray) -> Folio:
    """The level line, its scale, and the count of asteroids hanging under it."""
    counted, edges = np.histogram(far, np.arange(2.0, 4.4, STEP))
    rng = np.random.default_rng(SEED + 2)
    strokes = []
    for n, left in zip(counted, edges[:-1], strict=True):
        for aside in (-1.2, 1.2) if n else ():
            x = SUN[0] + (left + STEP / 2) * UNIT + aside + rng.normal(0, [0.35, 0.5])
            foot = SUN[1] + 5 + DEEPEST * n / counted.max() + rng.normal(0, 1.6)
            strokes.append(np.array([[x[0], SUN[1] + 5], [x[1], foot]]))
    nib = dataclasses.replace(Pen.pointed(2.1), lift_px=9, swell=0.1)
    page = page.ink(strokes, nib, seed=8)
    level = [np.stack([SUN + np.array([100, 0]), SUN + np.array([UNIT * 5.28, 0])])]
    tenths = [SUN + np.array([UNIT * v / 10, 0]) for v in range(2, 53)]
    ticks = [np.stack([at, at - (0, 26 if v % 5 == 0 else 13)]) for v, at in enumerate(tenths, 2)]
    page = page.ink(ruled(level, over_px=6, seed=9), Pen.ruling(2.8), seed=9)
    return page.ink(ruled(ticks, over_px=2, slack_px=0.6, seed=10), Pen.ruling(1.6), seed=10)


def _along(distance: float, lift: float, angles: tuple[float, float]) -> np.ndarray:
    """A line to write on, a little outside a circle about the Sun, read from left to right."""
    return _round(distance + lift / UNIT, *angles)


def _words(page: Folio, belt: Belt) -> Folio:
    """The title, the planets, the gaps, the scale and what the plate shows."""
    title = [
        Setting("THE GAPS IN THE BELT", 84, anchor=(1900, 262), tracking=0.10),
        Setting("OF ASTEROIDS", 84, anchor=(2040, 366), tracking=0.10),
    ]
    said = [
        "remarked by Daniel Kirkwood in 1866, and shown here by",
        f"the first {len(belt.far):,} asteroids that were numbered in it",
    ]
    plain = [Setting(said[n], 42, anchor=(2040 + 70 * n, 448 + 56 * n)) for n in range(2)]
    for name, (far, _, _) in PLANETS.items():
        middle, lift = (22, 14.0) if name == "Jupiter" else (45, 12.0)
        path = _along(far, lift, (middle + 14, middle - 14))
        plain.append(Setting(name, 38, path=path, align="middle", tracking=0.05))
    for n in range(5000, int(belt.number[-1]), 5000):
        turn = 90 * n / float(belt.number[-1])
        path = _along(3.55, 0, (turn + 3, turn - 3))
        plain.append(Setting(f"{n:,}", 33, path=path, align="middle"))
    for v, down in ((1, 52), (2, 52), (4, 52), (5, 52)):
        plain.append(
            Setting(f"{v}", 38, anchor=(float(SUN[0] + UNIT * v), SUN[1] + down), align="middle")
        )
    red = []
    for times, turns in GAPS:
        text, far = f"{times} : {turns}", _gap(times, turns)
        x, y = _round(far, 92.6, 92.6)[0]
        red.append(Setting(text, 38, anchor=(float(x) - 16, float(y) + 13), align="end"))
        # Two of them are close, so each stands off to its own side.
        align, aside = LOW[text]
        low = (float(SUN[0] + UNIT * far) + aside, float(SUN[1]) + DEEPEST + 62)
        red.append(Setting(text, 38, anchor=low, align=align))
    said = Setting(FOOT_WORDS, 36, anchor=(250, 2654), face="engraver-italic")
    words = paragraph(said, 2800, leading=1.27)
    hand = [
        Setting("the later numbers", 38, anchor=(392, 1282)),
        Setting("come in batches, near", 38, anchor=(404, 1332)),
        Setting("and far by turns", 38, anchor=(398, 1382)),
        Setting("the Hildas, at 3 : 2,", 38, anchor=(2640, 1690)),
        Setting("where Jupiter keeps", 38, anchor=(2622, 1740)),
        Setting("them together", 38, anchor=(2650, 1790)),
    ]
    pointing = [
        bowed((470, 1240), (452, 1196), _round(2.12, 83.5, 83.5)[0]),
        bowed((2626, 1680), (2540, 1690), _round(4.02, 14.5, 14.5)[0]),
    ]
    loose = Looseness(sway_px=0.9, sway_cell_px=60)
    strokes = [redraw_line(line, loose, seed=17)[0] for line in pointing]
    page = page.pencil(strokes, 2.0, strength=0.7, seed=17).letter(hand, "pencil", seed=18)
    page = page.letter(title, "engraved", seed=11).letter(plain, "italic", seed=12)
    page = page.letter(red, "italic", ink=RED_INK[1], seed=13)
    return page.letter(words, "italic", seed=14)


def main(out_dir: Path, size: int = SIZE) -> Path:
    """Paint the asteroids and their gaps into `out_dir`.

    Args:
        out_dir: The directory the image is written into.
        size: The picture's width in pixels.

    Returns:
        The path of the image, `asteroid-gaps.png`.
    """
    with np.load(DATA) as data:
        belt = Belt(*(data[k].astype(np.float64) for k in ("number", "semi_major_au", "magnitude")))
    page = Folio.blank(SIZE, TALL, scale=size / SIZE, seed=SEED, tint="#eee3cb")
    page = _belt(_compass(page), belt)
    page = _words(_count(_sun(page), belt.far), belt)
    return page.aged(seed=SEED, wet=((1.0, 0.55, 300.0),)).write(out_dir / "asteroid-gaps.png")


if __name__ == "__main__":
    paint_from_command(main, __doc__ or "", SIZE)
