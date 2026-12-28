"""Bands: a road as wide as what goes along it, as Charles Joseph Minard drew an army or a trade.

Key type: `FlowBand`.

It works in full-size pixels and draws nothing. A `Key` shows how wide an amount is, since no axis can. It joins and
splits nothing by itself: each band is given its own way, and `side` and `aside_px` lay two along one.

Invariants: across a stretch, square to its way, the band is `px_each` pixels wide for each of its amount, however thin
that is, and where it crosses or comes back over itself it is painted once and whole; two stretches meet along the line that
halves their corner, or are cut across where it is very sharp, so there is no gap at a bend.
"""

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from itertools import pairwise
from typing import Literal

import numpy as np
import numpy.typing as npt

from pyntpot.charts.columns import read_column
from pyntpot.charts.drawn import Coloured, Drawn, Inked
from pyntpot.charts.manner import Manner
from pyntpot.charts.measures import figure_text
from pyntpot.charts.places import Panel
from pyntpot.charts.table_checks import numbers
from pyntpot.ink.curves import spline
from pyntpot.letters import Setting, measure_setting

#: The sharpest corner that two stretches meet along the middle of: how far out it runs, in half widths.
_LONGEST_CORNER = 2.0
#: How far apart the points of a swept way are, in pixels.
_STEP_PX = 6.0
#: A stretch narrower than this has a line down its middle, in pixels.
_THIN_PX = 2.5
#: The paper between a band and a figure that stands off it, and round one across it, in figures' sizes.
_AWAY = 0.35
#: A stretch shorter than this many figures' sizes has no figure.
_SHORT = 1.4
#: A line of letters that goes less than this to the right for each pixel of its length reads up the page.
_UPRIGHT = 0.35
#: How far a letter's feet are from the middle of its height, in type sizes.
_FEET = 0.33


@dataclass(frozen=True, eq=False)
class FlowBand:
    """A way across a panel, as wide as the amount that goes along it.

    A band is stepped where its amounts change. One that splits is two: begin the second where it leaves the
    first, and move each aside to its own edge.

    What goes out and what comes home along one way are two bands, the one on the `"left"` and the other on the
    `"right"`. To have the two together lie evenly about the way, move both by `(out - home) * px_each / 2`.

    Its width is its number and is never widened to be seen. A stretch under two and a half pixels wide is painted
    at its true width, and has a hair line ruled down it, which shows where it goes and stands for no amount.

    Attributes:
        on: The panel, a map's or any other.
        path: The way, `(n, 2)` values, across and up: longitude first on a map. It has no gap in it; a way that is
            broken is two bands.
        amounts: What goes along each stretch from one point to the next, n - 1 of them; or n, one at each
            point, the last of which is not read; or one number for the whole way.
        px_each: How many full-size pixels wide the band is for each one of the amount.
        colour: A `#rrggbb`, a pigment's name, or None for the manner's next pot.
        side: Where the band lies: its `"middle"` on the way, or all of it to the `"left"` or the `"right"` of the
            way it goes. What goes in and what comes out share a path as a left and a right.
        aside_px: How far the band is moved from there, to the right of its way, in full-size pixels.
        curved: Whether the way sweeps through its points, or is straight from one to the next.
        figures: Whether each stretch has its amount lettered across it, or beside it where it is narrow; or how an
            amount is written, such as `lambda gwh: f"{gwh / 1000:.1f}"`. An amount that follows its like is not
            written again, nor one on a stretch shorter than about one and a half figures.
        figure_size: The size of those, in an axis's figures' sizes.
        outlined: Whether a line is drawn down each edge.

    Raises:
        ValueError: When the amounts are not n or n - 1, one is under 0 or missing, a point of the path is missing,
            two that follow one another are the same, or `px_each` is not over 0.
    """

    on: Panel
    path: npt.ArrayLike
    amounts: float | npt.ArrayLike
    px_each: float
    colour: str | None = None
    side: Literal["middle", "left", "right"] = "middle"
    aside_px: float = 0.0
    curved: bool = False
    figures: bool | Callable[[float], str] = False
    figure_size: float = 1.0
    outlined: bool = False

    def __post_init__(self) -> None:
        """Refuse a table that is no band."""
        path, amounts = read_column(self.path, np.float64), self._amounts()
        count = len(path)
        if count < 2 or len(amounts) not in {count - 1, count}:  # noqa: PLR2004 - a way has two ends
            raise ValueError(
                f"FlowBand: a path of {count} points takes {count - 1} amounts, or {count}, and has {len(amounts)}"
            )
        used = amounts[: count - 1]
        wrong = np.flatnonzero(~((used >= 0) & np.isfinite(used)))
        if len(wrong):
            raise ValueError(
                f"FlowBand: amount {wrong[0]} is {used[wrong[0]]}, and a width is 0 or more"
            )
        if not self.px_each > 0:
            raise ValueError(f"FlowBand: px_each is over 0, got {self.px_each}")
        missing = np.flatnonzero(~np.isfinite(path).all(axis=1))
        if len(missing):
            across, up = path[missing[0]].tolist()
            raise ValueError(
                f"FlowBand: point {missing[0]} of the path is ({across}, {up}), and a band has no gap: leave the point "
                "out, or draw a band on each side of it"
            )
        still = np.flatnonzero((np.diff(path, axis=0) == 0).all(axis=1))
        if len(still):
            raise ValueError(
                f"FlowBand: points {still[0]} and {still[0] + 1} of the path are the same"
            )

    def _amounts(self) -> np.ndarray:
        """The amounts as a column, one for each stretch where one was given for them all."""
        given = numbers(self.amounts)
        return (
            np.repeat(given, len(np.asarray(self.path)) - 1)
            if np.ndim(self.amounts) == 0
            else given
        )

    def width_px(self, amount: float) -> float:
        """How wide the band is for an amount, in full-size pixels."""
        return amount * self.px_each

    def edges(self) -> list[tuple[np.ndarray, np.ndarray]]:
        """The left and the right edge of each stretch in turn, `(n, 2)` full-size pixels, along its way."""
        points, stops = self._way()
        begins, ends = _corners(points)
        out = []
        for amount, first, last in zip(self._amounts(), stops[:-1], stops[1:], strict=False):
            left, right = self._offsets(float(amount))
            line = points[first : last + 1]
            out_of_it = np.concatenate([begins[first:last], ends[last - 1 : last]])
            out.append((line + out_of_it * left, line + out_of_it * right))
        return out

    def _offsets(self, amount: float) -> tuple[float, float]:
        """How far to the right of the way the left and the right edge of an amount are."""
        wide = self.width_px(amount)
        left = self.aside_px + {"middle": -wide / 2, "left": -wide, "right": 0.0}[self.side]
        return left, left + wide

    def _rings(self) -> list[np.ndarray]:
        """The band as four-sided shapes: one for each straight piece of its way, and one across each very sharp corner.

        One outline for the whole band would leave out what it covers twice, where it crosses itself or comes back.
        """
        points, stops = self._way()
        begins, ends = _corners(points)
        pieces: list[np.ndarray | None] = []
        for amount, first, last in zip(self._amounts(), stops[:-1], stops[1:], strict=False):
            offsets = np.array(self._offsets(float(amount)))[:, None]
            pieces += [
                np.concatenate(
                    [points[n] + begins[n] * offsets, points[n + 1] + ends[n] * offsets[::-1]]
                )
                if amount > 0
                else None
                for n in range(first, last)
            ]
        across = [
            np.stack([one[3], other[0], other[1], one[2]])
            for n, (one, other) in enumerate(pairwise(pieces))
            if one is not None and other is not None and (ends[n] != begins[n + 1]).any()
        ]
        return [piece for piece in pieces if piece is not None] + across

    def drawn(self, manner: Manner) -> Drawn:
        """The band's colour, a line down what is thin, its edges if they are wanted, and its figures."""
        colour = manner.pots[0] if self.colour is None else self.colour
        edges = self.edges()
        amounts = self._amounts()[: len(edges)]
        there = _runs(edges, amounts)
        thin = [
            (left + right) / 2 for amount, left, right in there if self.width_px(amount) < _THIN_PX
        ]
        lines = [Inked(thin, "hair", "exact")] if thin else []
        if self.outlined:
            lines.append(Inked([edge for _, *pair in there for edge in pair], "outline", "exact"))
        return Drawn(
            colours=[Coloured(self._rings(), colour, solid=True, brushed=self._way()[0])]
            if there
            else [],
            lines=lines,
            words=self._words(manner, edges) if self.figures else [],
        )

    def _way(self) -> tuple[np.ndarray, list[int]]:
        """The points of the way in pixels, and which of them are the ones that were given."""
        given = self.on.at(*np.asarray(self.path, np.float64).T)
        if not self.curved or len(given) < 3:  # noqa: PLR2004 - two points have no bend
            return given, list(range(len(given)))
        swept = np.array(spline([(float(x), float(y)) for x, y in given], _STEP_PX))
        stops = [0]
        for point in given[1:]:
            ahead = np.hypot(*(swept[stops[-1] + 1 :] - point).T)
            stops.append(stops[-1] + 1 + int(np.flatnonzero(ahead < ahead.min() + 1e-6)[0]))
        return swept, stops

    def _words(self, manner: Manner, edges: list[tuple[np.ndarray, np.ndarray]]) -> list[Setting]:
        """Each new amount once: across the band where there is room for it, and beside it where not."""
        words: list[Setting] = []
        said: float | None = None
        for (left, right), amount in zip(edges, self._amounts(), strict=False):
            line = (left + right) / 2
            gone = np.append(0, np.cumsum(np.hypot(*np.diff(line, axis=0).T)))
            size = manner.type_size(self.figure_size)
            if amount in {said, 0} or gone[-1] < _SHORT * size:
                continue
            said = float(amount)
            half = float(gone[-1]) / 2
            middle, start, end = (
                np.array([np.interp(at, gone, line[:, k]) for k in (0, 1)])
                for at in (half, half - 1, half + 1)
            )
            words.append(self._figure(float(amount), middle, (end - start) / 2, manner))
        return words

    def _figure(
        self, amount: float, middle: np.ndarray, way: np.ndarray, manner: Manner
    ) -> Setting:
        """One amount square to the way, reading from left to right, or up the page where the way is about level."""
        right = np.array([-way[1], way[0]]) / np.hypot(*way)
        upright = abs(right[0]) < _UPRIGHT
        across = -right if (right[1] > 0 if upright else right[0] < 0) else right
        size, half = manner.type_size(self.figure_size), self.width_px(amount) / 2
        foot = middle + _FEET * size * np.array([-across[1], across[0]])
        text = self.figures(amount) if callable(self.figures) else figure_text(amount)
        word = Setting(text, size, anchor=(0, 0), face=manner.faces.figures)
        wide = measure_setting(word)[0]
        inside = 2 * half > wide + 2 * _AWAY * size
        # Off its own side, so that it is not on the other of two bands that share a way.
        beside = across if self.side == "middle" else right * (1 if self.side == "right" else -1)
        off = 0.0 if inside else half + _AWAY * size + wide / 2
        ends = foot + beside * off + across * (np.array([[-0.75], [0.75]]) * wide)
        return Setting(text, size, path=ends, align="middle", face=manner.faces.figures)


def _runs(
    edges: Sequence[tuple[np.ndarray, np.ndarray]], amounts: np.ndarray
) -> list[tuple[float, np.ndarray, np.ndarray]]:
    """The edges of the stretches that follow one another with one amount, joined, so that no line begins on another."""
    changes = np.flatnonzero(np.diff(amounts)) + 1
    out = []
    for run in np.split(np.arange(len(edges)), changes.tolist()):
        if amounts[run[0]] > 0:
            left, right = (np.concatenate([edges[n][k] for n in run.tolist()]) for k in (0, 1))
            out.append((float(amounts[run[0]]), left, right))
    return out


def _corners(points: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """For each straight piece of a way, the step to its right at its start and at its end.

    It is the step that keeps both of the pieces that meet there one pixel wide. Where they meet so sharply that
    it would run out to a spike each piece ends square instead, and the corner is cut across.
    """
    ways = np.diff(points, axis=0)
    ways /= np.hypot(*ways.T)[:, None]
    aside = np.stack([-ways[:, 1], ways[:, 0]], axis=1)
    both = aside[:-1] + aside[1:]
    square = np.maximum((both**2).sum(axis=1), 1e-9)
    meets = both * (2 / square)[:, None]
    sharp = (2 / np.sqrt(square) > _LONGEST_CORNER)[:, None]
    begins = np.concatenate([aside[:1], np.where(sharp, aside[1:], meets)])
    ends = np.concatenate([np.where(sharp, aside[:-1], meets), aside[-1:]])
    return begins, ends
