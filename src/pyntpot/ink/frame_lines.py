"""The straight furniture of a chart: a grid, a box, a brace, an arrow and an engraved border.

Key functions: `grid_lines`, `box_lines`, `brace` and `arrow`, which give plain lines, with no hand
in them and no ink, for `ruled` and then `ink_lines`; and `engraved_border`, which rules and inks the
heavy line and the fine one round a plate.

The first four know no sheet and work at full size. Words beside them are `pyntpot.letters`'.

Invariants: each of the four returns a new list of `(n, 2)` arrays, one a stroke, in the order a
hand would draw them.
"""

import math
from collections.abc import Sequence
from dataclasses import replace

import numpy as np

from pyntpot.ink.drawn_lines import bends, ruled
from pyntpot.ink.keyed import keyed_rng
from pyntpot.ink.pen import Pen
from pyntpot.ink.pen_inking import pen_density
from pyntpot.ink.polyline import Box, Point
from pyntpot.ink.sheet import Sheet

#: How far each barb of an arrow turns from its shaft, in radians.
_BARB = math.radians(24)
#: How a border's lines wander along their length: in weight, as a share, and to one side, in
#: pixels, each with how far apart its changes are.
_WEIGHT, _WEIGHT_PX, _ASIDE, _ASIDE_PX = 0.10, 130.0, 0.9, 190.0
#: How far past a corner the heavy line's ends run, in its own widths, so that the corner is full.
_FILLS_CORNER = 0.2
#: Points on each quarter turn of a brace.
_TURN_POINTS = 9
#: The most of half a brace that each of its quarter turns takes.
_TURN_SHARE = 0.5


def grid_lines(box: Box, xs: Sequence[float], ys: Sequence[float]) -> list[np.ndarray]:
    """Upright lines at each of `xs` and level ones at each of `ys`, from side to side of a box.

    Args:
        box: The grid's `(left, top, right, bottom)`.
        xs: Where the upright lines stand.
        ys: Where the level lines lie.

    Returns:
        The upright lines, each drawn down, then the level ones, each from the left.
    """
    left, top, right, bottom = box
    upright = [np.array([[x, top], [x, bottom]], np.float64) for x in xs]
    return upright + [np.array([[left, y], [right, y]], np.float64) for y in ys]


def box_lines(box: Box, inset_px: float = 0.0) -> list[np.ndarray]:
    """The four sides of a box, each a line of its own, so that each has its own corners.

    Args:
        box: The box's `(left, top, right, bottom)`.
        inset_px: How far inside the box they are drawn; under 0 is outside it.

    Returns:
        The top and the bottom from the left, then the left and the right from the top.
    """
    left, top, right, bottom = box
    left, top, right, bottom = left + inset_px, top + inset_px, right - inset_px, bottom - inset_px
    level = grid_lines((left, top, right, bottom), (), (top, bottom))
    return level + grid_lines((left, top, right, bottom), (left, right), ())


def brace(start: Point, end: Point, depth_px: float) -> list[np.ndarray]:
    """A curly brace from one point to another, as the two strokes a hand draws it in.

    Args:
        start: Where it begins.
        end: Where it ends.
        depth_px: How far its point stands off the line between them: to the right of the way from
            `start` to `end`, with y down, or to the left where it is under 0.

    Returns:
        Two strokes, from each end to the point.

    Raises:
        ValueError: When the two ends are the same point.
    """
    first, last = np.array(start, np.float64), np.array(end, np.float64)
    length = math.dist(start, end)
    if length == 0:
        raise ValueError("a brace needs two ends, and both are the same point")
    way = (last - first) / length
    out = np.array([-way[1], way[0]])
    turn = np.linspace(0, math.pi / 2, _TURN_POINTS)
    round_px = min(abs(depth_px), length / 2 * _TURN_SHARE)
    along = np.append(round_px * (1 - np.cos(turn)), length / 2 - round_px * (1 - np.sin(turn)))
    off = depth_px / 2 * np.append(np.sin(turn), 2 - np.cos(turn))
    rise = np.outer(off, out)
    return [first + np.outer(along, way) + rise, last - np.outer(along, way) + rise]


def arrow(line: np.ndarray | Sequence[Point], head_px: float = 9.0) -> list[np.ndarray]:
    """A line with an open head at its last point.

    Args:
        line: The shaft, `(n, 2)` points, two or more.
        head_px: The length of each barb.

    Returns:
        The shaft, then the two barbs, each drawn towards the tip.

    Raises:
        ValueError: When the line has no length at its end to point along.
    """
    shaft = np.array(line, np.float64)
    if len(shaft) < 2 or (shaft[-1] == shaft[-2]).all():  # noqa: PLR2004
        raise ValueError("an arrow needs a line whose last two points are apart")
    back = math.atan2(*(shaft[-2] - shaft[-1])[::-1])
    barbs = [back + side * _BARB for side in (-1, 1)]
    feet = [shaft[-1] + head_px * np.array([math.cos(a), math.sin(a)]) for a in barbs]
    return [shaft, *(np.stack([foot, shaft[-1]]) for foot in feet)]


def engraved_border(
    box: Box,
    sheet: Sheet,
    *,
    heavy_px: float = 5.4,
    fine_px: float = 1.5,
    gap_px: float = 4.5,
    seed: int = 0,
) -> np.ndarray:
    """The border of an engraved plate: a heavy line, a strip of paper and a fine line inside it.

    Neither line is even. Each swells and thins by up to a tenth of its width over a hand's breadth, and
    wanders up to a pixel to one side, so the paper between them widens and narrows; a corner is
    now and then overshot by a pixel or two.

    Args:
        box: The middle of the heavy line, `(left, top, right, bottom)` in render pixels.
        sheet: The paper. Its `scale` is what the three widths are multiplied by.
        heavy_px: The heavy line's width.
        fine_px: The fine line's width; 0 leaves it out.
        gap_px: The paper between them. Under about 2 the lines touch in places.
        seed: The seed.

    Returns:
        Density in 0 to 1, the size of the sheet.

    Raises:
        ValueError: When a width or the gap is not finite or under 0, or `heavy_px` is 0.
    """
    if not 0 <= gap_px < math.inf:
        raise ValueError(f"gap_px is a length of 0 or more, got {gap_px}")
    left, top, right, bottom = (side / sheet.scale for side in box)
    # A line this heavy is cut in several strokes of the burin, and is steady for it.
    # A plate is inked all at once, so no line on it runs dry.
    heavy = replace(Pen.ruling(heavy_px), vary=0.05, blob=0.05, lift_to=0.9, skip=0.1, dip_px=0.0)
    inset = heavy_px / 2 + gap_px + fine_px / 2
    full = _FILLS_CORNER * heavy_px
    lines = [(heavy, 0.0, full)] + (
        [(replace(Pen.ruling(fine_px), dip_px=0.0), inset, 0.0)] if fine_px else []
    )
    inked = []
    for nth, (pen, inside, past) in enumerate(lines):
        sides = [_past(side, past) for side in box_lines((left, top, right, bottom), inside)]
        strokes = ruled(sides, over_px=1.3, slack_px=0.5, seed=seed + nth)
        rng = keyed_rng(seed, "border", nth)
        strayed = [_wandering(stroke, rng) for stroke in strokes]
        drawn = [stroke * sheet.scale for stroke, _ in strayed]
        weights = [weight for _, weight in strayed]
        inked.append(pen_density(drawn, pen, sheet, seed=seed + nth, widths=weights))
    return np.max(inked, axis=0)


def _past(line: np.ndarray, by_px: float) -> np.ndarray:
    """A straight line made longer at both ends."""
    way = (line[1] - line[0]) / max(math.dist(*line), 1.0)
    return line + np.outer([-by_px, by_px], way)


def _wandering(stroke: np.ndarray, rng: np.random.Generator) -> tuple[np.ndarray, np.ndarray]:
    """A ruled stroke led slowly to one side and back, and its weight along it."""
    run = np.append(0.0, np.cumsum(np.hypot(*np.diff(stroke, axis=0).T)))
    way = (stroke[-1] - stroke[0]) / max(run[-1], 1.0)
    # Its ends stay where they were ruled, so the corners do.
    held = np.clip(np.minimum(run, run[-1] - run) / _ASIDE_PX, 0, 1)
    aside = _ASIDE * held * bends(run / _ASIDE_PX, rng)
    weight = 1 + _WEIGHT * bends(run / _WEIGHT_PX, rng)
    return stroke + np.outer(aside, [-way[1], way[0]]), weight
