"""Where on the page something stands that is about a whole country: its disc, its name, the end of what goes there.

Key functions: `standing_places`, the place of each row of a table; `well_inside`, a point of an area far from its edges;
`holds_points` and `square_px`, which points are in a ring on the page and how large it is.

It draws nothing.

Invariants: a country's place is inside the largest piece of it that is on the map, and on no neighbour's ground; a country no part of
which is on the map has none, and is NaN.
"""

from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np
import numpy.typing as npt

from pyntpot.atlas.areas import rows_of
from pyntpot.atlas.map_panel import Area, MapPanel
from pyntpot.atlas.page_cutting import on_page_shapes
from pyntpot.atlas.sphere import vectors
from pyntpot.atlas.table_rows import regions_of, with_rows
from pyntpot.charts.columns import read_column

#: How many places are tried along the longer side of an area, and how many points its outline is measured at.
_TRIED, _MEASURED = 28, 400
#: How much a place loses for each pixel it is from the middle of its area, beside a pixel nearer an edge.
_MIDDLING = 0.2


@dataclass(frozen=True)
class Standing:
    """The place of each row of a table.

    Attributes:
        names: What each is called: a country's name, or where it is.
        points: Where it stands, `(n, 2)` full-size pixels, NaN when it is not on the map.
        places: The longitude and latitude of that, `(n, 2)`; of a place that is not on the map, its own when it was given by them.
    """

    names: list[str]
    points: np.ndarray
    places: np.ndarray

    @property
    def shown(self) -> np.ndarray:
        """Which rows are on the map."""
        return np.isfinite(self.points).all(axis=1)


def standing_places(
    part: str,
    on: MapPanel,
    which: npt.ArrayLike,
    among: Area | None = None,
    *,
    often: bool = False,
) -> Standing:
    """The place of each row of a table that names countries, or has longitudes and latitudes.

    Args:
        part: The part's name, for what is refused.
        on: The map.
        which: Names or codes; or `(n, 2)` longitudes and latitudes.
        among: The regions that the names are looked up in; None is every country.
        often: Whether one country may have many rows.

    Raises:
        ValueError: When a name finds nothing or a row has none, a country is there twice and may not be, or a place is no longitude and
            latitude.
    """
    if isinstance(which, str) or any(isinstance(name, str) for name in rows_of(which)):
        among = with_rows(on.found(among), which)
        regions = regions_of(part, which, among, often=often)
        found: dict[int, np.ndarray] = {}
        for region in regions:
            if id(region) not in found:
                outlines, holes = on_page_shapes(region.rings, on)
                found[id(region)] = well_inside(outlines, holes) if outlines else np.full(2, np.nan)
        points = np.array([found[id(region)] for region in regions])
        return Standing([region.name for region in regions], points, np.stack(on.read(points), 1))
    places = read_column(which, np.float64)
    if places.ndim != 2 or places.shape[1] != 2 or not len(places):  # noqa: PLR2004 - longitude and latitude
        raise ValueError(f"{part}: places are names, or a longitude and a latitude for each")
    there = on.shows(places)
    points = np.where(there[:, None], on.pixels(on.projection.edge.turned(vectors(places))), np.nan)
    return Standing([f"({lng:g}, {lat:g})" for lng, lat in places.tolist()], points, places)


def well_inside(outlines: Sequence[np.ndarray], holes: Sequence[np.ndarray] = ()) -> np.ndarray:
    """A point of the largest of some outlines that is far from its edges, and near its middle where that is as good.

    A hole counts only where the point would be in one: then it is as far from the holes' edges as well.
    """
    ring = max(outlines, key=square_px)
    best = _far_inside(ring, (), ring[:: max(len(ring) // _MEASURED, 1)])
    if any(holds_points(hole, best[None])[0] for hole in holes):
        best = _far_inside(ring, holes, np.concatenate([_edge(each) for each in (ring, *holes)]))
    return best


def _edge(ring: np.ndarray) -> np.ndarray:
    """Points evenly along a ring."""
    closed = np.concatenate([ring, ring[:1]])
    along = np.append(0.0, np.cumsum(np.hypot(*np.diff(closed, axis=0).T)))
    marks = np.linspace(0, along[-1], _MEASURED, endpoint=False)
    return np.stack([np.interp(marks, along, closed[:, axis]) for axis in (0, 1)], axis=1)


def _far_inside(ring: np.ndarray, holes: Sequence[np.ndarray], measured: np.ndarray) -> np.ndarray:
    """A point in a ring and in no hole, far from the edges, which some points stand for, and near the middle of the ring."""
    low, high = ring.min(axis=0), ring.max(axis=0)
    step = max(float((high - low).max()) / _TRIED, 1e-6)
    middle = _middle(ring)
    best = middle
    for _ in range(2):
        across, down = (np.arange(a + step / 2, b, step) for a, b in zip(low, high, strict=True))
        tried = np.stack(np.meshgrid(across, down), axis=-1).reshape(-1, 2)
        tried = np.concatenate([[best], tried])
        inside = holds_points(ring, tried)
        for hole in holes:
            inside &= ~holds_points(hole, tried)
        kept = tried[inside]
        if not len(kept):
            return np.asarray(ring[0], np.float64)
        away = np.sqrt(((kept[:, None] - measured[None]) ** 2).sum(axis=2)).min(axis=1)
        best = kept[int((away - _MIDDLING * np.hypot(*(kept - middle).T)).argmax())]
        low, high, step = best - step, best + step, step / 6
    return best


def holds_points(ring: np.ndarray, points: np.ndarray) -> np.ndarray:
    """Which points are in a ring: those from which a line to the right crosses it an odd number of times."""
    after = np.roll(ring, -1, axis=0)
    x, y = points[:, :1], points[:, 1:]
    over = (ring[None, :, 1] > y) != (after[None, :, 1] > y)
    with np.errstate(divide="ignore", invalid="ignore"):
        meets = ring[:, 0] + (y - ring[:, 1]) / (after[:, 1] - ring[:, 1]) * (after - ring)[:, 0]
    return (over & (x < meets)).sum(axis=1) % 2 == 1


def square_px(ring: np.ndarray) -> float:
    """How large a ring is."""
    x, y = (ring - ring[0]).T
    return abs(float(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1)))) / 2


def _middle(ring: np.ndarray) -> np.ndarray:
    """The middle of the area in a ring."""
    off = ring - ring[0]
    after = np.roll(off, -1, axis=0)
    cross = off[:, 0] * after[:, 1] - off[:, 1] * after[:, 0]
    total = float(cross.sum())
    if abs(total) < 1e-9:  # noqa: PLR2004 - a line, and no area
        return np.asarray(ring.mean(axis=0))
    return ring[0] + ((off + after) * cross[:, None]).sum(axis=0) / (3 * total)
