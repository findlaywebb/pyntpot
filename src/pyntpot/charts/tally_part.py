"""Tallies: a small bar for every one of a count, stacked off its place as Dr John Snow stacked the deaths of a street.

Key type: `Tallies`.

It works in full-size pixels and draws nothing.

Invariants: there are as many bars as the count, each as long and as thick as the next, so a pile's height is its
number; a part of one is a bar as much shorter. A hand's strays move no count and no pile's far end.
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
from pyntpot.ink.keyed import keyed_rng

#: A place this near the line it stands off has no side of its own, in pixels.
_ON_IT = 0.5
#: How far a hand's bars stray: each step up a column, a bar along itself and in its length, in pixels, and its lean.
_STEP_STRAYS_PX, _ASIDE_PX, _LONGER_PX, _LEANS_DEG = 0.5, 0.55, 0.9, 0.9
#: The clear ground round a pile, in pixels.
_CLEAR_PX = 4.0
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
        row: How many bars stand side by side before the next row begins further off. In rows of five a reader counts
            by fives; the last row is the short one, so a pile's length is still its number.
        off_px: The paper between a place and its first bar, for a mark there; None is as much as between two bars.
        slide_px: How far a pile is moved along its first row, to its right as it rises, so that it misses a name or
            a bank: one for all, or one for each.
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
    row: int = 1
    off_px: float | None = None
    slide_px: float | npt.ArrayLike = 0.0
    colour: str = ""

    def __post_init__(self) -> None:
        """Refuse a table that no piles stand for."""
        at, counts = np.asarray(self.at, np.float64), numbers(self.counts)
        as_long_as("Tallies", at=at, counts=counts)
        wrong = np.flatnonzero(~(counts >= 0))
        if len(wrong):
            raise ValueError(f"Tallies: count {wrong[0]} is {counts[wrong[0]]}, and is 0 or more")
        if not (self.each > 0 and self.long_px > 0 and self.thick_px > 0 and self.row > 0):
            raise ValueError("Tallies: each, long_px, thick_px and row are over 0")

    def piles(self) -> list[list[np.ndarray]]:
        """Each place's bars, the first nearest to it, every one a line down its middle in full-size pixels.

        They are where a ruler would put them; `drawn` lays them by hand, within two pixels of there.
        """
        places = self.on.at(*np.asarray(self.at, np.float64).T)
        ways = self._ways(places)
        slides = np.broadcast_to(np.asarray(self.slide_px, np.float64), len(places))
        places = places + slides[:, None] * np.stack([-ways[:, 1], ways[:, 0]], axis=1)
        return [
            self._pile(place, way, count / self.each)
            for place, way, count in zip(places, ways, numbers(self.counts), strict=True)
        ]

    def drawn(self, manner: Manner) -> Drawn:
        """The bars, each one stroke of a pen as wide as it is thick, and the ground cleared round each pile."""
        piles = self.piles()
        bars = [bar for n, pile in enumerate(piles) for bar in self._by_hand(pile, n)]
        pen = replace(Pen.ruling(self.thick_px), blob=0.0, lift_to=0.95, vary=0.05, dip_px=0.0)
        clear = [self._round(pile) for pile in piles if pile]
        return Drawn(lines=[Inked(bars, pen, colour=self.colour)], clear=clear)

    def _by_hand(self, pile: list[np.ndarray], place: int) -> list[np.ndarray]:
        """A pile's bars as they were laid: each column by itself, so that no two line up into a grille."""
        out: list[np.ndarray] = []
        for column in range(min(self.row, len(pile))):
            rng = keyed_rng(place, "tallies", column)
            bars = np.array(pile[column :: self.row])
            steps = rng.normal(0, _STEP_STRAYS_PX, len(bars)).cumsum()
            # The far end is where the count puts it, however the bars before it were spaced.
            steps -= np.linspace(0, 1, len(bars)) * steps[-1] if len(bars) > 1 else steps
            half = (bars[:, 1] - bars[:, 0]) / 2
            long = np.hypot(*half.T)[:, None]
            way = half / np.maximum(long, 1e-9)
            off = np.stack([-way[:, 1], way[:, 0]], axis=1)
            aside, lean, longer = (
                rng.normal(0, stray, (len(bars), 1)).clip(-2 * stray, 2 * stray)
                for stray in (_ASIDE_PX, math.radians(_LEANS_DEG), _LONGER_PX)
            )
            middle = bars.mean(axis=1) + np.clip(steps, -1, 1)[:, None] * off + aside * way
            half = half + longer / 2 * way + lean * long * off
            out += list(np.stack([middle - half, middle + half], axis=1))
        return out

    def _round(self, pile: list[np.ndarray]) -> np.ndarray:
        """The outline of a pile's ground, a little larger than its bars."""
        points = np.concatenate(pile)
        along = pile[0][1] - pile[0][0]
        along = along / np.hypot(*along)
        off = np.array([-along[1], along[0]])
        x, y = points @ along, points @ off
        deep = _CLEAR_PX + self.thick_px / 2
        left, right = x.min() - _CLEAR_PX, x.max() + _CLEAR_PX
        near, far = y.min() - deep, y.max() + deep
        return np.array(
            [
                along * a + off * b
                for a, b in ((left, near), (right, near), (right, far), (left, far))
            ]
        )

    def _pile(self, place: np.ndarray, way: np.ndarray, count: float) -> list[np.ndarray]:
        """One place's bars, a row at a time, the last row the short one."""
        along = np.array([-way[1], way[0]])
        step = self.thick_px + self.gap_px
        whole = math.ceil(count - _LEAST)
        columns = min(self.row, whole)
        off = self.gap_px if self.off_px is None else self.off_px
        bars = []
        for n in range(whole):
            row, column = divmod(n, self.row)
            aside = (column - (columns - 1) / 2) * (self.long_px + 1.5 * self.gap_px)
            middle = place + way * (off + self.thick_px / 2 + row * step) + along * aside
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
