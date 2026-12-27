"""Where a globe is cut before it is laid flat: down a meridian, or round a circle.

Key types: `Seam`, a cut from pole to pole, which an oval map or a cone is opened along; `Cap`, a circle about a
place, with nothing of the Earth outside it.

Both answer the same questions about points and leave the joining to `cutting`. A place on an edge has a mark, a
number that grows along the edge with the map's inside on the left, and comes round to where it began.

Invariants: `turned` is in radians, longitude first, about the edge's own middle, and a longitude there is from -pi to pi;
`border` begins and ends exactly at the marks it is given.
"""

import math
from dataclasses import dataclass
from itertools import pairwise

import numpy as np

from pyntpot.atlas.sphere import turned_from, turned_to

#: How far apart the points along an edge are, in degrees.
_STEP_DEG = 1.0
#: The marks at the corners of a seam: up its east side, along the North Pole, down its west side, along the South Pole.
_SIDES = 4


@dataclass(frozen=True)
class Seam:
    """A cut from pole to pole, down the meridian opposite the middle one.

    Attributes:
        middle_lng: The middle longitude, in degrees.
    """

    middle_lng: float

    @property
    def round(self) -> float:
        """How large the marks grow before they begin again."""
        return float(_SIDES)

    def turned(self, points: np.ndarray) -> np.ndarray:
        """Vectors as longitudes and latitudes about the middle meridian."""
        return _angles(turned_to(points, (self.middle_lng, 0.0)))

    def unturned(self, turned: np.ndarray) -> np.ndarray:
        """What `turned` undoes."""
        return turned_from(_vectors(turned), (self.middle_lng, 0.0))

    def has(self, points: np.ndarray) -> np.ndarray:
        """Which vectors the map has: all of them."""
        return np.ones(len(points), bool)

    def border(self, first: float, last: float) -> np.ndarray:
        """The edge from one mark on to a later one, which may be past where the marks begin again."""
        corners = np.arange(math.floor(first) + 1, math.ceil(last))
        ends = np.concatenate([[first], corners, [last]])
        pieces = [
            np.linspace(a, b, max(math.ceil((b - a) * 180 / _STEP_DEG), 1) + 1)[:-1]
            for a, b in pairwise(ends)
        ]
        marks = np.append(np.concatenate(pieces), last)
        turn = np.arange(_SIDES + 1)
        lng = np.interp(marks % _SIDES, turn, [np.pi, np.pi, -np.pi, -np.pi, np.pi])
        lat = np.interp(marks % _SIDES, turn, np.array([-1, 1, 1, -1, -1]) * np.pi / 2)
        return np.stack([lng, lat], axis=1)

    def on_it(self) -> np.ndarray:
        """A vector on the cut."""
        return self.unturned(np.array([[np.pi, 0.0]]))[0]


@dataclass(frozen=True)
class Cap:
    """A circle about a place, and nothing outside it: a globe's limb, or how far a map of a pole goes.

    Attributes:
        centre: The longitude and latitude of the middle.
        reach_deg: How far from there the circle is, in degrees of the Earth.
    """

    centre: tuple[float, float]
    reach_deg: float

    @property
    def round(self) -> float:
        """How large the marks grow before they begin again."""
        return 2 * math.pi

    def turned(self, points: np.ndarray) -> np.ndarray:
        """Vectors as longitudes and latitudes with the middle of the circle at (0, 0)."""
        return _angles(turned_to(points, self.centre))

    def unturned(self, turned: np.ndarray) -> np.ndarray:
        """What `turned` undoes."""
        return turned_from(_vectors(turned), self.centre)

    def has(self, points: np.ndarray) -> np.ndarray:
        """Which vectors are inside the circle."""
        return turned_to(points, self.centre)[:, 0] > math.cos(math.radians(self.reach_deg))

    def border(self, first: float, last: float) -> np.ndarray:
        """The circle from one mark on to a later one, which may be past where the marks begin again."""
        count = max(math.ceil(math.degrees(last - first) / _STEP_DEG), 1)
        way, away = np.linspace(first, last, count + 1), math.radians(self.reach_deg)
        ring = [
            np.full(len(way), math.cos(away)),
            *(math.sin(away) * f(way) for f in (np.cos, np.sin)),
        ]
        return _angles(np.stack(ring, axis=1))

    def on_it(self) -> np.ndarray:
        """A vector on the circle."""
        return self.unturned(self.border(0.0, 1.0)[:1])[0]


@dataclass(frozen=True)
class Crossings:
    """Where the steps of a line go over an edge, in the order of the line.

    Attributes:
        rows: Which steps, counted from 0.
        leaves: Whether the line goes off the map there.
        enters: Whether it comes on to the map; over a seam it does both.
        left_at: Where it goes off, turned as the edge is, `(n, 2)`.
        entered_at: Where it comes on.
        left_mark: The mark along the edge where it goes off.
        entered_mark: The mark where it comes on.
    """

    rows: np.ndarray
    leaves: np.ndarray
    enters: np.ndarray
    left_at: np.ndarray
    entered_at: np.ndarray
    left_mark: np.ndarray
    entered_mark: np.ndarray


def crossings(edge: Seam | Cap, points: np.ndarray, after: np.ndarray) -> Crossings:
    """Which of some steps from one vector to the next go over an edge, and where."""
    if isinstance(edge, Seam):
        return _over_a_seam(edge, points, after)
    return _over_a_cap(edge, points, after)


def _over_a_seam(edge: Seam, points: np.ndarray, after: np.ndarray) -> Crossings:
    """Which of some steps from one vector to the next go over the cut, and where."""
    here, there = (turned_to(each, (edge.middle_lng, 0.0)) for each in (points, after))
    east, next_east = here[:, 1] >= 0, there[:, 1] >= 0
    # Where the step meets the plane of the two meridians: behind the globe is the cut, and before it the middle.
    meets = here * np.abs(there[:, 1:2]) + there * np.abs(here[:, 1:2])
    rows = np.flatnonzero((east != next_east) & (meets[:, 0] < 0))
    lat = np.arctan2(meets[rows, 2], -meets[rows, 0])
    side = np.where(east[rows], np.pi, -np.pi)
    up, down = (lat + np.pi / 2) / np.pi, 2 + (np.pi / 2 - lat) / np.pi
    return Crossings(
        rows=rows,
        leaves=np.ones(len(rows), bool),
        enters=np.ones(len(rows), bool),
        left_at=np.stack([side, lat], axis=1),
        entered_at=np.stack([-side, lat], axis=1),
        left_mark=np.where(side > 0, up, down),
        entered_mark=np.where(side > 0, down, up),
    )


def _over_a_cap(edge: Cap, points: np.ndarray, after: np.ndarray) -> Crossings:
    """Which of some steps from one vector to the next go over the circle, and where."""
    here, there = (turned_to(each, edge.centre) for each in (points, after))
    level = math.cos(math.radians(edge.reach_deg))
    inside, next_inside = here[:, 0] > level, there[:, 0] > level
    rows = np.flatnonzero(inside != next_inside)
    place = _reaching(here[rows], there[rows], level)
    at, mark = _angles(place), np.arctan2(place[:, 2], place[:, 1]) % (2 * np.pi)
    leaves = inside[rows]
    return Crossings(
        rows=rows,
        leaves=leaves,
        enters=~leaves,
        left_at=at,
        entered_at=at,
        left_mark=mark,
        entered_mark=mark,
    )


def _angles(points: np.ndarray) -> np.ndarray:
    """Vectors as longitudes and latitudes in radians, the meridian behind them the eastern one."""
    x, y, z = points.T
    # A y of minus nothing is behind on the west, and everything else counts it as on the east.
    return np.stack([np.arctan2(y + 0.0, x), np.arctan2(z, np.hypot(x, y))], axis=1)


def _vectors(turned: np.ndarray) -> np.ndarray:
    """Longitudes and latitudes in radians as vectors."""
    lng, lat = turned.T
    return np.stack([np.cos(lat) * np.cos(lng), np.cos(lat) * np.sin(lng), np.sin(lat)], axis=1)


def _reaching(starts: np.ndarray, ends: np.ndarray, level: float) -> np.ndarray:
    """The place on each step from a vector to the next where its x is at a level, for steps that cross it once."""
    low, high = np.zeros(len(starts)), np.ones(len(starts))
    rises = ends[:, 0] > starts[:, 0]
    for _ in range(45):
        middle = (low + high) / 2
        place = starts + middle[:, None] * (ends - starts)
        over = place[:, 0] / np.linalg.norm(place, axis=1) > level
        high = np.where(over == rises, middle, high)
        low = np.where(over == rises, low, middle)
    place = starts + high[:, None] * (ends - starts)
    return place / np.linalg.norm(place, axis=1)[:, None]
