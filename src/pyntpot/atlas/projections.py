"""Globe projections: the ways the round Earth is laid flat, and what each of them keeps.

Key types: `EqualEarth`, the whole Earth in an oval; `Azimuthal`, a continent, a pole or half the Earth about its
middle; `Conic`, a country or a continent that is wider than it is tall. Those three keep areas, so a map that shows
amounts is made on one of them. `Mercator` keeps angles, for a sea chart, and `Globe` is the Earth as it is
seen from far off.
`GlobeProjection` is what a projection of the caller's own must do. Key function: `spread`, how large
an area comes out on one.

They draw nothing and know no page: a `MapPanel` puts what they give in a box. They are not
`pyntpot.maps.Projection`, which puts one track's degrees into metres.

Invariants: everything is on a globe of radius 1, y up; `globe` undoes `plane` wherever the projection has a place; the
middle of the projection is at (0, 0) or on the line above and below it.
"""

import math
from dataclasses import dataclass
from typing import Protocol

import numpy as np

from pyntpot.atlas.edges import Cap, Seam
from pyntpot.atlas.sphere import on_earth

#: The coefficients of the Equal Earth projection (Savric, Patterson and Jenny, 2018).
_EQUAL_EARTH = (1.340264, -0.081106, 0.000893, 0.003796)
_ROOT_3 = math.sqrt(3)
#: How many of Newton's steps find a latitude from a height, to the last figure.
_STEPS = 8
#: The latitude that stands for a pole on `Mercator`, which has no place for one.
_NEARLY_A_POLE = math.radians(89.9)
#: The step in radians that areas are measured with.
_SMALL = 1e-5
#: The nearest to the equator that a cone's two latitudes may balance.
_FLAT_CONE = 0.05


class GlobeProjection(Protocol):
    """What lays the round Earth flat. Anything with these is one."""

    @property
    def edge(self) -> Seam | Cap:
        """Where the globe is cut to be laid flat: down a meridian, or round a circle."""
        ...

    def plane(self, turned: np.ndarray) -> np.ndarray:
        """Where places fall, `(n, 2)` with y up, from their longitude and latitude in the edge's own turn, in radians."""
        ...

    def globe(self, flat: np.ndarray) -> np.ndarray:
        """What `plane` undoes; NaN where the projection has no place."""
        ...


@dataclass(frozen=True)
class EqualEarth:
    """The whole Earth in an oval with flat ends, every area as large as it is. It keeps areas.

    Attributes:
        middle_lng: The longitude down the middle, in degrees. The map is cut down the one opposite.
    """

    middle_lng: float = 0.0

    @property
    def edge(self) -> Seam:
        """The meridian opposite the middle one."""
        return Seam(self.middle_lng)

    def plane(self, turned: np.ndarray) -> np.ndarray:
        """Where places fall."""
        lng, lat = turned.T
        slant = np.arcsin(np.clip(_ROOT_3 / 2 * np.sin(lat), -1, 1))
        height, slope = _equal_earth(slant)
        return np.stack([2 * _ROOT_3 * lng * np.cos(slant) / (3 * slope), height], axis=1)

    def globe(self, flat: np.ndarray) -> np.ndarray:
        """What `plane` undoes."""
        x, y = flat.T
        slant = y / _EQUAL_EARTH[0]
        for _ in range(_STEPS):
            height, slope = _equal_earth(slant)
            slant = slant - (height - y) / slope
        _, slope = _equal_earth(slant)
        with np.errstate(invalid="ignore", divide="ignore"):
            lat = np.arcsin(2 * np.sin(slant) / _ROOT_3)
            lng = 3 * x * slope / (2 * _ROOT_3 * np.cos(slant))
        return _kept(np.stack([lng, lat], axis=1), np.abs(lng) <= np.pi + 1e-9)


def _equal_earth(slant: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """The height of a parallel, from its slant, and how fast that grows."""
    a, b, c, d = _EQUAL_EARTH
    square = slant * slant
    sixth = square**3
    height = slant * (a + b * square + sixth * (c + d * square))
    slope = a + 3 * b * square + sixth * (7 * c + 9 * d * square)
    return height, slope


@dataclass(frozen=True)
class Azimuthal:
    """A part of the Earth about its middle, every area as large as it is (Lambert, 1772). It keeps areas.

    About a pole its meridians are straight and its parallels are circles.

    Attributes:
        centre: The longitude and latitude of the middle.
        reach_deg: How far from there the map goes, in degrees of the Earth: 90 is half of it. Shapes are pulled out of
            true toward the edge, and past 90 badly.

    Raises:
        ValueError: When the reach is not over 0 and under 180, or the middle is no place on the Earth.
    """

    centre: tuple[float, float]
    reach_deg: float = 120.0

    def __post_init__(self) -> None:
        """Refuse a middle that is not on the Earth, and a reach that is no part of it."""
        _checked_centre(self.centre)
        _checked_reach(self.reach_deg, 180.0)

    @property
    def edge(self) -> Cap:
        """The circle round the middle."""
        return Cap(self.centre, self.reach_deg)

    def plane(self, turned: np.ndarray) -> np.ndarray:
        """Where places fall."""
        lng, lat = turned.T
        far = np.sqrt(2 / np.maximum(1 + np.cos(lat) * np.cos(lng), 1e-12))
        return np.stack([far * np.cos(lat) * np.sin(lng), far * np.sin(lat)], axis=1)

    def globe(self, flat: np.ndarray) -> np.ndarray:
        """What `plane` undoes."""
        out = np.hypot(*flat.T)
        with np.errstate(invalid="ignore"):
            away = 2 * np.arcsin(out / 2)
        return _kept(_from_the_middle(flat, out, away), away <= math.radians(self.reach_deg) + 1e-9)


@dataclass(frozen=True)
class Conic:
    """A country or a continent in the middle latitudes, every area as large as it is (Albers, 1805). It keeps areas.

    Meridians are straight and run together toward the pole; parallels are arcs about it.

    Attributes:
        middle_lng: The longitude that runs straight up the page.
        parallels: The two latitudes that are at their true length, a sixth of the way in from the south and the north of
            what is shown.

    Raises:
        ValueError: When the two are about as far from the equator on opposite sides, which makes no cone.
    """

    middle_lng: float
    parallels: tuple[float, float]

    def __post_init__(self) -> None:
        """Refuse two parallels that make a cylinder."""
        if abs(self._cone) < _FLAT_CONE:
            raise ValueError(
                f"Conic: the parallels {self.parallels} balance about the equator and make no cone; "
                "use Azimuthal about the middle of the place"
            )

    @property
    def _cone(self) -> float:
        """How much of a turn the cone unrolls to."""
        first, last = np.sin(np.radians(self.parallels))
        return float(first + last) / 2

    def _out(self, lat: np.ndarray | float) -> np.ndarray:
        """How far from the cone's point a latitude is, under 0 for a cone over the South Pole."""
        n = self._cone
        first = math.radians(self.parallels[0])
        whole = math.cos(first) ** 2 + 2 * n * math.sin(first)
        return np.sqrt(np.maximum(whole - 2 * n * np.sin(lat), 0)) / n

    @property
    def edge(self) -> Seam:
        """The meridian opposite the middle one."""
        return Seam(self.middle_lng)

    def plane(self, turned: np.ndarray) -> np.ndarray:
        """Where places fall."""
        lng, lat = turned.T
        out, turn = self._out(lat), self._cone * lng
        middle = self._out(math.radians(sum(self.parallels) / 2))
        return np.stack([out * np.sin(turn), middle - out * np.cos(turn)], axis=1)

    def globe(self, flat: np.ndarray) -> np.ndarray:
        """What `plane` undoes."""
        n = self._cone
        x, y = flat.T
        middle = self._out(math.radians(sum(self.parallels) / 2))
        sign = math.copysign(1.0, n)
        out = sign * np.hypot(x, middle - y)
        lng = np.arctan2(sign * x, sign * (middle - y)) / n
        first = math.radians(self.parallels[0])
        whole = math.cos(first) ** 2 + 2 * n * math.sin(first)
        with np.errstate(invalid="ignore"):
            lat = np.arcsin((whole - (out * n) ** 2) / (2 * n))
        return _kept(np.stack([lng, lat], axis=1), np.abs(lng) <= np.pi + 1e-9)


@dataclass(frozen=True)
class Mercator:
    """A sea chart's projection: a course of one bearing is a straight line. It keeps angles and not areas.

    A place at 60 degrees is drawn twice as long and four times as large as one at the equator, and a pole is nowhere.

    Attributes:
        middle_lng: The longitude down the middle.
    """

    middle_lng: float = 0.0

    @property
    def edge(self) -> Seam:
        """The meridian opposite the middle one."""
        return Seam(self.middle_lng)

    def plane(self, turned: np.ndarray) -> np.ndarray:
        """Where places fall, those within a tenth of a degree of a pole on the parallel there."""
        lng, lat = turned.T
        held = np.clip(lat, -_NEARLY_A_POLE, _NEARLY_A_POLE)
        return np.stack([lng, np.arcsinh(np.tan(held))], axis=1)

    def globe(self, flat: np.ndarray) -> np.ndarray:
        """What `plane` undoes."""
        x, y = flat.T
        return _kept(np.stack([x, np.arctan(np.sinh(y))], axis=1), np.abs(x) <= np.pi + 1e-9)


@dataclass(frozen=True)
class Globe:
    """The Earth as it is seen from far off, one half of it. It keeps nothing but the look of a globe.

    What is at the limb is drawn narrow, so it is no map to shade by an amount: use `Azimuthal` with a reach of 90.

    Attributes:
        centre: The longitude and latitude it is seen from over.

    Raises:
        ValueError: When that is no place on the Earth.
    """

    centre: tuple[float, float]

    def __post_init__(self) -> None:
        """Refuse a middle that is not on the Earth."""
        _checked_centre(self.centre)

    @property
    def edge(self) -> Cap:
        """The limb."""
        return Cap(self.centre, 90.0)

    def plane(self, turned: np.ndarray) -> np.ndarray:
        """Where places fall."""
        lng, lat = turned.T
        return np.stack([np.cos(lat) * np.sin(lng), np.sin(lat)], axis=1)

    def globe(self, flat: np.ndarray) -> np.ndarray:
        """What `plane` undoes."""
        out = np.hypot(*flat.T)
        with np.errstate(invalid="ignore"):
            away = np.arcsin(out)
        return _kept(_from_the_middle(flat, out, away), out <= 1)


def _from_the_middle(flat: np.ndarray, out: np.ndarray, away: np.ndarray) -> np.ndarray:
    """Longitudes and latitudes about the middle, from the way each place lies from it and how far."""
    x, y = flat.T
    share = np.where(out > 0, np.sin(away) / np.where(out > 0, out, 1), 1.0)
    front = np.cos(away)
    return np.stack([np.arctan2(x * share, front), np.arcsin(np.clip(y * share, -1, 1))], axis=1)


def _kept(turned: np.ndarray, there: np.ndarray) -> np.ndarray:
    """The places that the projection has, and NaN for the rest."""
    return np.where((there & np.isfinite(turned).all(axis=1))[:, None], turned, np.nan)


def _checked_centre(centre: tuple[float, float]) -> None:
    """Refuse a middle that is no place on the Earth."""
    try:
        on_earth([centre])
    except ValueError as exc:
        raise ValueError(f"the middle of a map: {exc}") from exc


def _checked_reach(reach_deg: float, most: float) -> None:
    """Refuse a reach that is no part of the Earth."""
    if not 0 < reach_deg < most:
        raise ValueError(f"reach_deg is over 0 and under {most:g} degrees, got {reach_deg}")


def spread(projection: GlobeProjection, turned: np.ndarray) -> np.ndarray:
    """How large a small area is on a projection's plane, beside itself on the Earth."""
    held = np.clip(turned, (-math.pi + _SMALL, -1.55), (math.pi - _SMALL, 1.55))
    aside, above = np.array([_SMALL, 0]), np.array([0, _SMALL])
    east = projection.plane(held + aside) - projection.plane(held - aside)
    north = projection.plane(held + above) - projection.plane(held - above)
    size = np.abs(east[:, 0] * north[:, 1] - east[:, 1] * north[:, 0])
    return size / (4 * _SMALL**2 * np.cos(held[:, 1]))
