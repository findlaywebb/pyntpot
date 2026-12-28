"""Places: where on the sheet a chart is drawn, and where in it a value falls.

Key types: `Panel`, a box with a measure across it and one up it; `Dial`, a circle whose wedges have the area, or
the angle, that a number asks for; `PanelLike`, what those and a map have in common: where two values fall, and
the values at a point.

They draw nothing. Everything they give is in full-size pixels, y down, as arrays of points.

Invariants: `read` undoes `at`; on a dial an area is in proportion to its amount, so a radius goes as the root.
"""

import math
from dataclasses import dataclass
from typing import Protocol, Self

import numpy as np
import numpy.typing as npt

from pyntpot.charts.columns import read_column
from pyntpot.charts.measures import Linear, Measure
from pyntpot.ink import Box, Point

#: The most an arc's points are apart, in degrees.
_ARC_STEP_DEG = 1.0
#: The room `Panel.inside` leaves at each side, over and under, as shares of the picture's width and height.
_SIDE, _OVER, _UNDER = 0.11, 0.20, 0.18


class PanelLike(Protocol):
    """Anything that two values have a place on: a panel, a dial, a map. A note or a pile of bars stands on any of them."""

    def at(self, across: npt.ArrayLike, up: npt.ArrayLike, /) -> np.ndarray:
        """Where values fall: `(n, 2)` full-size pixels. One value is taken with each of the other's."""
        ...

    def read(self, points: npt.ArrayLike, /) -> tuple[np.ndarray, np.ndarray]:
        """The values at some points of the sheet, across and up: what `at` undoes."""
        ...


@dataclass(frozen=True)
class Panel:
    """A box of the sheet with a measure across it and another up it.

    Attributes:
        box: Its left, top, right and bottom, in full-size pixels.
        across: The measure from its left to its right.
        up: The measure from its foot to its head. The usual one runs from 0 to 1, for a strip that measures
            one thing only.

    Raises:
        ValueError: When the box has no room in it.
    """

    box: Box
    across: Measure
    up: Measure = Linear(0.0, 1.0)  # noqa: RUF009 - frozen

    def __post_init__(self) -> None:
        """Refuse a box with no room in it."""
        left, top, right, bottom = self.box
        if not (left < right and top < bottom):
            raise ValueError(f"a panel's box is left, top, right, bottom, got {self.box}")

    @classmethod
    def inside(
        cls,
        size: tuple[int, int],
        across: Measure,
        up: Measure = Linear(0.0, 1.0),  # noqa: B008 - frozen
    ) -> Self:
        """A panel in the middle of a picture, with room round it for a title, the axes and a note.

        Args:
            size: The picture's width and height, in full-size pixels.
            across: The measure from left to right.
            up: The measure from foot to head.
        """
        w, h = size
        return cls((_SIDE * w, _OVER * h, (1 - _SIDE) * w, (1 - _UNDER) * h), across, up)

    @classmethod
    def to_scale(
        cls, box: Box, across: tuple[float, float], up: tuple[float, float], *, squeeze: float = 1.0
    ) -> Self:
        """A panel as large as fits a box on which one is as long across as it is up: a map in kilometres, a plan.

        Args:
            box: The room there is, in full-size pixels. The panel is in the middle of it.
            across: The values at the left and the right edge.
            up: The values at the foot and the head.
            squeeze: How long one across is beside one up, when they are not of a length.

        Raises:
            ValueError: When an edge is not past the other.
        """
        (west, east), (south, north) = across, up
        if not (west < east and south < north):
            raise ValueError(f"a map runs west to east and south to north, got {across} and {up}")
        left, top, right, bottom = box
        wide = (east - west) * squeeze
        px_each = min((right - left) / wide, (bottom - top) / (north - south))
        w, h = wide * px_each / 2, (north - south) * px_each / 2
        x, y = (left + right) / 2, (top + bottom) / 2
        return cls((x - w, y - h, x + w, y + h), Linear(west, east), Linear(south, north))

    @classmethod
    def of_map(cls, box: Box, lngs: tuple[float, float], lats: tuple[float, float]) -> Self:
        """A panel over longitudes and latitudes, as large as fits a box and with the land its right shape.

        A degree of longitude is narrower than one of latitude by the cosine of the latitude, here the
        middle one. Over a country that is out by a few parts in a hundred at its north and south.

        Args:
            box: The room there is, in full-size pixels. The panel is in the middle of it.
            lngs: The west and the east edge, in degrees.
            lats: The south and the north edge.

        Raises:
            ValueError: When an edge is not to the east or the north of the other.
        """
        return cls.to_scale(box, lngs, lats, squeeze=math.cos(math.radians(sum(lats) / 2)))

    def at(self, across: npt.ArrayLike, up: npt.ArrayLike) -> np.ndarray:
        """Where values fall: `(n, 2)` full-size pixels. One value is taken with each of the other's.

        A value past an end falls outside the box: nothing is clipped or refused here.
        """
        left, top, right, bottom = self.box
        x, y = np.broadcast_arrays(
            np.atleast_1d(self.across.share(across)), np.atleast_1d(self.up.share(up))
        )
        return np.stack([left + x * (right - left), bottom - y * (bottom - top)], axis=-1)

    def read(self, points: npt.ArrayLike) -> tuple[np.ndarray, np.ndarray]:
        """The values at some points of the sheet, across and up: what `at` undoes."""
        left, top, right, bottom = self.box
        given = np.asarray(points, np.float64).reshape(-1, 2)
        x, y = (given[:, 0] - left) / (right - left), (bottom - given[:, 1]) / (bottom - top)
        return self.across.value(x), self.up.value(y)


@dataclass(frozen=True)
class Dial:
    """A round chart's place: a centre, and how large a number is about it.

    A turn is a share of the way round, from 0 to 1, clockwise. An amount's radius is the one whose whole circle
    has that amount's area: twice the number is twice the ink, and not twice the radius.

    Attributes:
        centre: The middle, in full-size pixels.
        radius: How far out `most` reaches.
        most: The amount that reaches the radius.
        start_deg: Where the turn begins, in degrees clockwise from three o'clock: -90 is noon and 180 is
            nine o'clock.
        sweep_deg: How far round the whole turn goes: 360 for a circle and less for a fan.

    Raises:
        ValueError: When the radius or `most` is not over 0, or the sweep is not over 0 and up to 360.
    """

    centre: Point
    radius: float
    most: float = 1.0
    start_deg: float = -90.0
    sweep_deg: float = 360.0

    def __post_init__(self) -> None:
        """Refuse a dial with no size."""
        if not (self.radius > 0 and self.most > 0 and 0 < self.sweep_deg <= 360):  # noqa: PLR2004 - a whole turn
            raise ValueError(
                "a dial's radius and most are over 0, and its sweep is up to 360 degrees"
            )

    def radius_of(self, amounts: npt.ArrayLike) -> np.ndarray:
        """How far out each amount reaches, in full-size pixels.

        Raises:
            ValueError: When an amount is under 0.
        """
        given = read_column(amounts, np.float64)
        if (given < 0).any():
            raise ValueError(f"no area is under 0, and an amount here is {np.nanmin(given):g}")
        return self.radius * np.sqrt(given / self.most)

    def at(self, turns: npt.ArrayLike, amounts: npt.ArrayLike) -> np.ndarray:
        """Where an amount reaches at a turn: `(n, 2)` full-size pixels."""
        turn, out = np.broadcast_arrays(
            np.atleast_1d(read_column(turns, np.float64)), np.atleast_1d(self.radius_of(amounts))
        )
        angle = np.radians(self.start_deg + turn * self.sweep_deg)
        return np.stack([np.cos(angle), np.sin(angle)], -1) * out[:, None] + self.centre

    def read(self, points: npt.ArrayLike) -> tuple[np.ndarray, np.ndarray]:
        """The turn and the amount at some points of the sheet: what `at` undoes."""
        off = np.asarray(points, np.float64).reshape(-1, 2) - self.centre
        angle = np.degrees(np.arctan2(off[:, 1], off[:, 0])) - self.start_deg
        amounts = self.most * (np.hypot(off[:, 0], off[:, 1]) / self.radius) ** 2
        return (angle % 360) / self.sweep_deg, amounts

    def arc(self, first: float, last: float, amount: float) -> np.ndarray:
        """Points round the dial from one turn to another, as far out as an amount reaches."""
        steps = max(math.ceil(abs(last - first) * self.sweep_deg / _ARC_STEP_DEG), 1)
        return self.at(np.linspace(first, last, steps + 1), amount)
