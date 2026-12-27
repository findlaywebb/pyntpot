"""Water drawn in line alone: how one line is pulled, and how many lie together.

`pulled` draws a line as a hand pulls it with a small brush held upright: it trembles, swells where
the water heaps up, and is lifted and set down again on the way, sometimes for good. `between` gives
the lines that lie from one guide to another, never evenly, some of them in pairs. `hook` is the claw
of a breaking crest.

It is a helper, not a picture: `water_studies.py` is the picture.
"""

import math
from collections.abc import Callable, Iterator

import numpy as np
from ink_strokes_kit import Place, Places, frame, hand_for, seed_from

from pyntpot.ink import BrushStroke, Dip, Tuft

#: How dark a pull is, by the place its middle lies.
type Shade = Callable[[float, float], float]

#: How far a hand's tremor goes to a side, in pixels, and the length of one, slow and quick.
_TREMOR = ((1.5, 46.0), (0.8, 15.0))
#: A line has a point for each of these pixels while it is being worked on.
_STEP = 7.0
#: The fewest points a pull is made of.
_FEWEST = 4
#: The share of lines that have a close companion, and the points a guide is read at.
_PAIRED, _READ = 0.3, 60


def pulled(
    points: Places,
    *,
    width_px: float,
    tone: float | Shade,
    seed: int = 0,
    gaps: float = 0.25,
    pull_px: float = 600.0,
) -> list[BrushStroke]:
    """One line of water: some pulls of the brush, end to end, with here and there a gap.

    `pull_px` is about how far a hand goes before it lifts, and `gaps` the chance that the next pull
    begins only after a stretch of bare paper. A `tone` that is a function is read at the middle of
    each pull, and the brush is narrower where it is pale.
    """
    rng = hand_for("pulled", seed, points)
    way = evenly(points, _STEP)
    if len(way) < _FEWEST:
        return []
    way = way + _tremor(way, rng)
    strokes: list[BrushStroke] = []
    at = 0
    while at <= len(way) - _FEWEST:
        reach = int(max(pull_px * rng.lognormal(-0.1, 0.45) / _STEP, _FEWEST))
        part = way[at : at + max(reach, _FEWEST)]
        if isinstance(tone, int | float):
            dark, width = tone, width_px
        else:
            x, y = part[len(part) // 2]
            dark = tone(x, y)
            width = width_px * (0.55 + 0.75 * dark)
        strokes.append(_one_pull(part, width, dark, rng))
        lifted = rng.uniform(14, 90) if rng.random() < gaps else rng.uniform(-14, 6)
        at += max(reach + int(lifted / _STEP), 2)
    return strokes


def _one_pull(
    part: np.ndarray, width_px: float, tone: float, rng: np.random.Generator
) -> BrushStroke:
    """One pull: set down lightly or firmly, swelling in two or three places, and lifted off."""
    swells = int(rng.integers(2, 5))
    places = np.sort(rng.uniform(0.1, 0.9, swells)) + 1e-3 * np.arange(swells)
    heavy = rng.uniform(0.22, 1.15, swells)
    ends = rng.uniform(0.1, 0.65), rng.uniform(0.03, 0.3)
    press = np.column_stack([np.r_[0, places, 1], np.r_[ends[0], heavy, ends[1]]])
    long = len(part) * _STEP / width_px
    return BrushStroke(
        points=part,
        tuft=Tuft(
            width_px=width_px * rng.uniform(0.6, 1.5),
            length=1.0,
            split=rng.uniform(0.1, 0.4),
            grain=0.35,
        ),
        dip=Dip(
            ink=min(tone * rng.uniform(0.65, 1.25), 1.0),
            wet=rng.uniform(0.75, 1.0),
            carry=long * rng.uniform(1.4, 5.0),
        ),
        press=press,
        speed=rng.uniform(0.2, 0.6),
        seed=seed_from(rng),
    )


def between(
    first: Places, last: Places, count: int, *, seed: int = 0, power: float = 1.0
) -> Iterator[tuple[np.ndarray, float]]:
    """Lines from one guide to another, each with how far across it lies, from 0 to 1.

    `power` over 1 crowds them toward the first. About one in three has a close companion.
    """
    rng = hand_for("between", seed, first)
    a, b = (_read(guide) for guide in (first, last))
    share = (np.arange(count) + rng.uniform(-0.32, 0.32, count)) / max(count - 1, 1)
    share = np.clip(share, 0, 1) ** power
    twins = share[rng.random(count) < _PAIRED] + rng.uniform(0.012, 0.03)
    for across in np.sort(np.concatenate([share, twins])):
        # A line strays from its neighbours along its length, so none is parallel for long.
        stray = np.interp(np.linspace(0, 5, _READ), range(6), rng.normal(0, 1, 6))
        t = np.clip(across + 0.35 / count * stray, -0.05, 1.05)[:, None]
        yield a * (1 - t) + b * t, float(across)


def hook(at: Place, toward: Place, *, width_px: float, tone: float, seed: int = 0) -> BrushStroke:
    """A claw of a breaking crest: out toward a place, then turned back under and lifted."""
    rng = hand_for("hook", seed, [at])
    start = np.asarray(at, float)
    along, across, length = frame(start, np.asarray(toward, float))
    # It falls whichever way it was thrown.
    side = math.copysign(rng.uniform(0.75, 1.2), along[0])
    shape = [(0, 0), (0.45, -0.22), (0.86, -0.12), (1.0, 0.16), (0.82, 0.36), (0.62, 0.30)]
    keep = int(rng.integers(4, 7))
    return BrushStroke(
        points=np.array(
            [start + length * (x * along + side * y * across) for x, y in shape[:keep]]
        ),
        tuft=Tuft(width_px=width_px * rng.uniform(0.8, 1.3), length=1.0, split=0.3),
        dip=Dip(ink=min(tone * rng.uniform(0.8, 1.15), 1.0), wet=0.8, carry=40),
        press=((0, 0.85), (rng.uniform(0.15, 0.3), 1.0), (0.6, 0.45), (1, 0.02)),
        seed=seed_from(rng),
    )


def evenly(points: Places, step_px: float) -> np.ndarray:
    """A line's points at even steps, on a smooth curve through the ones given."""
    given = np.asarray(points, float)
    dense = _curved(given) if len(given) < _READ else given
    run = np.concatenate([[0.0], np.cumsum(np.hypot(*np.diff(dense, axis=0).T))])
    at = np.linspace(0, run[-1], max(int(run[-1] / step_px), 2))
    return np.stack([np.interp(at, run, axis) for axis in dense.T], axis=1)


def _read(guide: Places) -> np.ndarray:
    """A guide as so many points, evenly spaced along it."""
    dense = evenly(guide, 4.0)
    at = np.linspace(0, len(dense) - 1, _READ)
    return np.stack([np.interp(at, np.arange(len(dense)), axis) for axis in dense.T], axis=1)


def _curved(given: np.ndarray, each: int = 24) -> np.ndarray:
    """A Catmull-Rom curve through a few points."""
    p = np.concatenate([[2 * given[0] - given[1]], given, [2 * given[-1] - given[-2]]])
    t = np.linspace(0, 1, each, endpoint=False)[:, None]
    a, b, c, d = (p[k : len(p) - 3 + k, None] for k in range(4))
    bend, twist = 2 * a - 5 * b + 4 * c - d, 3 * b - a - 3 * c + d
    pieces = 0.5 * (2 * b + (c - a) * t + bend * t**2 + twist * t**3)
    return np.concatenate([pieces.reshape(-1, 2), given[-1:]])


def _tremor(way: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    """How far the hand shakes off the line at each point."""
    at = np.arange(len(way)) * _STEP
    ahead = np.gradient(way, axis=0)
    left = np.stack([-ahead[:, 1], ahead[:, 0]], axis=1)
    left /= np.maximum(np.hypot(*left.T), 1e-6)[:, None]
    off = np.zeros(len(way))
    for far, long in _TREMOR:
        knots = np.arange(0, at[-1] + 2 * long, long * 0.6)
        off += far * np.interp(at, knots, rng.normal(0, 0.8, len(knots)))
    return off[:, None] * left
