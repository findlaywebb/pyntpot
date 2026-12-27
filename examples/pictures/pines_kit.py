"""A pine in mist, a stroke at a time: trunk, boughs, needles, bare twigs and foot.

A `Pine` is where a tree stands, how high it goes and how near it is. Its functions give strokes: a
few pale pulls of a wide brush for the trunk, upright grey ones for the shade inside the tree, and
for the needles clumps of dry strokes thrown upward off each bough like the teeth of a comb, the
pale ones first and the dark ones over them. `Air` is the mist, a field that says how much of a tree
is left out, so a trunk stops in the air and a far tree is a few grey strokes.

It is a helper, not a picture: `pines_in_mist.py` is the picture.
"""

import dataclasses
import math

import numpy as np
from ink_page_kit import InkPage
from ink_strokes_kit import hand_for, seed_from
from painting_kit import ramp

from pyntpot.ink import BrushStroke, Dip, Tuft

_SEED = 95
#: How many needles are thrown from one place, at the least and the most.
_CLUMP = (6, 13)
#: The size of a drift of mist.
_DRIFT_PX = 620.0
#: A tree nearer than the first is gone over a second time; than the second, in black, and its foot is drawn.
_MIDDLING, _NEAREST = 0.2, 0.6
#: The share of clumps that stand on the bough itself, and the rest are thrown above it.
_COMBED = 0.62
#: How often a bough has a bare end that hangs out of its needles.
_BARE = 0.55
#: A tone over this is black, which gives out toward the end of a bough.
_DARK = 0.5
#: The boughs of the nearest trees that are gone over in black, counted from the crown.
_BLACK = frozenset({0, 1, 2, 3, 5, 6, 9})


@dataclasses.dataclass(frozen=True)
class Pine:
    """One tree.

    Attributes:
        foot, top: Where its trunk begins and where its crown is.
        spread: How far its longest boughs reach, in pixels.
        pads: How many pads of needles it has.
        near: 0 for a tree almost lost in the mist, 1 for the nearest.
        needle: How long its needles are.
    """

    foot: tuple[float, float]
    top: tuple[float, float]
    spread: float
    pads: int
    near: float
    needle: float


@dataclasses.dataclass(frozen=True)
class Air:
    """The mist on one screen: how much is left out at each place, in 0 to 1."""

    field: np.ndarray
    scale: float

    @classmethod
    def over(cls, page: InkPage, number: int) -> "Air":
        """The mist of one screen: thick low down, and in drifts."""
        drifts = page.sheet.noise(_DRIFT_PX, 3, np.random.default_rng([_SEED, number]))
        down = np.linspace(0, 1, page.sheet.h, dtype=np.float32)[:, None]
        low = ramp(np.broadcast_to(down, drifts.shape), 0.42, 0.98)
        return cls(ramp(drifts + 0.55 * low, 0.48, 1.02), page.sheet.scale)

    def at(self, x: float, y: float) -> float:
        """How much is left out at a place in full-size pixels."""
        h, w = self.field.shape
        row = min(max(int(y * self.scale), 0), h - 1)
        column = min(max(int(x * self.scale), 0), w - 1)
        return float(self.field[row, column])


def trunk(pine: Pine, air: Air) -> list[BrushStroke]:
    """A trunk: long dry pulls of a wide brush side by side, paler where the mist is."""
    rng = hand_for("trunk", _SEED, [pine.foot])
    foot, top = np.array(pine.foot), np.array(pine.top)
    lean = top - foot
    across = np.array([-lean[1], lean[0]]) / np.hypot(*lean)
    knots = np.linspace(0, 1, 5)
    sway = rng.normal(0, 14, 5) * np.array([0, 1, 1, 1, 0])
    width = (14 + 26 * pine.near) * rng.uniform(0.9, 1.2)
    strokes = []
    for side in np.repeat(np.linspace(-0.5, 0.5, 2 + round(2 * pine.near)), 2):
        low = rng.uniform(0.0, 0.42)
        at = np.linspace(low, low + rng.uniform(0.32, 0.56), 5)
        off = side * width * (1.35 - 0.6 * at) + np.interp(at, knots, sway)
        way = foot + at[:, None] * lean + off[:, None] * across
        shown = 1 - 0.75 * air.at(*way[2])
        tone = (0.09 + 0.27 * pine.near) * shown * rng.uniform(0.6, 1.2)
        strokes.append(
            BrushStroke(
                points=way[:: int(rng.choice((-1, 1)))],
                tuft=Tuft(width_px=width * rng.uniform(0.5, 1.0), split=0.8, grain=0.5),
                dip=Dip(ink=tone, belly=0.7 * tone, wet=rng.uniform(0.35, 0.75), carry=26),
                press=((0, 0.3), (0.3, 0.9), (0.7, 0.7), (1, 0.1)),
                speed=0.7,
                lean=rng.uniform(-0.4, 0.4),
                seed=seed_from(rng),
            )
        )
    return strokes


def boughs(pine: Pine) -> list[np.ndarray]:
    """The pads' middle lines: each leaves the trunk and droops, longer ones lower down."""
    rng = hand_for("boughs", _SEED, [pine.foot])
    foot, top = np.array(pine.foot, float), np.array(pine.top, float)
    side = rng.choice((-1.0, 1.0))
    at = np.linspace(0, 1, 6)
    lines = []
    for number in range(pine.pads):
        down = (number / pine.pads) ** 1.15 * 0.72 + rng.normal(0, 0.02)
        root = top + max(down, 0) * (foot - top)
        reach = (
            pine.spread
            * (0.40 + 0.95 * down)
            * float(np.clip(rng.lognormal(-0.08, 0.42), 0.4, 1.9))
        )
        drop = reach * rng.uniform(0.05, 0.45 + 0.7 * down)
        if number == 0:
            # The crown is broad and not pointed: a half to either side of the trunk.
            half = 0.62 * reach * at
            fall = root[1] + 6 + 22 * at**2
            lines += [np.stack([root[0] + way * half, fall], axis=1) for way in (side, -0.8 * side)]
        bend = rng.uniform(-0.18, 0.05) * reach * np.sin(math.pi * at)
        x, y = root[0] + side * reach * at, root[1] + drop * at**1.6 + bend
        if number > 0:
            lines.append(np.stack([x, y], axis=1))
        side *= rng.choice((-1.0, -1.0, -1.0, -1.0, 1.0))
    return lines


def needles(pine: Pine, air: Air) -> list[BrushStroke]:
    """All the needles of a tree, the pale first: clumps thrown up along each of its boughs."""
    rng = hand_for("needles", _SEED, [pine.foot])
    lines = boughs(pine)
    strokes: list[BrushStroke] = []
    for number, line in enumerate(lines):
        # A tree is darkest at its crown, and its low boughs are half lost.
        lost = 1 - 0.62 * number / len(lines)
        strokes += pad(pine, line, ((0.045 + 0.10 * pine.near) * lost, 1.35, 0.8), air, rng)
    if pine.near > _MIDDLING:
        for number, line in enumerate(lines):
            lost = 1 - 0.55 * number / len(lines)
            strokes += pad(pine, line, ((0.08 + 0.26 * pine.near) * lost, 1.0, 0.6), air, rng)
    if pine.near > _NEAREST:
        for number, line in enumerate(lines):
            if number in _BLACK:
                strokes += pad(pine, line, (0.88 - 0.03 * number, 0.85, 0.40), air, rng)
    return strokes


def pad(
    pine: Pine,
    line: np.ndarray,
    load: tuple[float, float, float],
    air: Air,
    rng: np.random.Generator,
) -> list[BrushStroke]:
    """One time over one bough: clumps of needles along it, fewer where the mist is."""
    tone, size, close = load
    length = float(np.hypot(*(line[-1] - line[0])))
    out = math.copysign(1.0, line[-1][0] - line[0][0])
    strokes: list[BrushStroke] = []
    for along in rng.uniform(0, 1, max(round(close * length / 8), 4)):
        at = along * (len(line) - 1)
        x, y = (float(np.interp(at, range(len(line)), axis)) for axis in line.T)
        if rng.random() < _COMBED:
            # A tooth of the comb: it stands on the bough, shorter toward the end.
            x, y = x + rng.normal(0, 5), y + rng.normal(0, 5)
            tall = size * (1.05 - 0.45 * along)
        else:
            x, y = x + rng.normal(0, 9), y - abs(rng.normal(0, 0.42)) * pine.needle
            tall = 0.85 * size
        seen = 1 - air.at(x, y) * (1.1 - 0.35 * pine.near)
        if tone > _DARK and rng.random() < 0.75 * along + 0.25 * math.sin(9 * along + x):
            continue
        if rng.random() < seen:
            tilt = out * (0.04 + 0.62 * along**1.4) + rng.normal(0, 0.11)
            strokes += clump((x, y), tilt, tone * (0.45 + 0.55 * seen), tall * pine.needle, rng)
    return strokes


def clump(
    root: tuple[float, float], tilt: float, tone: float, long: float, rng: np.random.Generator
) -> list[BrushStroke]:
    """Needles thrown from one place, nearly parallel; `tilt` is from upright, in radians."""
    tone *= rng.uniform(0.65, 1.12)
    count = int(rng.integers(*_CLUMP))
    strokes = []
    for place in np.linspace(-1, 1, count):
        way = tilt + 0.10 * place + rng.normal(0, 0.05)
        reach = long * rng.uniform(0.4, 1.15) * (1 - 0.25 * place**2)
        aside = 2.6 * count * place + rng.normal(0, 2)
        start = np.array(root) + np.array([aside, rng.normal(0, 6)])
        step = reach * np.array([math.sin(way), -math.cos(way)])
        bend = rng.normal(0, 0.05) * np.array([step[1], -step[0]])
        strokes.append(
            BrushStroke(
                points=np.array([start, start + 0.5 * step + bend, start + step]),
                tuft=Tuft(width_px=rng.uniform(3.5, 10), length=0.9, split=0.6, grain=0.45),
                dip=Dip(
                    ink=min(tone * rng.uniform(0.8, 1.15), 0.95),
                    wet=rng.uniform(0.3, 0.8),
                    carry=20,
                ),
                press=((0, rng.uniform(0.4, 0.8)), (0.3, 1.0), (1, 0.04)),
                speed=0.75,
                seed=seed_from(rng),
            )
        )
    return strokes


def shade(pine: Pine, air: Air) -> list[BrushStroke]:
    """The grey inside a tree: long upright strokes, nearly dry, that tie its pads together."""
    rng = hand_for("shade", _SEED, [pine.foot])
    foot, top = np.array(pine.foot, float), np.array(pine.top, float)
    strokes = []
    for _ in range(round(34 + 210 * pine.near)):
        down = rng.beta(1.6, 2.2) * 0.72
        x, y = top + down * (foot - top)
        x += rng.normal(0, 0.24) * pine.spread * (0.45 + 0.9 * down)
        seen = 1 - air.at(x, y)
        # None stands out above the crown.
        long = min(pine.needle * rng.uniform(1.1, 3.4), y - pine.top[1] + 0.25 * pine.needle)
        if rng.random() > seen or long < 0.6 * pine.needle:
            continue
        slant = 0.25 * (x - pine.top[0]) / pine.spread + rng.normal(0, 0.05)
        strokes.append(
            BrushStroke(
                points=np.array(
                    [
                        (x, y),
                        (x + 0.5 * slant * long + rng.normal(0, 3), y - 0.5 * long),
                        (x + slant * long, y - long),
                    ]
                ),
                tuft=Tuft(width_px=rng.uniform(12, 34), length=0.9, split=0.85, grain=0.5),
                dip=Dip(
                    ink=(0.045 + 0.085 * pine.near) * seen * rng.uniform(0.6, 1.3),
                    wet=rng.uniform(0.25, 0.5),
                    carry=14,
                ),
                press=((0, 0.5), (0.35, 0.95), (1, 0.05)),
                speed=0.8,
                seed=seed_from(rng),
            )
        )
    return strokes


def twigs(pine: Pine, air: Air) -> list[BrushStroke]:
    """The bare ends of boughs that hang out of the needles, thin and whipped."""
    rng = hand_for("twigs", _SEED, [pine.foot])
    at = np.linspace(0, 1, 5)
    strokes = []
    for line in boughs(pine)[2:]:
        if rng.random() > _BARE:
            continue
        out = math.copysign(1.0, line[-1][0] - line[0][0])
        long = pine.needle * rng.uniform(1.1, 2.6)
        fall = rng.uniform(0.6, 1.5) * long * at**1.5 + 8
        hang = line[3] + np.stack([out * long * at ** rng.uniform(0.6, 1.0), fall], axis=1)
        tone = (0.09 + 0.26 * pine.near) * (1 - 0.8 * air.at(*line[-1]))
        strokes.append(
            BrushStroke(
                points=np.concatenate([line[:3], hang + rng.normal(0, 7, hang.shape)]),
                tuft=Tuft(width_px=4 + 4 * pine.near * rng.uniform(0.5, 1.2), split=0.4),
                dip=Dip(ink=tone, wet=0.7, carry=90),
                press=((0, 0.7), (0.4, rng.uniform(0.5, 0.9)), (0.8, 0.4), (1, 0.04)),
                speed=0.6,
                seed=seed_from(rng),
            )
        )
    return strokes


def foot_of(pine: Pine) -> list[BrushStroke]:
    """The foot of a near tree: its trunk goes grey and dry into the ground, and no root is drawn."""
    rng = hand_for("roots", _SEED, [pine.foot])
    foot = np.array(pine.foot)
    up = (np.array(pine.top) - foot) / np.hypot(*(np.array(pine.top) - foot))
    strokes = []
    for side in (-0.42, 0.05, 0.40):
        low = foot + np.array([44 * side, rng.uniform(-34, 6)])
        high = low + rng.uniform(170, 330) * up
        # Drawn down, so that the brush is driest where the trunk meets the ground.
        strokes.append(
            BrushStroke(
                points=np.array([high, 0.5 * (low + high), low]),
                tuft=Tuft(width_px=rng.uniform(14, 26), split=0.85, grain=0.55),
                dip=Dip(ink=0.26, belly=0.18, wet=0.4, carry=8),
                press=((0, 0.2), (0.4, 0.9), (1, 0.12)),
                speed=0.8,
                seed=seed_from(rng),
            )
        )
    return strokes


def escaping(pine: Pine) -> list[BrushStroke]:
    """A few long dark needles that break out past a near tree's edge, tilted from all the rest."""
    rng = hand_for("escaping", _SEED, [pine.foot])
    lines = boughs(pine)
    strokes = []
    for number in (0, 2, 4, 5):
        line = lines[number]
        out = math.copysign(1.0, line[-1][0] - line[0][0])
        for _ in range(int(rng.integers(1, 3))):
            root = line[int(rng.integers(3, 6))] + rng.normal(0, 8, 2)
            tilt = out * rng.uniform(0.75, 1.35)
            step = pine.needle * rng.uniform(1.1, 1.6) * np.array([math.sin(tilt), -math.cos(tilt)])
            bend = rng.normal(0, 0.07) * np.array([step[1], -step[0]])
            strokes.append(
                BrushStroke(
                    points=np.array([root, root + 0.5 * step + bend, root + step]),
                    tuft=Tuft(width_px=rng.uniform(7, 12), length=0.9, split=0.6, grain=0.45),
                    dip=Dip(ink=rng.uniform(0.66, 0.92), wet=rng.uniform(0.4, 0.8), carry=18),
                    press=((0, 0.6), (0.3, 1.0), (1, 0.03)),
                    speed=0.8,
                    seed=seed_from(rng),
                )
            )
    return strokes


def pine_strokes(pine: Pine, air: Air) -> list[BrushStroke]:
    """All of a tree, in the order it is painted."""
    strokes = trunk(pine, air) + shade(pine, air) + twigs(pine, air) + needles(pine, air)
    return strokes + foot_of(pine) + escaping(pine) if pine.near > _NEAREST else strokes
