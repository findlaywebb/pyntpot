"""Water-lines: the lines an engraver shades water with, along the shore and opening out from it.

Key function: `water_lines`, those of some shapes, the nearest to the shore first.

It works in full-size pixels and draws nothing.

Invariants: a line is as far from the nearest shore all along as it was told to be, to within two pixels; none crosses
another or the shore. Only an outline is a shore: the edge of the box that a shape is cut at is not one.
"""

import collections
from collections.abc import Sequence

import numpy as np

from pyntpot.charts.clipping import lines_within
from pyntpot.ink import Box, blurred, edge_distance, filled

#: How far from the shore a line is, in pixels: its number by the first, and the square of that by the second. The
#: spaces between them open from 7 pixels at the shore to 17 at the eighth line.
_OUT_PX, _OPENING_PX = 6.3, 0.71
#: The step of the grid that distances are taken on, in pixels, and how far they are smoothed, in steps.
_GRID_PX, _SMOOTHED = 2, 1.5
#: The shortest line that is kept, in pixels, and how much longer that is for each line further out.
_LEAST_PX, _LONGER_PX = 26.0, 9.0
#: The four sides of a cell, each as the corner it starts from and the way it runs, as row and column.
_SIDES = (((0, 0), (0, 1)), ((0, 1), (1, 0)), ((1, 0), (0, 1)), ((0, 0), (1, 0)))

type _Crossing = tuple[int, int, int]


def distance_out(line: int) -> float:
    """How far from the shore a line is, in pixels, counted from 1 at the shore."""
    return _OUT_PX * line + _OPENING_PX * line**2


def water_lines(
    shapes: Sequence[np.ndarray], holes: Sequence[np.ndarray], box: Box, count: int
) -> list[list[np.ndarray]]:
    """The lines in some shapes, for each distance from the shore the lines at it, cut off at a box.

    Args:
        shapes: The outlines of the water, in full-size pixels.
        holes: Those of the islands in it.
        box: What the lines are cut off at.
        count: How many distances there are. A lake that is too narrow for the last of them has fewer.
    """
    margin = distance_out(count) + 4 * _GRID_PX
    corners = np.concatenate([np.asarray(ring, np.float64) for ring in shapes])
    low = np.maximum(corners.min(axis=0), box[:2]) - margin
    high = np.minimum(corners.max(axis=0), box[2:]) + margin
    if (high - low <= 2 * margin).any():
        return []
    w, h = np.ceil((high - low) / _GRID_PX).astype(int).tolist()
    rings, bare = (
        [(np.asarray(ring, np.float64) - low) / _GRID_PX for ring in some]
        for some in (shapes, holes)
    )
    water = filled(rings, w=w, h=h, holes=bare)
    wet = water > 0.5  # noqa: PLR2004 - half a cell
    if wet.all() or not wet.any():
        return []
    away = blurred(edge_distance(water).astype(np.float32) * _GRID_PX, _SMOOTHED)
    away = np.where(wet, away, -1.0)
    out = []
    for n in range(1, count + 1):
        placed = [(line + 0.5) * _GRID_PX + low for line in _level_lines(away, distance_out(n))]
        least = _LEAST_PX + _LONGER_PX * (n - 1)
        kept = lines_within(placed, box)
        out.append([line for line in kept if np.hypot(*np.diff(line, axis=0).T).sum() > least])
    return out


def _level_lines(field: np.ndarray, level: float) -> list[np.ndarray]:
    """The lines along which a field is at a level, by marching squares, each `(n, 2)` points of column and row."""
    above = field >= level
    cells = above[:-1, :-1] ^ above[:-1, 1:] | above[1:, :-1] ^ above[1:, 1:]
    cells |= above[:-1, :-1] ^ above[1:, :-1]
    links: dict[_Crossing, list[_Crossing]] = collections.defaultdict(list)
    places: dict[_Crossing, tuple[float, float]] = {}
    for r, c in np.argwhere(cells).tolist():
        found = []
        for (dr, dc), (down, across) in _SIDES:
            one, other = (r + dr, c + dc), (r + dr + down, c + dc + across)
            if above[one] == above[other]:
                continue
            share = float((level - field[one]) / (field[other] - field[one]))
            key = (*one, across)
            places[key] = (one[1] + share * across, one[0] + share * down)
            found.append(key)
        for one, other in zip(found[::2], found[1::2], strict=True):
            links[one].append(other)
            links[other].append(one)
    return _joined(links, places)


def _joined(
    links: dict[_Crossing, list[_Crossing]], places: dict[_Crossing, tuple[float, float]]
) -> list[np.ndarray]:
    """The crossings walked from one to the next: the lines that end first, then the rings."""
    left = {key: list(near) for key, near in links.items()}
    out = []
    for start in sorted(left, key=lambda key: (len(links[key]), key)):
        if not left[start]:
            continue
        walk = [start]
        while left[walk[-1]]:
            here = walk[-1]
            onward = left[here].pop()
            left[onward].remove(here)
            walk.append(onward)
        out.append(np.array([places[key] for key in walk]))
    return out
