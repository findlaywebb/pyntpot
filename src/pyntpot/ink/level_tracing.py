"""The lines along which a field is at a level: a hill's contours.

Key functions: `level_lines`, from a field and a level to lines; `crossed`, what it and `traced` walk:
from each place where a level is crossed to the next.

A line runs with the higher ground on its right as it is seen on the paper, x to the right and y down.
One that meets the plate's edge, or ground whose height is not known, starts and ends there. The others are rings.

It smooths nothing and draws nothing.

Invariants: no line passes a square of four pixels one of which is not finite; a ring's first point is
its last, and lies level with the ring's middle, as far to the right as the ring goes there. So a ring starts in
one place however finely the field is sampled.
"""

import numpy as np

#: For each way four pixels round a corner can be over a level (1, 2, 4 and 8, clockwise from the top left),
#: the sides a line comes in by and goes out by: 0 above, 1 right, 2 below, 3 left.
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


def level_lines(field: np.ndarray, level: float) -> list[np.ndarray]:
    """The lines along which a field is at a level.

    Source: `marching-squares` in docs/explanation/references.md.

    Args:
        field: An `(h, w)` array. Where it is not finite it is not known, and no line goes there.
        level: The level.

    Returns:
        One `(n, 2)` array a line of x and y in pixels, the first pixel's middle at (0.5, 0.5): those
        that end first, and then the rings.
    """
    onward, places = crossed(field, level, 0.5)
    heads = sorted(onward.keys() - onward.values())
    lines = [_walked(onward, places, head) for head in heads]
    # What is left is rings: each is walked once, from the first of its crossings.
    for start in sorted(onward):
        if start in onward:
            lines.append(_from_the_right(_walked(onward, places, start)))
    return lines


def crossed(
    field: np.ndarray, level: float, first: float
) -> tuple[dict[int, int], dict[int, tuple[float, float]]]:
    """From each crossing of a level to the next, and where each is.

    A crossing is where the level is passed between two neighbouring pixels. It is numbered by the
    first of them, with those between a pixel and the one below it after all the others.

    Args:
        field: An `(h, w)` array.
        level: The level. A pixel at it is over it.
        first: Where the middle of the first pixel is, across and down.
    """
    h, w = field.shape
    on = (field >= level).astype(np.int8)
    ways = on[:-1, :-1] + 2 * on[:-1, 1:] + 4 * on[1:, 1:] + 8 * on[1:, :-1]
    known = np.isfinite(field)
    ways[~(known[:-1, :-1] & known[:-1, 1:] & known[1:, 1:] & known[1:, :-1])] = 0
    starts, ends = [], []
    for way, runs in _WAYS.items():
        rows, columns = np.nonzero(ways == way)
        top = rows * w + columns
        sides = (top, h * w + top + 1, top + w, h * w + top)
        for start, end in runs:
            starts.append(sides[start])
            ends.append(sides[end])
    start, end = np.concatenate(starts), np.concatenate(ends)
    order = np.argsort(start)[::-1]
    both = np.union1d(start, end)
    return (
        dict(zip(start[order].tolist(), end[order].tolist(), strict=True)),
        dict(zip(both.tolist(), _places(field, level, both, first), strict=True)),
    )


def _places(
    field: np.ndarray, level: float, crossings: np.ndarray, first: float
) -> list[tuple[float, float]]:
    """Where each crossing is, between the middles of its two pixels."""
    h, w = field.shape
    downward = crossings >= h * w
    top = crossings - h * w * downward
    here = field.flat[top].astype(np.float64)
    there = field.flat[top + np.where(downward, w, 1)].astype(np.float64)
    share = (level - here) / (there - here)
    row, column = np.divmod(top, w)
    x = column + first + np.where(downward, 0.0, share)
    y = row + first + np.where(downward, share, 0.0)
    return list(zip(x.tolist(), y.tolist(), strict=True))


def _walked(
    onward: dict[int, int], places: dict[int, tuple[float, float]], start: int
) -> np.ndarray:
    """The line from a crossing until it ends or is back where it started, taken out of what is left to walk."""
    line, at = [places[start]], onward.pop(start)
    while at in onward:
        line.append(places[at])
        at = onward.pop(at)
    return np.array([*line, places[at]])


def _from_the_right(ring: np.ndarray) -> np.ndarray:
    """A ring turned to start level with its middle, at its rightmost place there."""
    x, y = ring.T
    middle = (y.min() + y.max()) / 2
    over = y >= middle
    legs = np.flatnonzero(over[1:] != over[:-1])
    share = (middle - y[legs]) / (y[legs + 1] - y[legs])
    across = x[legs] + share * (x[legs + 1] - x[legs])
    most = across.argmax()
    leg, start = legs[most], [(across[most], middle)]
    return np.concatenate([start, ring[leg + 1 : -1], ring[: leg + 1], start])
