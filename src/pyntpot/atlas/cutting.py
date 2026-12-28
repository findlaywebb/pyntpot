"""Lines and shapes on the Earth cut where the globe is, and closed again along the cut.

Key functions: `cut_line`, the pieces of a line that a map has; `cut_shape`, an area as the outlines and holes that
a map has of it; `over_a_pole`, which steps of a line go over one.

They know no page: what they give is turned as the edge is, in radians, for a projection's `plane`. They put in
no points along a line, so a caller does that first (`sphere.along_great_circles`).

Invariants: a piece ends exactly on the edge; an area comes back as an area, so what runs along the edge is in a
shape and never in a line; an outline runs anticlockwise and a hole clockwise, whichever way the map is cut.
"""

from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np

from pyntpot.atlas.edges import Cap, Crossings, Seam, crossings
from pyntpot.atlas.sphere import holds

#: The fewest points of a shape, and of a line.
_SHAPE, _LINE = 3, 2
#: How near a pole both ends of a step are, as a latitude, and how far round it the step goes, for it to be over the pole.
_NEAR_A_POLE, _MOST_OF_A_TURN = np.radians(86.0), np.radians(100.0)


@dataclass(frozen=True)
class _Run:
    """A stretch of a ring from where it comes on to the map to where it goes off.

    Attributes:
        points: Its points, turned as the edge is, the first and the last on the edge.
        entered: The mark on the edge where it begins.
        left: The mark where it ends.
    """

    points: np.ndarray
    entered: float
    left: float


def cut_line(points: np.ndarray, edge: Seam | Cap) -> list[np.ndarray]:
    """The pieces of a line of vectors that a map has, turned as its edge is.

    A pole is a line on a map that is cut along a seam, so a line that goes over one is cut there as well, and does not run
    along it. One whose points are a degree apart is taken over a pole that it passes within 0.42 degrees of, and is then up to 0.31 degrees
    longer than it was. Nowhere else is a piece longer or shorter than its line.
    """
    if len(points) < _LINE:
        return []
    if isinstance(edge, Seam) and len(over := over_a_pole(edge.turned(points))):
        return _cut_at_poles(points, over, edge)
    turned, there = edge.turned(points), edge.has(points)
    found = crossings(edge, points[:-1], points[1:])
    pieces: list[np.ndarray] = []
    first, start = 0, turned[:0]
    on = bool(there[0])
    for n, row in enumerate(found.rows.tolist()):
        if found.leaves[n]:
            pieces.append(
                np.concatenate([start, turned[first : row + 1], found.left_at[n : n + 1]])
            )
        if found.enters[n]:
            start = found.entered_at[n : n + 1]
        first, on = row + 1, bool(found.enters[n])
    if on:
        pieces.append(np.concatenate([start, turned[first:]]))
    return [piece for piece in map(_without_repeats, pieces) if len(piece) >= _LINE]


def over_a_pole(turned: np.ndarray) -> np.ndarray:
    """Which steps of a line pass so near a pole that they turn most of the way round it."""
    lng = turned[:, 0]
    turns = np.abs((np.diff(lng) + np.pi) % (2 * np.pi) - np.pi)
    near = np.abs(turned[:, 1]) > _NEAR_A_POLE
    return np.flatnonzero((turns > _MOST_OF_A_TURN) & near[:-1] & near[1:])


def _cut_at_poles(points: np.ndarray, over: np.ndarray, edge: Seam) -> list[np.ndarray]:
    """The pieces of a line that goes over a pole, each up to it along its own meridian."""
    out: list[np.ndarray] = []
    for run in np.split(np.arange(len(points)), over + 1):
        pieces = cut_line(points[run], edge) if len(run) > 1 else [edge.turned(points[run])]
        if not pieces:
            continue
        if run[-1] < len(points) - 1:
            pieces[-1] = np.concatenate([pieces[-1], _pole_beyond(pieces[-1][-1])])
        if run[0] > 0:
            pieces[0] = np.concatenate([_pole_beyond(pieces[0][0]), pieces[0]])
        out += pieces
    return [piece for piece in map(_without_repeats, out) if len(piece) >= _LINE]


def _pole_beyond(turned: np.ndarray) -> np.ndarray:
    """The pole nearest a place, at the place's own longitude."""
    return np.array([[turned[0], np.copysign(np.pi / 2, turned[1])]])


def cut_shape(rings: Sequence[np.ndarray], edge: Seam | Cap) -> list[np.ndarray]:
    """An area as closed outlines and holes on a map, turned as its edge is; empty when the map has none of it.

    Args:
        rings: The outlines and the holes as vectors, each with the inside on its left and its first point not
            repeated. All holes and no outline is the Earth less those.
        edge: Where the globe is cut.
    """
    whole: list[np.ndarray] = []
    runs: list[_Run] = []
    for ring in rings:
        found = crossings(edge, ring, np.roll(ring, -1, axis=0))
        turned = edge.turned(ring)
        if len(found.rows):
            runs += _runs(turned, found)
        elif edge.has(ring[:1])[0]:
            whole.append(turned)
    if runs:
        whole += _joined(runs, edge)
    elif holds(rings, edge.on_it()):
        whole.append(edge.border(0.0, edge.round)[:-1])
    return [ring for ring in map(_without_repeats, whole) if len(ring) >= _SHAPE]


def _runs(turned: np.ndarray, found: Crossings) -> list[_Run]:
    """The stretches of a ring between where it comes on and where it goes off."""
    count = len(found.rows)
    out: list[_Run] = []
    for n in range(count):
        if not found.enters[n]:
            continue
        # The next crossing is always one where it goes off: on a seam every one is both, and on a circle they alternate.
        after = (n + 1) % count
        first, last = int(found.rows[n]) + 1, int(found.rows[after]) + 1
        between = (
            turned[first:last] if after > n else np.concatenate([turned[first:], turned[:last]])
        )
        points = [found.entered_at[n : n + 1], between, found.left_at[after : after + 1]]
        out.append(
            _Run(
                np.concatenate(points), float(found.entered_mark[n]), float(found.left_mark[after])
            )
        )
    return out


def _joined(runs: Sequence[_Run], edge: Seam | Cap) -> list[np.ndarray]:
    """Runs closed along the edge: from each one's end on to the next beginning, with the inside on the left."""
    onward = _paired([run.left for run in runs], [run.entered for run in runs])
    out, left = [], set(range(len(runs)))
    while left:
        at = first = min(left)
        points: list[np.ndarray] = []
        while True:
            left.discard(at)
            after = onward[at]
            ends, begins = runs[at].left, runs[after].entered
            points += [
                runs[at].points,
                edge.border(ends, begins if begins >= ends else begins + edge.round),
            ]
            at = after
            if at == first:
                break
        out.append(np.concatenate(points))
    return out


def _paired(ends: Sequence[float], begins: Sequence[float]) -> dict[int, int]:
    """For each end along an edge the beginning it is joined to: the next one on, and each beginning once.

    An outline that touches itself at the edge can put two ends before one beginning. The later of them then
    takes it, and the earlier the next.
    """
    marks = [(mark, 1, n) for n, mark in enumerate(begins)]
    # At one mark an end goes first, so that the two are joined there and not the long way round.
    marks += [(mark, 0, n) for n, mark in enumerate(ends)]
    waiting: list[int] = []
    pairs: dict[int, int] = {}
    free = set(range(len(begins)))
    for _, begins_here, n in sorted(marks) * 2:
        if begins_here:
            if waiting and n in free:
                pairs[waiting.pop()] = n
                free.discard(n)
        elif n not in pairs and n not in waiting:
            waiting.append(n)
    return pairs


def _without_repeats(points: np.ndarray) -> np.ndarray:
    """A line without the points that are the one before them again."""
    kept = np.append(True, (np.diff(points, axis=0) != 0).any(axis=1))
    return points[kept]
