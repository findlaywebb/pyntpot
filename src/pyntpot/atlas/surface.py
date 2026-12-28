"""A number for every place: the height of the land, the warmth of a month, how many people there are.

Key type: `Surface`.

It reads no file and draws nothing: it is made from an array that the caller has loaded.

Invariants: between the middles of its cells a surface goes evenly from one number to the next; past its edge, and beside a cell with
no number, it has none, and says so with NaN and never with 0.
"""

from dataclasses import dataclass
from functools import cached_property
from typing import Self

import numpy as np
import numpy.typing as npt

from pyntpot.charts.columns import read_column
from pyntpot.ink import Box

#: How far round the whole Earth is, in degrees, and how near a surface has to come to that to go round it.
_ROUND, _NEARLY = 360.0, 1e-3


@dataclass(frozen=True, eq=False)
class Surface:
    """Numbers over a part of the Earth or all of it, in rows of latitude and columns of longitude.

    Attributes:
        values: The numbers, `(rows, columns)`; NaN is none, and so is what a mask covers.
        lngs: The longitude of the middle of each column, rising from west to east; past 180 where the surface goes over it.
        lats: The latitude of the middle of each row, rising or falling.

    Raises:
        ValueError: When there are not two rows and two columns or more, a column or a row has no longitude or latitude of its own, or they do not go one
            way.
    """

    values: npt.ArrayLike
    lngs: npt.ArrayLike
    lats: npt.ArrayLike

    def __post_init__(self) -> None:
        """Refuse an array whose places cannot be told."""
        shape = np.shape(self.values)
        lngs, lats = (read_column(each, np.float64) for each in (self.lngs, self.lats))
        if len(shape) != 2 or min(shape) < 2 or (len(lats), len(lngs)) != shape:  # noqa: PLR2004 - rows and columns
            raise ValueError(
                f"Surface: values of {shape} have a latitude for each row and a longitude for each column, and there are "
                f"{lats.size} latitudes and {lngs.size} longitudes"
            )
        if not ((np.diff(lngs) > 0).all() and lngs[-1] - lngs[0] < _ROUND):
            raise ValueError("Surface: longitudes rise from west to east, once round at the most")
        steps = np.diff(lats)
        if not ((steps > 0).all() or (steps < 0).all()) or np.abs(lats).max() > _ROUND / 4:
            raise ValueError("Surface: latitudes go one way, from pole to pole at the most")

    @classmethod
    def over(cls, box: Box, values: npt.ArrayLike) -> Self:
        """A surface whose cells share out a part of the Earth, with the north at the top as in a picture.

        Args:
            box: Its west, south, east and north edges, in degrees: `(-180, -90, 180, 90)` is all of the Earth.
            values: The numbers, `(rows, columns)`, the northernmost row first.
        """
        west, south, east, north = box
        rows, columns = np.shape(values)[:2]
        across, down = (east - west) / columns, (north - south) / rows
        return cls(
            values,
            west + across * (np.arange(columns) + 0.5),
            north - down * (np.arange(rows) + 0.5),
        )

    @cached_property
    def _ready(self) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """The numbers from south to north, and their latitudes and longitudes; round the Earth, with a column more at each end."""
        values = read_column(self.values, np.float32)
        lngs, lats = (read_column(each, np.float64) for each in (self.lngs, self.lats))
        if lats[0] > lats[-1]:
            values, lats = values[::-1], lats[::-1]
        step = float(np.diff(lngs).mean())
        if lngs[-1] - lngs[0] + step > _ROUND - _NEARLY * step:
            values = np.concatenate([values[:, -1:], values, values[:, :1]], axis=1)
            lngs = np.concatenate([[lngs[-1] - _ROUND], lngs, [lngs[0] + _ROUND]])
        # The half cell at a pole has the numbers of the row beside it.
        for end, pole in ((0, -90.0), (-1, 90.0)):
            if abs(lats[end] - pole) <= abs(lats[1] - lats[0]) and lats[end] != pole:
                row = values[end][None]
                values = np.concatenate([row, values] if end == 0 else [values, row])
                lats = np.concatenate([[pole], lats] if end == 0 else [lats, [pole]])
        return values, lats, lngs

    def at(self, places: npt.ArrayLike) -> np.ndarray:
        """The number at some places, `(n, 2)` longitudes and latitudes; NaN where the surface has none."""
        values, lats, lngs = self._ready
        lng, lat = read_column(places, np.float64).reshape(-1, 2).T
        with np.errstate(invalid="ignore"):
            lng = lngs[0] + (lng - lngs[0]) % _ROUND
        column, across, on_it = _between(lngs, lng)
        row, up, beside = _between(lats, lat)
        there = on_it & beside
        south, north = (
            values[row + n, column] * (1 - across) + values[row + n, column + 1] * across
            for n in (0, 1)
        )
        return np.where(there, south * (1 - up) + north * up, np.nan)


def _between(marks: np.ndarray, given: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """The mark that each number is past, how far on to the next it is, and whether it is among them at all."""
    there = np.isfinite(given) & (given >= marks[0]) & (given <= marks[-1])
    sure = np.where(there, given, marks[0])
    n = np.clip(np.searchsorted(marks, sure, side="right") - 1, 0, len(marks) - 2)
    return n, (sure - marks[n]) / (marks[n + 1] - marks[n]), there
