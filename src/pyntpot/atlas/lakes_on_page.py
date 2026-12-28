"""The lakes of the carried set on a map: what is cut out of the land, and the shores that are drawn.

Key function: `lakes_on`, those of a map that are large enough on it to be seen.

It draws nothing.

Invariants: waters that open into one another, such as Lake Michigan and Lake Huron, are one lake with no line between them; an island
in a lake is land.
"""

from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np

from pyntpot.atlas.map_panel import MapPanel
from pyntpot.atlas.page_cutting import on_page_shapes
from pyntpot.atlas.standing import holds_points, square_px
from pyntpot.atlas.waters import lakes

#: The smallest lake that is cut out of the land, in square pixels: about seven by seven.
_LEAST_PX = 50.0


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
    water, islands = on_page_shapes(lakes().rings(), panel)
    seen = [ring for ring in water if square_px(ring) >= _LEAST_PX]
    kept = [
        ring
        for ring in islands
        if square_px(ring) >= 1 and any(holds_points(lake, ring[:1])[0] for lake in seen)
    ]
    return LakesOnPage(tuple(seen), tuple(kept))
