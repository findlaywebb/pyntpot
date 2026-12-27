"""Many lines and areas of the Earth put on a page at once: cut where the map is, bent as it bends, and cut to its box.

Key functions: `on_page_lines`, `on_page_shapes`. They do for a coast of thousands of islands what `cutting` does for one
line, and only the few that meet an edge are gone through point by point.

Invariants: those of `cutting`; and what comes back is in full-size pixels and inside the map's box.
"""

from collections.abc import Sequence
from typing import TYPE_CHECKING

import numpy as np

from pyntpot.atlas.cutting import cut_line, cut_shape, over_a_pole
from pyntpot.atlas.edges import Seam, crossings
from pyntpot.atlas.sphere import holds
from pyntpot.charts.clipping import lines_within, shape_within
from pyntpot.ink import Box

if TYPE_CHECKING:
    from pyntpot.atlas.map_panel import MapPanel

#: The fewest points of a shape, and of a line.
_SHAPE, _LINE = 3, 2
#: How near two points of a line on the page are that one is enough for, in pixels.
_FINE_PX = 0.4


def on_page_lines(lines: Sequence[np.ndarray], panel: "MapPanel") -> list[np.ndarray]:
    """The pieces of some lines of vectors that are on a map, in the order of the lines."""
    lines = [line for line in lines if len(line) >= _LINE]
    out: list[np.ndarray] = []
    for line, placed in zip(lines, _uncut(lines, panel, closed=False), strict=True):
        cut = placed is None
        pieces = _in_pixels(cut_line(line, panel.projection.edge), panel) if cut else [placed]
        for piece in map(_thinned, pieces):
            out += [piece] if _inside(piece, panel.box) else _within(piece, panel.box)
    return [line for line in out if len(line) >= _LINE]


def _within(line: np.ndarray, box: Box) -> list[np.ndarray]:
    """What of a line is in a box."""
    return lines_within([line], box) if _near(line, box) else []


def on_page_shapes(
    rings: Sequence[np.ndarray], panel: "MapPanel"
) -> tuple[list[np.ndarray], list[np.ndarray]]:
    """What is on a map of an area with some outlines and holes: its outlines, and the holes to leave out of them."""
    rings = [ring for ring in rings if len(ring) >= _SHAPE]
    edge = panel.projection.edge
    placed = _uncut(rings, panel, closed=True)
    whole = [ring for ring in placed if ring is not None]
    met = [ring for ring, there in zip(rings, placed, strict=True) if there is None]
    if met:
        whole += _in_pixels(cut_shape(met, edge), panel)
    elif rings and holds(rings, edge.on_it()):
        whole.append(panel.pixels(edge.border(0.0, edge.round)[:-1]))
    outlines: list[np.ndarray] = []
    holes: list[np.ndarray] = []
    for ring in whole:
        if not _near(ring, panel.box):
            continue
        kept = ring if _inside(ring, panel.box) else shape_within(ring, panel.box)
        # A country smaller than a pixel is still on the map, and is not to be thinned to nothing.
        thin = _thinned(kept)
        kept = thin if len(thin) >= _SHAPE else kept
        if len(kept) >= _SHAPE:
            (outlines if _is_outline(ring) else holes).append(kept)
    return outlines, holes


def _uncut(
    lines: Sequence[np.ndarray], panel: "MapPanel", *, closed: bool
) -> list[np.ndarray | None]:
    """Each line in pixels, with no points when it is off the map and None when it meets the edge."""
    if not lines:
        return []
    edge = panel.projection.edge
    points = np.concatenate(lines)
    starts = np.cumsum([0, *map(len, lines)])
    first, last = starts[:-1], starts[1:] - 1
    after = np.arange(len(points)) + 1
    after[last] = first if closed else last
    turned = edge.turned(points)
    rows = crossings(edge, points, points[after]).rows
    if isinstance(edge, Seam) and not closed:
        rows = np.append(rows, np.setdiff1d(over_a_pole(turned), last))
    met = np.zeros(len(lines), bool)
    met[np.repeat(np.arange(len(lines)), np.diff(starts))[rows]] = True
    there = edge.has(points[first])
    px = panel.pixels(turned)
    return [
        None if met[n] else px[a:b] if there[n] else px[:0]
        for n, (a, b) in enumerate(zip(first, last + 1, strict=True))
    ]


def _in_pixels(pieces: Sequence[np.ndarray], panel: "MapPanel") -> list[np.ndarray]:
    """Pieces that are turned as the edge is, on the page."""
    return [panel.pixels(piece) for piece in pieces]


def _inside(points: np.ndarray, box: Box) -> bool:
    """Whether every point is in a box."""
    return bool(((points >= box[:2]) & (points <= box[2:])).all())


def _near(points: np.ndarray, box: Box) -> bool:
    """Whether the box round some points meets another."""
    if not len(points):
        return False
    low, high = points.min(axis=0), points.max(axis=0)
    return bool((low <= box[2:]).all() and (high >= box[:2]).all())


def _thinned(line: np.ndarray) -> np.ndarray:
    """A line without the points that lie within a fraction of a pixel of the one before, its ends kept."""
    if len(line) < _SHAPE:
        return line
    run = np.append(0, np.cumsum(np.hypot(*np.diff(line, axis=0).T)))
    kept = np.append(True, np.diff(np.floor(run / _FINE_PX)) > 0)
    kept[-1] = True
    return line[kept]


def _is_outline(ring: np.ndarray) -> bool:
    """Whether a ring on the page has its inside on the left, y running down."""
    x, y = ring.T
    return bool(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1)) < 0)
