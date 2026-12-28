"""What follows a shore: the lines that shade the water off it, and the band of colour along its inside.

Key functions: `sea_lines`, the water-lines of a map's sea; `edging`, how strong a colour is that is laid in a band along an outline.

It draws nothing and works in full-size pixels.

Invariants: the edge of a map is no shore, though land and sea stop there; an island is ringed no further out than it is large, and a
speck not at all, or each rock in the ocean would be a target.
"""

from collections.abc import Sequence
from itertools import zip_longest

import numpy as np

from pyntpot.atlas.map_panel import MapPanel
from pyntpot.atlas.standing import holds_points
from pyntpot.charts import Coloured, Tone
from pyntpot.charts.water_lines import distance_out, water_lines
from pyntpot.ink import edge_distance, filled

#: The smallest island that has lines round it, across its longer side in pixels.
_SPECK_PX = 10.0
#: How many times as long as it is far out the ring round an island is at the least.
_RING = 2.6
#: How large the squares are that a band is measured on, in pixels, and at the most as a share of its width.
_STEP_PX, _STEPS = 2.0, 6
#: How much of a band has the whole of its colour, from the shore in, before that goes off.
_WHOLE = 0.45
#: How many corners a box has.
_CORNERS = 4


def sea_lines(on: MapPanel, sea: Sequence[Coloured], count: int) -> list[list[np.ndarray]]:
    """The lines that shade a map's sea, for each distance from the shore the lines at it, the nearest first.

    Args:
        on: The map.
        sea: What of it is sea, as `sea_shapes` gives it.
        count: How many distances there are.
    """
    if not count:
        return []
    left, top, right, foot = on.box
    past = 2 * distance_out(count)
    # The open sea goes on past the map, so that its edge is no shore.
    beyond = np.array(
        [
            (left - past, top - past),
            (right + past, top - past),
            (right + past, foot + past),
            (left - past, foot + past),
        ]
    )
    shores = [ring for ring in sea[0].holes if np.ptp(ring, axis=0).max() >= _SPECK_PX]
    waters = [([beyond], shores), *((each.shapes, each.holes) for each in sea[1:])]
    every = [water_lines(shapes, holes, on.box, count) for shapes, holes in waters]
    islands = np.array([ring[0] for ring in shores]).reshape(-1, 2)
    kept: list[list[np.ndarray]] = []
    for n, at in enumerate(zip_longest(*every, fillvalue=[]), start=1):
        within = kept[-1] if kept else None
        lines = [line for some in at for line in some]
        kept.append(
            [line for line in lines if not _is_target(line, distance_out(n), islands, within)]
        )
    return [[piece for line in some for piece in _on_it(line, on)] for some in kept]


def _is_target(
    line: np.ndarray, out_px: float, islands: np.ndarray, within: list[np.ndarray] | None
) -> bool:
    """Whether a line is a ring round land that is small beside how far out the ring is, or has no ring inside it where it should have."""
    if np.abs(line[0] - line[-1]).max() >= 1:
        return False
    low, high = line.min(axis=0), line.max(axis=0)
    if float((high - low).max()) < _RING * out_px:
        return True
    if within is None:
        return False
    round_land = holds_points(line, islands[((islands > low) & (islands < high)).all(axis=1)])
    return bool(round_land.any()) and not any(
        (some[0] > low).all() and (some[0] < high).all() and holds_points(line, some[:1])[0]
        for some in within
    )


def _on_it(line: np.ndarray, on: MapPanel) -> list[np.ndarray]:
    """What of a line in a map's box is on the map itself, which may be round."""
    if len(on.rim) == _CORNERS:
        return [line]
    inside = holds_points(on.rim, line)
    parts = np.split(line, np.flatnonzero(np.diff(inside)) + 1)
    return [part for part in parts[0 if inside[0] else 1 :: 2] if len(part) > 1]


def edging(
    on: MapPanel, outlines: Sequence[np.ndarray], holes: Sequence[np.ndarray], wide_px: float
) -> Tone:
    """How strong a colour is that is laid in a band along the inside of an area: all of it at the shore, and none past the band.

    Args:
        on: The map.
        outlines: The outlines of the area.
        holes: Those of what is left out of it.
        wide_px: How wide the band is, in full-size pixels.
    """
    left, top, right, foot = on.box
    step = min(_STEP_PX, wide_px / _STEPS)
    w, h = max(round((right - left) / step), 1), max(round((foot - top) / step), 1)
    size = np.array([(right - left) / w, (foot - top) / h])
    placed, bare = ([(ring - (left, top)) / size for ring in rings] for rings in (outlines, holes))
    area = filled(placed, w=w, h=h, holes=bare)
    # What is past the edge of a round map is not water.
    area = np.minimum(area + 1 - filled([(on.rim - (left, top)) / size], w=w, h=h), 1)
    if area.max() < 0.5 or area.min() > 0.5:  # noqa: PLR2004 - half a square: no shore is on the map
        return Tone(np.zeros((1, 1)), on.box)
    inward = np.maximum(edge_distance(area) * size.mean() / wide_px, 0)
    return Tone(1 - _smooth((inward - _WHOLE) / (1 - _WHOLE)), on.box)


def _smooth(share: np.ndarray) -> np.ndarray:
    """0 to 1 without a corner at either end."""
    t = np.clip(share, 0, 1)
    return t * t * (3 - 2 * t)
