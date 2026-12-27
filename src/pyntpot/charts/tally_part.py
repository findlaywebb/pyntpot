"""Tallies: a small bar for every one of a count, stacked off its place as Dr John Snow stacked the deaths of a street.

Key type: `Tallies`.

It works in full-size pixels and draws nothing.

Invariants: there are as many bars as the count, each as long and as thick as the next, so a pile's height is its
number; a part of one is a bar as much shorter.
"""

import math
from dataclasses import dataclass, replace

import numpy as np
import numpy.typing as npt

from pyntpot.charts.drawn import Drawn, Inked
from pyntpot.charts.manner import Manner
from pyntpot.charts.places import Panel
from pyntpot.charts.table_checks import as_long_as, numbers
from pyntpot.ink import Pen

#: A place this near the line it stands off has no side of its own, in pixels.
_ON_IT = 0.5
#: The least share of a bar that is worth drawing.
_LEAST = 0.05


@dataclass(frozen=True, eq=False)
class Tallies:
    """Counts as piles of small bars, each pile off its own place.

    Attributes:
        on: The panel, a map's or any other.
        at: The places, `(n, 2)` values, across and up: longitude first on a map.
        counts: How many bars stand at each.
        away: Which way the piles rise: an angle in degrees, clockwise from the right with -90 up the page, one for
            all or one for each; or `(n, 2)` values, a street or a shore that they stand off, each on the
            side its place is on, or outside a closed one that its place is on.
        each: How much one bar stands for. What is left over is a shorter bar.
        long_px: How long a bar is, along the street.
        thick_px: How thick it is.
        gap_px: The paper between two bars.
        tall: How many bars a pile rises to before another begins beside it; None is as many as there are.
        colour: A `#rrggbb`, or empty for the manner's black.

    Raises:
        ValueError: When there is not one count for each place, or one is under 0 or missing.
    """

    on: Panel
    at: npt.ArrayLike
    counts: npt.ArrayLike
    away: float | npt.ArrayLike = -90.0
    each: float = 1.0
    long_px: float = 22.0
    thick_px: float = 5.0
    gap_px: float = 2.5
    tall: int | None = None
    colour: str = ""

    def __post_init__(self) -> None:
        """Refuse a table that no piles stand for."""
        at, counts = np.asarray(self.at, np.float64), numbers(self.counts)
        as_long_as("Tallies", at=at, counts=counts)
        wrong = np.flatnonzero(~(counts >= 0))
        if len(wrong):
            raise ValueError(f"Tallies: count {wrong[0]} is {counts[wrong[0]]}, and is 0 or more")
        if not (self.each > 0 and self.long_px > 0 and self.thick_px > 0):
            raise ValueError("Tallies: each, long_px and thick_px are over 0")

    def piles(self) -> list[list[np.ndarray]]:
        """Each place's bars, the first nearest to it, every one a line down its middle in full-size pixels."""
        places = self.on.at(*np.asarray(self.at, np.float64).T)
        return [
            self._pile(place, way, count / self.each)
            for place, way, count in zip(
                places, self._ways(places), numbers(self.counts), strict=True
            )
        ]

    def drawn(self, manner: Manner) -> Drawn:
        """The bars, each ruled with one stroke of a pen as wide as it is thick."""
        bars = [bar for pile in self.piles() for bar in pile]
        pen = replace(Pen.ruling(self.thick_px), blob=0.0, lift_to=0.95, vary=0.05, dip_px=0.0)
        return Drawn(lines=[Inked(bars, pen, colour=self.colour)])

    def _pile(self, place: np.ndarray, way: np.ndarray, count: float) -> list[np.ndarray]:
        """One place's bars, in as many columns side by side as they need."""
        along = np.array([-way[1], way[0]])
        step = self.thick_px + self.gap_px
        whole = math.ceil(count - _LEAST)
        tall = whole if self.tall is None else self.tall
        columns = math.ceil(whole / tall) if whole else 0
        bars = []
        for n in range(whole):
            column, row = divmod(n, tall)
            aside = (column - (columns - 1) / 2) * (self.long_px + 1.5 * self.gap_px)
            middle = place + way * (self.gap_px + self.thick_px / 2 + row * step) + along * aside
            half = along * self.long_px / 2
            share = min(count - n, 1.0)
            bars.append(np.stack([middle - half, middle - half + 2 * half * share]))
        return bars

    def _ways(self, places: np.ndarray) -> np.ndarray:
        """The way each pile rises, as a step of one pixel."""
        away = np.asarray(self.away, np.float64)
        if away.ndim > 1:
            line = self.on.at(*away.T)
            return np.array([_off(line, place) for place in places])
        angle = np.radians(np.broadcast_to(away, len(places)))
        return np.stack([np.cos(angle), np.sin(angle)], axis=1)


def _off(line: np.ndarray, place: np.ndarray) -> np.ndarray:
    """The way from the nearest part of a line to a place; square to it, and out of it, for a place that is on it."""
    starts, ways = line[:-1], np.diff(line, axis=0)
    long = np.maximum((ways**2).sum(axis=1), 1e-12)
    share = np.clip(((place - starts) * ways).sum(axis=1) / long, 0, 1)
    off = place - (starts + share[:, None] * ways)
    near = np.hypot(*off.T)
    n = int(near.argmin())
    if near[n] > _ON_IT:
        return off[n] / near[n]
    aside = np.array([ways[n, 1], -ways[n, 0]]) / math.sqrt(long[n])
    x, y = line.T
    # Which way round a closed line runs says which side of it is out.
    turned = float(np.dot(x[:-1], y[1:]) - np.dot(x[1:], y[:-1]))
    return aside if turned >= 0 else -aside
