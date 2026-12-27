"""Plum blossom in outline, as an ink painter draws it: open, from the side, from behind, in bud.

`plum_flower` returns the `BrushStroke` of one flower, in full-size pixels, as the functions of
`ink_strokes_kit.py` do; lay them with its `to_scale`. Five petals are set round the flower's
middle in space and turned to the eye, and a line stops where a nearer petal covers it, so a
flower half turned away is a cup with its stamens above the rim. Each petal takes a stroke or
two, thick at one shoulder and thin where it leaves, and some are left open. No two are twins.

It is a helper, not a picture. `plum_branch`, which bears them, is in `ink_plants_kit.py`. A
picture copied elsewhere needs this and `ink_strokes_kit.py`.
"""

import math
from dataclasses import replace
from typing import Literal

import numpy as np
from ink_strokes_kit import Place, density, frame, hand_for, seed_from

from pyntpot.ink import BrushStroke, Dip, Tuft

#: How a flower is turned: to the eye, across it, away from it, or not yet open.
type View = Literal["front", "side", "back", "bud"]

#: How far each is tilted to the eye, and how far its petals close to a cup, in radians.
_TURNED = {"front": (1.2, 0.25), "side": (0.32, 0.8), "back": (-0.75, 0.35)}
#: Places along a petal's outline, which starts and ends this far short of its base, in radians.
_ROUND, _BASE = 60, 0.45
#: An outline shorter than this many of those places is a speck, and is left out.
_SPECK = 7
#: How often a petal takes two strokes, is left open, or is drawn from its other end; how often a
#: stamen has its dot, and a bud the edge of a second petal.
_PARTED, _LEFT_OPEN, _BACKWARD, _DOTTED, _WRAPPED = 0.45, 0.35, 0.5, 0.85, 0.5
#: The fewest places a thread shows at and is still drawn.
_THREAD = 4


def plum_flower(
    at: Place,
    toward: Place,
    *,
    size_px: float,
    tone: float,
    view: View = "front",
    seed: int = 0,
) -> list[BrushStroke]:
    """A flower `size_px` across whose stalk ends at a place and which opens toward another.

    `tone` is that of the outline: the dots of the stamens and the calyx are darker. A bud is a
    third as wide as the open flower. It draws no stalk: bring a twig up to `at`, and stop there.
    """
    rng = hand_for("plum_flower", seed, [at])
    root = np.asarray(at, float)
    ahead = _turned(frame(root, np.asarray(toward, float))[0], rng.normal(0.0, 0.15))
    brush = _Pen(rng, 0.052 * size_px * rng.uniform(0.85, 1.15), tone)
    if view == "bud":
        return _bud(brush, root, ahead, 0.34 * size_px)
    tilt, cup = (value + rng.normal(0.0, 0.14) for value in _TURNED[view])
    axes = _axes(ahead, tilt)
    petals = _petals(rng, axes, 0.52 * size_px, cup)
    strokes: list[BrushStroke] = []
    for order, petal in enumerate(petals):
        strokes += _outline(brush, root, petal, petals[order + 1 :])
    if view != "back":
        strokes += _stamens(brush, root, axes, petals, (0.5 if view == "side" else 0.38) * size_px)
    return strokes + _calyx(brush, root, ahead, size_px, view)


class _Pen:
    """The brush one flower is drawn with: its hand, its width and its tone."""

    def __init__(self, rng: np.random.Generator, width_px: float, tone: float) -> None:
        """Take up a brush."""
        self.rng, self.width, self.tone = rng, width_px, tone

    def line(self, points: np.ndarray, press: np.ndarray, darker: float = 1.0) -> BrushStroke:
        """A line through the points, pressed so at each."""
        run = np.concatenate([[0.0], np.cumsum(np.hypot(*np.diff(points, axis=0).T))])
        return BrushStroke(
            points=points,
            tuft=Tuft(width_px=self.width, length=1.0, split=0.15),
            dip=Dip(ink=density(min(self.tone * darker, 0.97)), wet=0.9, carry=70),
            press=np.stack([run / run[-1], press], axis=1),
            seed=seed_from(self.rng),
        )

    def dab(self, at: np.ndarray, way: np.ndarray, length: float, wide: float) -> BrushStroke:
        """A dark touch of the tip, from a place along a way."""
        return BrushStroke(
            points=np.stack([at, at + length * way]),
            tuft=Tuft(width_px=wide, length=0.6, split=0.05),
            dip=Dip(ink=density(min(1.25 * self.tone, 0.97)), wet=1.0),
            press=((0, 0.45), (0.6, 1), (1, 0.6)),
            seed=seed_from(self.rng),
        )


def _axes(ahead: np.ndarray, tilt: float) -> np.ndarray:
    """The flower's own three ways in space, the last the way it faces; the third axis is depth."""
    face = np.array([*(math.cos(tilt) * ahead), math.sin(tilt)])
    side = np.array([-ahead[1], ahead[0], 0.0])
    return np.stack([side, np.cross(face, side), face])


def _petals(
    rng: np.random.Generator, axes: np.ndarray, length: float, cup: float
) -> list[np.ndarray]:
    """The outlines of five petals in space, the farthest from the eye first."""
    first = rng.uniform(0.0, math.tau)
    petals = []
    for one in range(5):
        around = first + math.tau * one / 5 + rng.normal(0.0, 0.13)
        out = math.cos(around) * axes[0] + math.sin(around) * axes[1]
        aside = np.cross(axes[2], out)
        lift = cup + rng.normal(0.0, 0.12)
        up = math.cos(lift) * out + math.sin(lift) * axes[2]
        blade = _blade(rng) * length * rng.uniform(0.86, 1.1)
        petals.append(blade[:, :1] * aside + blade[:, 1:] * up)
    jitter = rng.normal(0.0, 0.03 * length, 5)
    order = np.argsort([petal[:, 2].mean() for petal in petals] + jitter)
    return [petals[one] for one in order]


def _blade(rng: np.random.Generator) -> np.ndarray:
    """A petal one long, laid flat: round, a little lopsided, and about as broad as it is long."""
    turn = np.linspace(_BASE, math.tau - _BASE, _ROUND)
    waver = np.zeros(_ROUND)
    for k, size in ((1, 0.05), (2, 0.05), (3, 0.03)):
        waver += rng.normal(0.0, size) * np.cos(k * turn + rng.uniform(0.0, math.tau))
    across = rng.uniform(0.46, 0.56) * np.sin(turn) * (1 - 0.2 * np.cos(turn))
    along = 0.54 - 0.46 * np.cos(turn)
    return np.stack([across * (1 + waver), along * (1 + 0.6 * waver)], axis=1)


def _outline(
    brush: _Pen, root: np.ndarray, petal: np.ndarray, nearer: list[np.ndarray]
) -> list[BrushStroke]:
    """What shows of a petal's edge, in a stroke or two, some of it left open."""
    rng = brush.rng
    share = np.linspace(0.0, 1.0, _ROUND)
    shown = ~_covered(petal, nearer)
    if rng.random() < _PARTED:
        shown &= np.abs(share - rng.uniform(0.3, 0.7)) > rng.uniform(0.015, 0.05)
    if rng.random() < _LEFT_OPEN:
        shown &= share < rng.uniform(0.68, 0.88)
    heavy = rng.uniform(0.25, 0.75)
    press = 0.24 + 0.76 * np.exp(-(((share - heavy) / rng.uniform(0.14, 0.24)) ** 2))
    strokes = []
    for part in np.split(np.arange(_ROUND), np.flatnonzero(np.diff(shown)) + 1):
        if not shown[part[0]] or len(part) < _SPECK:
            continue
        places = np.unique(np.linspace(part[0], part[-1], max(4, len(part) // 5)).astype(int))
        weight = press[places] * np.array([0.6, *[1.0] * (len(places) - 2), 0.3])
        strokes.append(brush.line(root + petal[places, :2], weight))
    return [_backward(stroke) for stroke in strokes] if rng.random() < _BACKWARD else strokes


def _backward(stroke: BrushStroke) -> BrushStroke:
    """The same line drawn from its other end."""
    along, weight = np.asarray(stroke.press, float)[::-1].T
    return replace(
        stroke,
        points=np.asarray(stroke.points, float)[::-1],
        press=np.stack([1 - along, weight], axis=1),
    )


def _covered(places: np.ndarray, nearer: list[np.ndarray]) -> np.ndarray:
    """Which places lie behind any of the petals nearer the eye, by the even-odd rule."""
    x, y = places[:, None, 0], places[:, None, 1]
    hidden = np.zeros(len(places), bool)
    for petal in nearer:
        x0, y0 = petal[:, 0], petal[:, 1]
        x1, y1 = np.roll(x0, -1), np.roll(y0, -1)
        spans = (y0 > y) != (y1 > y)
        crossing = x0 + (y - y0) * (x1 - x0) / np.where(y1 == y0, 1.0, y1 - y0)
        hidden |= (spans & (x < crossing)).sum(axis=1) % 2 == 1
    return hidden


def _stamens(
    brush: _Pen, root: np.ndarray, axes: np.ndarray, petals: list[np.ndarray], length: float
) -> list[BrushStroke]:
    """Threads out of the middle, each to a dark dot, behind whichever petals stand before them."""
    rng = brush.rng
    strokes = []
    count = int(rng.integers(8, 14))
    for one in range(count):
        around = math.tau * (one + rng.uniform(-0.4, 0.4)) / count
        spread = rng.uniform(0.35, 0.95)
        out = math.cos(around) * axes[0] + math.sin(around) * axes[1]
        way = math.cos(spread) * axes[2] + math.sin(spread) * out
        thread = np.linspace(0.16, 1.0, 12)[:, None] * way * length * rng.uniform(0.45, 1.05)
        nearer = [petal for petal in petals if petal[:, 2].mean() > thread[:, 2].mean()]
        shown = thread[~_covered(thread, nearer), :2]
        if len(shown) < _THREAD:
            continue
        strokes.append(brush.line(root + shown[[0, -1]], np.array([0.26, 0.1]), 1.1))
        if rng.random() < _DOTTED:
            size = brush.width * rng.uniform(0.75, 1.25)
            ahead = frame(shown[0], shown[-1])[0]
            strokes.append(brush.dab(root + shown[-1] + 0.5 * size * ahead, ahead, size, size))
    return strokes


def _calyx(
    brush: _Pen, root: np.ndarray, ahead: np.ndarray, size_px: float, view: View
) -> list[BrushStroke]:
    """The dark leaves that hold the flower: a cup of three from the side, a star from behind."""
    rng = brush.rng
    start, long, angles = 0.02, 0.1, np.array([-1.0, 0.0, 1.0]) + rng.normal(0.0, 0.15, 3)
    if view == "front":
        start, angles = 0.4, rng.uniform(0.0, math.tau, int(rng.integers(0, 2)))
    elif view == "back":
        start, angles = 0.05, math.tau * (np.arange(5) + rng.normal(0.0, 0.12, 5)) / 5
    elif view == "bud":
        long = 0.24
    ways = [_turned(ahead, float(angle)) for angle in angles]
    return [
        brush.dab(
            root + start * size_px * way,
            way,
            long * size_px * rng.uniform(0.7, 1.2),
            0.75 * long * size_px,
        )
        for way in ways
    ]


def _bud(brush: _Pen, root: np.ndarray, ahead: np.ndarray, size_px: float) -> list[BrushStroke]:
    """A closed flower: a petal wrapped round it, perhaps the edge of a second, and a calyx."""
    flat = np.stack([np.array([-ahead[1], ahead[0]]), ahead])
    strokes = _outline(brush, root, _blade(brush.rng) @ flat * size_px, [])
    if brush.rng.random() < _WRAPPED:
        inner = _blade(brush.rng)[[8, 13, 18, 23, 29]] * (0.6, 0.96) @ flat * size_px
        strokes.append(brush.line(root + inner, np.linspace(0.2, 0.6, 5)))
    return strokes + _calyx(brush, root, ahead, size_px, "bud")


def _turned(way: np.ndarray, angle: float) -> np.ndarray:
    """A way turned by an angle."""
    cos, sin = math.cos(angle), math.sin(angle)
    return np.array([way[0] * cos - way[1] * sin, way[0] * sin + way[1] * cos])
