"""The outline of a coverage mask: the rings that, filled, give it back.

Key function: `traced`, from a mask to closed lines.

A ring runs clockwise round what is covered and the other way round a hole, so it fills the same by
either fill rule.

It smooths nothing and draws nothing.

Invariants: every ring is closed; no ring crosses itself or another before it is simplified; what is
covered up to the mask's edge is closed along that edge.
"""

import math

import numpy as np

from pyntpot.ink.checks import checked
from pyntpot.ink.line_geometry import thinned

#: A pixel is inside where it is covered this much.
_LEVEL = 0.5
#: For each way four pixels round a corner can be covered (1, 2, 4 and 8, clockwise from the top left),
#: the sides an outline comes in by and goes out by: 0 above, 1 right, 2 below, 3 left.
_WAYS: dict[int, tuple[tuple[int, int], ...]] = {
    1: ((0, 3),),
    2: ((1, 0),),
    3: ((1, 3),),
    4: ((2, 1),),
    5: ((0, 3), (2, 1)),
    6: ((2, 0),),
    7: ((2, 3),),
    8: ((3, 2),),
    9: ((0, 2),),
    10: ((1, 0), (3, 2)),
    11: ((1, 2),),
    12: ((3, 1),),
    13: ((0, 1),),
    14: ((3, 0),),
}
#: The fewest points of a ring that encloses anything, its first point counted again at its end.
_FEWEST = 4
_PLANE = 2


def traced(mask: np.ndarray, tolerance: float) -> list[np.ndarray]:
    """The outline of what a mask covers.

    Source: `marching-squares` in docs/explanation/references.md.

    Args:
        mask: The coverage, `(h, w)` in 0 to 1.
        tolerance: The furthest, in pixels, a point left out may stand off the line.

    Returns:
        A closed `(n, 2)` line for each edge there is, outer edges and holes, in pixels, y down.
        One that encloses nothing once it is simplified is left out.

    Raises:
        ValueError: When the mask is not `(h, w)` or not finite, or the tolerance is under 0.
    """
    checked("mask", mask)
    if mask.ndim != _PLANE:
        raise ValueError(f"mask has shape {mask.shape}, and a mask is (h, w)")
    if not 0 <= tolerance < math.inf:
        raise ValueError(f"the tolerance is a distance of 0 or more, got {tolerance}")
    onward, places = _steps(np.pad(mask.astype(np.float64), 1))
    rings = []
    while onward:
        start, at = onward.popitem()
        ring = [places[start], places[at]]
        while at != start:
            at = onward.pop(at)
            ring.append(places[at])
        kept = thinned(np.array(ring), tolerance)
        if len(kept) >= _FEWEST:
            rings.append(kept)
    return rings[::-1]


def _steps(field: np.ndarray) -> tuple[dict[int, int], dict[int, tuple[float, float]]]:
    """From each crossing of the outline to the next, and where each is.

    A crossing is where the outline passes between two neighbouring pixels. It is numbered by the
    first of them, with those between a pixel and the one below it after all the others.
    """
    h, w = field.shape
    on = (field >= _LEVEL).astype(np.int8)
    ways = on[:-1, :-1] + 2 * on[:-1, 1:] + 4 * on[1:, 1:] + 8 * on[1:, :-1]
    starts, ends = [], []
    for way, runs in _WAYS.items():
        rows, columns = np.nonzero(ways == way)
        first = rows * w + columns
        sides = (first, h * w + first + 1, first + w, h * w + first)
        for start, end in runs:
            starts.append(sides[start])
            ends.append(sides[end])
    start, end = np.concatenate(starts), np.concatenate(ends)
    order = np.argsort(start)[::-1]
    return (
        dict(zip(start[order].tolist(), end[order].tolist(), strict=True)),
        dict(zip(start.tolist(), _places(field, start), strict=True)),
    )


def _places(field: np.ndarray, crossings: np.ndarray) -> list[tuple[float, float]]:
    """Where each crossing is, between the middles of its two pixels, on the mask before its margin."""
    h, w = field.shape
    downward = crossings >= h * w
    first = crossings - h * w * downward
    here, there = field.flat[first], field.flat[first + np.where(downward, w, 1)]
    share = (_LEVEL - here) / (there - here)
    row, column = np.divmod(first, w)
    x = column - 0.5 + np.where(downward, 0.0, share)
    y = row - 0.5 + np.where(downward, share, 0.0)
    return list(zip(x.tolist(), y.tolist(), strict=True))
