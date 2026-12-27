"""The lakes of the carried set on a map: what is cut out of the land, and the shores that are drawn.

Key function: `lakes_on`, those of a map that are large enough on it to be seen.

It draws nothing.

Invariants: waters that open into one another, such as Lake Michigan and Lake Huron, are one lake with no line between them; an island
in a lake is land.
"""

from collections import defaultdict
from collections.abc import Sequence
from dataclasses import dataclass
from functools import cache
from itertools import pairwise

import numpy as np

from pyntpot.atlas.carried import lines_held
from pyntpot.atlas.map_panel import MapPanel
from pyntpot.atlas.page_cutting import on_page_shapes
from pyntpot.atlas.sphere import vectors
from pyntpot.atlas.standing import holds_points, square_px

#: The smallest lake that is cut out of the land, in square pixels: about seven by seven.
_LEAST_PX = 50.0
#: What the set's degrees are whole numbers of.
_GRAIN = 1000


@dataclass(frozen=True)
class LakesOnPage:
    """The lakes of a map, in full-size pixels.

    Attributes:
        water: Their outlines.
        islands: The outlines of the land in them.
    """

    water: tuple[np.ndarray, ...] = ()
    islands: tuple[np.ndarray, ...] = ()

    def shores(self, land: Sequence[np.ndarray] | None = None) -> list[np.ndarray]:
        """The lines round the lakes and their islands: all of them, or what lies in the outlines of some land."""
        every = [np.concatenate([ring, ring[:1]]) for ring in (*self.water, *self.islands)]
        if land is None:
            return every
        lines: list[np.ndarray] = []
        for closed in every:
            low, high = closed.min(axis=0), closed.max(axis=0)
            near = [
                ring
                for ring in land
                if (ring.min(axis=0) <= high).all() and (ring.max(axis=0) >= low).all()
            ]
            inside = np.zeros(len(closed), bool)
            for ring in near:
                inside |= holds_points(ring, closed)
            parts = np.split(closed, np.flatnonzero(np.diff(inside)) + 1)
            first = bool(inside[0])
            lines += [part for part in parts[0 if first else 1 :: 2] if len(part) > 1]
        return lines


def lakes_on(panel: MapPanel) -> LakesOnPage:
    """The lakes that a map has and that are large enough on it to be seen."""
    water, islands = on_page_shapes(_rings(), panel)
    seen = [ring for ring in water if square_px(ring) >= _LEAST_PX]
    kept = [
        ring
        for ring in islands
        if square_px(ring) >= 1 and any(holds_points(lake, ring[:1])[0] for lake in seen)
    ]
    return LakesOnPage(tuple(seen), tuple(kept))


@cache
def _rings() -> tuple[np.ndarray, ...]:
    """Every lake and every island in one, as vectors: a lake with its inside on the left, and an island with it on the right."""
    after: dict[tuple[int, int], list[tuple[int, int]]] = defaultdict(list)
    for line in _once(lines_held("lake")):
        # The set's rings run clockwise round the water, so each is turned about.
        points = [(int(x), int(y)) for x, y in np.rint(line[::-1] * _GRAIN).tolist()]
        for one, other in pairwise(points):
            if one in after.get(other, ()):
                after[other].remove(one)
            else:
                after[one].append(other)
    rings = []
    for start in list(after):
        while after[start]:
            ring, here = [start], after[start].pop()
            while here != start:
                ring.append(here)
                here = after[here].pop()
            if len(ring) > 2:  # noqa: PLR2004 - there and back is no area
                rings.append(vectors(np.array(ring, np.float64) / _GRAIN))
    return tuple(rings)


def _once(lines: Sequence[np.ndarray]) -> list[np.ndarray]:
    """Closed lines without those that say again what a larger one has: the set has Georgian Bay alone and as a part of Lake Huron."""
    # An island runs the other way about from a lake, and is no part of one.
    size = [square_px(line) * _way_about(line) for line in lines]
    corners = [set(map(tuple, np.rint(line * _GRAIN).tolist())) for line in lines]
    kept: list[int] = []
    for n in sorted(range(len(lines)), key=lambda n: -abs(size[n])):
        again = any(
            size[m] * size[n] > 0
            and 2 * _within(lines[n], lines[m], corners[n] & corners[m]) >= len(lines[n])
            for m in kept
            if (lines[n].min(axis=0) >= lines[m].min(axis=0)).all()
            and (lines[n].max(axis=0) <= lines[m].max(axis=0)).all()
        )
        if not again:
            kept.append(n)
    return [lines[n] for n in sorted(kept)]


def _within(line: np.ndarray, other: np.ndarray, shared: set[tuple[float, ...]]) -> int:
    """How many points of a line are corners of another or inside it."""
    on_it = np.array([tuple(p) in shared for p in np.rint(line * _GRAIN).tolist()])
    return int((on_it | holds_points(other, line)).sum())


def _way_about(ring: np.ndarray) -> int:
    """1 for a ring that runs one way about and -1 for one that runs the other."""
    x, y = (ring - ring[0]).T
    return 1 if np.dot(x, np.roll(y, -1)) > np.dot(y, np.roll(x, -1)) else -1
