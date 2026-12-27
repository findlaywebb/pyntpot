"""What the hand and the brush do along one stroke: where it is, how wide it lies, where its tip is.

Key names: `HandPath`, the stroke sampled evenly; `hand_path`, which makes it; `values_at`, a
pressure or a lean read at any place along a stroke.

The hand is not a plotter: its pressure and its line waver. The tip is dragged behind it like a
weight on a string, so it cuts the corner on a turn and swings back in line afterwards.

It works at full size and knows no sheet, no ink and no hairs.

Invariants: samples are evenly spaced; a value between two others stays between them; the axis is
a unit vector from the hand to the tip.
"""

import math
from dataclasses import dataclass

import numpy as np

from pyntpot.ink.tuft import MOST_PRESS, AlongStroke, BrushStroke
from pyntpot.ink.tuft_noise import wander

#: How much the pressure wavers, as shares of it: slowly and quickly, and those cells in widths.
_PRESS_WAVER, _PRESS_CELL = (0.05, 0.025), (0.9, 0.22)
#: How far the hand strays to a side: a share of the width over 1.7 of them, and pixels over 14.
_STRAY, _STRAY_CELL = 0.012, 1.7
_SHAKE_PX, _SHAKE_CELL_PX = 0.25, 14.0
#: How the width follows the pressure, for hairs that close up and for hairs that stand apart.
_CLOSED, _SPLAYED = 0.9, 0.2
#: The least a brush that touches is wide, in pixels, and the pressure by which it touches.
_HAIRLINE_PX, _TOUCH = 1.3, 0.02
#: How much of the brush's length lies on the paper at a pressure of 1, and the least that does.
_LAID, _LEAST_LAID = 0.8, 0.12
#: At a hidden end, the share of its trail a brush shows, and the widths it takes to stretch out.
_TUCKED, _STRETCH = 0.35, 0.6
#: The fewest samples in a stroke, and in each piece of its curve.
_FEWEST, _FEWEST_A_PIECE = 8, 6
#: A tip nearer the hand than this, in pixels, keeps the direction it had.
_UNDER_HAND = 1e-6
#: The rank of `(place, value)` pairs.
_PAIRS = 2


@dataclass(frozen=True, eq=False)
class HandPath:
    """One stroke, sampled evenly from its start to its end, in full-size pixels.

    Attributes:
        at: Where the hand is, `(n, 2)`.
        run: How far it has gone, `(n,)`, as are the rest.
        press: How hard it presses, wavering.
        lean: How far the brush leans.
        speed: How fast it goes.
        half: Half the width of the brush on the paper.
        front: How far the root of the hairs lies in front of the hand: half the width of a brush
            pressed right down, and nothing as it lifts, though its hairs stand as wide.
        trail: How far the tip lies behind the hand.
        axis: The direction from the hand to the tip, `(n, 2)`, the lean included.
        swing: How far the tip swings sideways in a step.
    """

    at: np.ndarray
    run: np.ndarray
    press: np.ndarray
    lean: np.ndarray
    speed: np.ndarray
    half: np.ndarray
    front: np.ndarray
    trail: np.ndarray
    axis: np.ndarray
    swing: np.ndarray


def hand_path(
    stroke: BrushStroke, points: np.ndarray, step_px: float, rng: np.random.Generator
) -> HandPath:
    """The hand and the brush at every step of a stroke.

    Args:
        stroke: The stroke, whose own points are not read.
        points: Its points in full-size pixels.
        step_px: How far apart the samples are; a short stroke has at least eight.
        rng: The generator the hand's unsteadiness is drawn from.
    """
    width = stroke.tuft.width_px
    at, run = _curve(points, step_px)
    share = run / run[-1]
    press = values_at(stroke.press, share)
    waver = [
        k * wander(run / (cell * width), rng)
        for k, cell in zip(_PRESS_WAVER, _PRESS_CELL, strict=True)
    ]
    press = np.clip(press * (1 + waver[0] + waver[1]), 0, MOST_PRESS)
    ahead = np.gradient(at, axis=0)
    ahead /= np.maximum(np.hypot(ahead[:, 0], ahead[:, 1]), 1e-9)[:, None]
    stray = _STRAY * width * wander(run / (_STRAY_CELL * width), rng)
    stray += _SHAKE_PX * wander(run / _SHAKE_CELL_PX, rng)
    at = at + stray[:, None] * np.stack([-ahead[:, 1], ahead[:, 0]], axis=1)
    trail = _LAID * stroke.tuft.length * width * press * _shown(run, width, stroke.hidden)
    lean = values_at(stroke.lean, share)
    heading = _dragged(at, np.maximum(trail, _LEAST_LAID * width), -ahead[0])
    heading += lean * math.pi / 2
    half = _half_width(stroke, press)
    return HandPath(
        at=at,
        run=run,
        press=press,
        lean=lean,
        speed=values_at(stroke.speed, share),
        half=half,
        front=np.minimum(half, 0.5 * width * press),
        trail=trail,
        axis=np.stack([np.cos(heading), np.sin(heading)], axis=1),
        swing=np.abs(np.gradient(heading)) * np.maximum(trail, 1.0),
    )


def values_at(given: AlongStroke, places: np.ndarray) -> np.ndarray:
    """What a stroke's values are at each place from 0 to 1, by a cubic that never overshoots.

    Source: `monotone-cubic` in docs/explanation/references.md.
    """
    values = np.asarray(given, np.float64)
    if not values.ndim:
        return np.full(len(places), float(values))
    if values.ndim == _PAIRS:
        knots, values = values[:, 0], values[:, 1]
    else:
        knots = np.linspace(0, 1, len(values))
    gaps = np.diff(knots)
    rise = np.diff(values) / gaps
    slope = np.concatenate([rise[:1], np.zeros(len(rise) - 1), rise[-1:]])
    before, after = rise[:-1], rise[1:]
    same = before * after > 0
    slope[1:-1][same] = 2 * (before * after)[same] / (before + after)[same]
    i = np.clip(np.searchsorted(knots, places, side="right") - 1, 0, len(gaps) - 1)
    t = (places - knots[i]) / gaps[i]
    held = (1 + 2 * t) * (1 - t) ** 2 * values[i] + t * t * (3 - 2 * t) * values[i + 1]
    return held + gaps[i] * t * (1 - t) * ((1 - t) * slope[i] - t * slope[i + 1])


def _curve(points: np.ndarray, step_px: float) -> tuple[np.ndarray, np.ndarray]:
    """A centripetal Catmull-Rom curve through the points, evenly sampled, and the way gone.

    Centripetal, so that points unevenly spaced make neither a loop nor a cusp.

    Source: `centripetal-catmull-rom` in docs/explanation/references.md.
    """
    moved = np.concatenate([[True], np.diff(points, axis=0).any(axis=1)])
    p = points[moved]
    p = np.concatenate([[2 * p[0] - p[1]], p, [2 * p[-1] - p[-2]]])
    chord = np.hypot(*np.diff(p, axis=0).T)
    knot = np.sqrt(chord)[:, None]
    rise = np.diff(p, axis=0) / knot
    slope = rise[:-1] + rise[1:] - (p[2:] - p[:-2]) / (knot[:-1] + knot[1:])
    span = knot[1:-1]
    a, b = slope[:-1] * span, slope[1:] * span
    count = max(math.ceil(chord[1:-1].max() / step_px), _FEWEST_A_PIECE)
    t = np.linspace(0, 1, count, endpoint=False)[None, :, None]
    start, end = p[1:-2, None], p[2:-1, None]
    pieces = (1 + 2 * t) * (1 - t) ** 2 * start + t * t * (3 - 2 * t) * end
    pieces = pieces + t * (1 - t) * ((1 - t) * a[:, None] - t * b[:, None])
    dense = np.concatenate([pieces.reshape(-1, 2), p[-2:-1]])
    gone = np.concatenate([[0.0], np.cumsum(np.hypot(*np.diff(dense, axis=0).T))])
    run = np.linspace(0, gone[-1], max(math.ceil(gone[-1] / step_px) + 1, _FEWEST))
    return np.stack([np.interp(run, gone, dense[:, k]) for k in (0, 1)], axis=1), run


def _half_width(stroke: BrushStroke, press: np.ndarray) -> np.ndarray:
    """Half the brush's width at each pressure: a splayed brush keeps its width as it lifts."""
    apart = stroke.tuft.split * (1 - 0.6 * stroke.dip.wet)
    width = (1 - apart) * press**_CLOSED + apart * np.minimum(press, 1) ** _SPLAYED
    hairline = _HAIRLINE_PX * np.minimum(press / _TOUCH, 1)
    return 0.5 * np.maximum(stroke.tuft.width_px * width, hairline)


def _shown(run: np.ndarray, width: float, hidden: tuple[bool, bool]) -> np.ndarray:
    """The share of the trail that shows at each step: little of it at a hidden end."""
    shown = np.ones(len(run))
    for tucked, gone in zip(hidden, (run, run[-1] - run), strict=True):
        if tucked:
            shown = np.minimum(shown, _TUCKED + (1 - _TUCKED) * gone / (_STRETCH * width))
    return shown


def _dragged(at: np.ndarray, trail: np.ndarray, first: np.ndarray) -> np.ndarray:
    """The angle from the hand to a tip it drags, at every step: a tractrix.

    Source: `tractrix` in docs/explanation/references.md.
    """
    ux, uy = float(first[0]), float(first[1])
    tip_x, tip_y = float(at[0, 0] + ux * trail[0]), float(at[0, 1] + uy * trail[0])
    angles = np.empty(len(at))
    for i, ((x, y), length) in enumerate(zip(at.tolist(), trail.tolist(), strict=True)):
        dx, dy = tip_x - x, tip_y - y
        away = math.hypot(dx, dy)
        if away > _UNDER_HAND:
            ux, uy = dx / away, dy / away
        angles[i] = math.atan2(uy, ux)
        tip_x, tip_y = x + ux * length, y + uy * length
    return np.unwrap(angles)
