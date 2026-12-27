"""What the hand and the brush do along each stroke: where it is, how wide it lies, where its tip is.

Key names: `HandPath`, strokes sampled evenly; `hand_path`, which makes it; `values_at`, a
pressure or a lean read at any place along a stroke.

The hand is not a plotter: its pressure and its line waver. The tip is dragged behind it like a
weight on a string, so it cuts the corner on a turn and swings back in line afterwards.

Strokes of one number of points and of steps are worked together, a stroke to a row, because a short
stroke's time goes in calls and not in arithmetic. It works at full size and knows no sheet, no
ink and no hairs.

Invariants: samples are evenly spaced; a value between two others stays between them; the axis is
a unit vector from the hand to the tip; a stroke is the same whichever strokes it is worked with.
"""

import math
from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np
import numpy.typing as npt

from pyntpot.ink.tuft import MOST_PRESS, BrushStroke
from pyntpot.ink.tuft_noise import Generators, wander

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
#: A tip nearer the hand than this, in pixels, keeps the direction it had.
_UNDER_HAND = 1e-6
#: The rank of `(place, value)` pairs.
_PAIRS = 2


@dataclass(frozen=True, eq=False)
class HandPath:
    """Strokes sampled evenly from start to end, in full-size pixels, a stroke to a row.

    Attributes:
        at: Where the hand is, `(strokes, steps, 2)`.
        run: How far it has gone, `(strokes, steps)`, as are the rest.
        press: How hard it presses, wavering.
        lean: How far the brush leans.
        speed: How fast it goes.
        half: Half the width of the brush on the paper.
        front: How far the root of the hairs lies in front of the hand: half the width of a brush
            pressed right down, and nothing as it lifts, though its hairs stand as wide.
        trail: How far the tip lies behind the hand.
        axis: The direction from the hand to the tip, `(strokes, steps, 2)`, the lean included.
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
    strokes: Sequence[BrushStroke], points: np.ndarray, steps: int, rngs: Generators
) -> HandPath:
    """The hand and the brush at every step of each stroke.

    Args:
        strokes: The strokes, whose own points are not read.
        points: Their points in full-size pixels, `(strokes, points, 2)`, none the same as the
            one before it.
        steps: How many samples each has.
        rngs: The generators each hand's unsteadiness is drawn from.
    """
    width = np.array([stroke.tuft.width_px for stroke in strokes])[:, None]
    at, run = _curve(points, steps)
    share = np.linspace(0, 1, steps)
    press, lean, speed = (
        np.stack([values_at(getattr(stroke, name), share) for stroke in strokes])
        for name in ("press", "lean", "speed")
    )
    waver = [
        k * wander(run / (cell * width), rngs)
        for k, cell in zip(_PRESS_WAVER, _PRESS_CELL, strict=True)
    ]
    press = np.clip(press * (1 + waver[0] + waver[1]), 0, MOST_PRESS)
    ahead = np.gradient(at, axis=1)
    ahead /= np.maximum(np.hypot(ahead[..., 0], ahead[..., 1]), 1e-9)[..., None]
    stray = _STRAY * width * wander(run / (_STRAY_CELL * width), rngs)
    stray += _SHAKE_PX * wander(run / _SHAKE_CELL_PX, rngs)
    at = at + stray[..., None] * np.stack([-ahead[..., 1], ahead[..., 0]], axis=-1)
    length = np.array([stroke.tuft.length for stroke in strokes])[:, None]
    trail = _LAID * length * width * press
    for one, stroke in enumerate(strokes):
        if any(stroke.hidden):
            trail[one] *= _shown(run[one], stroke.tuft.width_px, stroke.hidden)
    heading = _dragged(at, np.maximum(trail, _LEAST_LAID * width), -ahead[:, 0])
    heading += lean * math.pi / 2
    half = _half_width(strokes, width, press)
    return HandPath(
        at=at,
        run=run,
        press=press,
        lean=lean,
        speed=speed,
        half=half,
        front=np.minimum(half, 0.5 * width * press),
        trail=trail,
        axis=np.stack([np.cos(heading), np.sin(heading)], axis=-1),
        swing=np.abs(np.gradient(heading, axis=1)) * np.maximum(trail, 1.0),
    )


def values_at(given: npt.ArrayLike, places: np.ndarray) -> np.ndarray:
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


def _curve(points: np.ndarray, steps: int) -> tuple[np.ndarray, np.ndarray]:
    """A centripetal Catmull-Rom curve through each row of points, evenly sampled, and the way gone.

    Centripetal, so that points unevenly spaced make neither a loop nor a cusp.

    Source: `centripetal-catmull-rom` in docs/explanation/references.md.
    """
    first, last = 2 * points[:, :1] - points[:, 1:2], 2 * points[:, -1:] - points[:, -2:-1]
    p = np.concatenate([first, points, last], axis=1)
    between = np.diff(p, axis=1)
    knot = np.sqrt(np.hypot(between[..., 0], between[..., 1]))[..., None]
    rise = between / knot
    slope = rise[:, :-1] + rise[:, 1:] - (p[:, 2:] - p[:, :-2]) / (knot[:, :-1] + knot[:, 1:])
    span = knot[:, 1:-1]
    a, b = (slope[:, :-1] * span)[:, :, None], (slope[:, 1:] * span)[:, :, None]
    t = np.linspace(0, 1, steps, endpoint=False)[:, None]
    start, end = p[:, 1:-2, None], p[:, 2:-1, None]
    pieces = (1 + 2 * t) * (1 - t) ** 2 * start + t * t * (3 - 2 * t) * end
    pieces = pieces + t * (1 - t) * ((1 - t) * a - t * b)
    dense = np.concatenate([pieces.reshape(len(p), -1, 2), points[:, -1:]], axis=1)
    moved = np.diff(dense, axis=1)
    gone = np.zeros(dense.shape[:2])
    np.cumsum(np.hypot(moved[..., 0], moved[..., 1]), axis=1, out=gone[:, 1:])
    run = np.linspace(0, gone[:, -1], steps, axis=1)
    at = np.empty((len(p), steps, 2))
    for own, asked, way, line in zip(at, run, gone, dense, strict=True):
        own[:, 0], own[:, 1] = (np.interp(asked, way, line[:, k]) for k in (0, 1))
    return at, run


def _half_width(strokes: Sequence[BrushStroke], width: np.ndarray, press: np.ndarray) -> np.ndarray:
    """Half the brush's width at each pressure: a splayed brush keeps its width as it lifts."""
    apart = np.array([s.tuft.split * (1 - 0.6 * s.dip.wet) for s in strokes])[:, None]
    share = (1 - apart) * press**_CLOSED + apart * np.minimum(press, 1) ** _SPLAYED
    hairline = _HAIRLINE_PX * np.minimum(press / _TOUCH, 1)
    return 0.5 * np.maximum(width * share, hairline)


def _shown(run: np.ndarray, width: float, hidden: tuple[bool, bool]) -> np.ndarray:
    """The share of the trail that shows at each step: little of it at a hidden end."""
    shown = np.ones(len(run))
    for tucked, gone in zip(hidden, (run, run[-1] - run), strict=True):
        if tucked:
            shown = np.minimum(shown, _TUCKED + (1 - _TUCKED) * gone / (_STRETCH * width))
    return shown


def _dragged(at: np.ndarray, trail: np.ndarray, first: np.ndarray) -> np.ndarray:
    """The angle from each hand to a tip it drags, at every step: a tractrix."""
    angles = []
    for way, lengths, ahead in zip(at.tolist(), trail.tolist(), first.tolist(), strict=True):
        ux, uy = ahead
        tip_x, tip_y = way[0][0] + ux * lengths[0], way[0][1] + uy * lengths[0]
        turned = []
        for (x, y), length in zip(way, lengths, strict=True):
            dx, dy = tip_x - x, tip_y - y
            away = math.hypot(dx, dy)
            if away > _UNDER_HAND:
                ux, uy = dx / away, dy / away
            turned.append(math.atan2(uy, ux))
            tip_x, tip_y = x + ux * length, y + uy * length
        angles.append(turned)
    return np.unwrap(np.array(angles), axis=1)
