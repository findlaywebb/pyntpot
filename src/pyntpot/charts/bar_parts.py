"""Bars: amounts as lengths, side by side.

Key type: `Bars`, shaded with ruled lines where the manner shades.

They work in full-size pixels and draw nothing. They add nothing up: a table with more rows than the panel has room for is
refused.

Invariants: a bar's end is at its amount; every amount is a bar, or is refused by its row, or, where it only closes the bar
before it, is named in the log; no two bars are ruled alike, and the same table is always ruled the same.
"""

import dataclasses
import logging
import math
from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np
import numpy.typing as npt

from pyntpot.charts.columns import read_column
from pyntpot.charts.dates import Dates, days
from pyntpot.charts.drawn import Coloured, Drawn, Inked
from pyntpot.charts.line_parts import Curve
from pyntpot.charts.manner import Manner
from pyntpot.charts.measures import Categories, Measure
from pyntpot.charts.places import Panel
from pyntpot.charts.shading import shaded_side, shading_lines, thinned_strengths
from pyntpot.charts.table_checks import as_long_as, none_missing, not_empty, numbers, on_the_side

log = logging.getLogger(__name__)

#: The share of its place that a bar on a measure of names takes up.
_NAMED_WIDE = 0.68
#: How far apart two sides are before they are two sides, in pixels: no bar is narrower.
_TOUCHING_PX = 0.5
#: A measure's end, a rounding error's worth past which a bar still ends on it.
_SLACK = 1e-9


@dataclass(frozen=True, eq=False)
class Bars:
    """Amounts as bars, side by side.

    They stand on the measure across the panel, or lie along the one up it when that is `Categories`. One that runs past
    the panel's side is cut there. Each has a place of its own: what is stacked, or hangs two to a place, is a second
    `Bars` with a `foot`, or with places moved along by a bar's width.

    Attributes:
        on: The panel.
        at: Where each bar begins, or its name on a measure of `Categories`, where it stands in the middle of its
            place.
        amounts: Where each bar ends, on the measure it runs along. That is how long it is only where it stands on 0:
            a bar of 3 stacked on one of 5 has a foot of 5 and an amount of 8. None or NaN is no bar.
        wide: How wide a bar is, in the measure's own amounts (whole days, on `Dates`), or as a share of its place
            among names. None runs each bar to where the next begins, so that the last row only closes the
            one before it, and an amount there is not drawn and is named in a warning in the log; among names it is
            two thirds of the place.
        foot: What the bars stand on: one amount, one for each bar, or a `Curve` where they stand up. None is the
            panel's foot, and so is any place the line does not reach. Bars stacked on others stand on their amounts.
        colour: A `#rrggbb` or a pigment's name, one for all or one for each bar; None is the manner's next pot.
        shaded: Whether the bars are ruled with lines, in a manner that does so.

    Raises:
        ValueError: When the columns are empty or not of one length, a place or a bar's foot is missing, an amount or a foot is off
            the panel, `wide` is not over 0 or is under half a day, a place comes twice, bars overlap, or one is half a
            pixel wide or less.
    """

    on: Panel
    at: npt.ArrayLike | Sequence[str]
    amounts: npt.ArrayLike | Sequence[float | None]
    wide: float | None = None
    foot: float | Sequence[float] | Curve | None = None
    colour: str | Sequence[str] | None = None
    shaded: bool = True

    def __post_init__(self) -> None:
        """Refuse a table that no bars can stand for."""
        at, amounts = np.atleast_1d(read_column(self.at)), numbers(self.amounts)
        as_long_as("Bars", at=at, amounts=amounts)
        not_empty("Bars", "at", at)
        base, tall = (self.on.up, self.on.across) if self.lying else (self.on.across, self.on.up)
        none_missing("Bars", "at", at, base)
        on_the_side("Bars", "at", at, base)
        on_the_side("Bars", "amounts", amounts, tall)
        self._check_foot(at, amounts, tall)
        if self.colour is not None and not isinstance(self.colour, str):
            as_long_as("Bars", at=at, colour=self.colour)
        if self.wide is not None:
            self._check_width(self.wide, base)
        elif not isinstance(base, Categories):
            _check_places(at, amounts, base.share(at))
        self._check_sides(at, amounts)

    def _check_foot(self, at: np.ndarray, amounts: np.ndarray, tall: Measure) -> None:
        """Refuse a foot that is not one for all or one for each bar, on the panel."""
        if isinstance(self.foot, Curve):
            if self.lying:
                raise ValueError("Bars: bars that lie down stand on amounts, and not on a Curve")
            return
        if self.foot is None:
            return
        feet = numbers(self.foot)
        if np.ndim(self.foot):
            as_long_as("Bars", at=at, foot=feet)
        on_the_side("Bars", "foot", feet, tall)
        missing = np.flatnonzero(np.isnan(feet) & np.isfinite(amounts))
        if len(missing):
            raise ValueError(
                f"Bars: row {missing[0]} of foot is missing, so nothing says where its bar begins: give it, or leave "
                "out the row's amount"
            )

    def _check_width(self, wide: float, base: Measure) -> None:
        """Refuse a width of nothing, and one of no whole day."""
        if not 0 < wide < math.inf:
            raise ValueError(f"Bars: wide is over 0, got {wide}")
        if isinstance(base, Dates) and round(wide) == 0:
            raise ValueError(
                f"Bars: wide is {wide} days, and on Dates a bar is whole days wide, 1 or more"
            )

    def _check_sides(self, at: np.ndarray, amounts: np.ndarray) -> None:
        """Refuse bars that lie on one another, and one too narrow to be drawn."""
        begin, end = self._sides()
        order = np.argsort(begin, kind="stable")
        over = np.flatnonzero(begin[order][1:] - np.sort(end)[:-1] < -_TOUCHING_PX)
        if len(over):
            row = int(order[over[0] + 1])
            wide = _NAMED_WIDE if self.wide is None else self.wide
            raise ValueError(f"Bars: a bar {wide} wide runs into the next at row {row}, {at[row]}")
        drawn = np.isfinite(amounts)
        if self._last_closes:
            drawn[-1:] = False
        thin = np.flatnonzero(drawn & (end - begin <= _TOUCHING_PX))
        if len(thin):
            row = int(thin[0])
            raise ValueError(
                f"Bars: row {row}, at {at[row]}, is {round(end[row] - begin[row], 2):g} pixels wide on the panel, and a bar is "
                "over half a pixel: give fewer rows, a larger panel or one that runs further, or draw them as a Curve"
            )

    @property
    def _last_closes(self) -> bool:
        """Whether the last row is no bar and only says where the one before it ends."""
        return self.wide is None and not isinstance(
            self.on.up if self.lying else self.on.across, Categories
        )

    @property
    def lying(self) -> bool:
        """Whether the bars lie along the panel, which they do when its upright measure is of names."""
        return isinstance(self.on.up, Categories)

    def shapes(self) -> list[np.ndarray]:
        """Each bar's outline in full-size pixels, from the start of its end round to its foot."""
        return [self._turned(ring) for ring in self._rings()[0]]

    def drawn(self, manner: Manner) -> Drawn:
        """The bars' colour, their outlines and the lines they are shaded with."""
        rings, kept = self._rings()
        if not rings:
            return Drawn()
        colour = manner.pots[0] if self.colour is None else self.colour
        given = [colour] * len(numbers(self.amounts)) if isinstance(colour, str) else list(colour)
        strengths = thinned_strengths(len(rings))
        colours = []
        for pot in dict.fromkeys(given[n] for n in kept):
            own = [n for n, row in enumerate(kept) if given[row] == pot]
            shapes = [self._turned(rings[n]) for n in own]
            colours.append(Coloured(shapes, pot, strength=[strengths[n] for n in own], solid=True))
        ends, lit, dark = [], [], []
        for n, ring in enumerate(rings):
            ends.append(ring[:2])
            dark.append(ring[1:3])
            touches = n > 0 and abs(ring[0, 0] - rings[n - 1][1, 0]) < _TOUCHING_PX
            if not touches:
                lit.append(ring[[0, -1]])
        lines = [
            Inked([self._turned(line) for line in ends + lit], "outline"),
            Inked([self._turned(line) for line in dark], shaded_side(manner)),
        ]
        if self.shaded and manner.shading_px:
            level = not isinstance(self.foot, Curve)
            ruled = [
                line
                for ring in rings
                for line in shading_lines(ring, manner.shading_px, level=level)
            ]
            pen = dataclasses.replace(
                manner.pens.outline, width_px=0.85 * manner.pens.outline.width_px
            )
            lines.append(Inked([self._turned(line) for line in ruled], pen))
        return Drawn(colours=colours, lines=lines)

    def _turned(self, points: np.ndarray) -> np.ndarray:
        """Points along the bars' foot and out from it, as x and y."""
        return points[:, ::-1] if self.lying else points

    def _sides(self) -> tuple[np.ndarray, np.ndarray]:
        """Where each bar begins and ends along the foot, in full-size pixels, the lesser first."""
        measure = self.on.up if self.lying else self.on.across
        at = np.atleast_1d(np.asarray(self.at))
        share = measure.share(at)
        if isinstance(measure, Categories):
            half = 0.5 * (_NAMED_WIDE if self.wide is None else self.wide) / len(measure.names)
            first, last = share - half, share + half
        elif self.wide is None:
            first, last = share, np.append(share[1:], share[-1:])
        elif isinstance(measure, Dates):
            ends = days(at) + np.timedelta64(round(self.wide), "D")
            first, last = share, measure.share(ends)
        else:
            first, last = share, measure.share(np.asarray(at, np.float64) + self.wide)
        left, top, right, bottom = self.on.box
        start, length = (bottom, top - bottom) if self.lying else (left, right - left)
        last = np.clip(last, -_SLACK, 1 + _SLACK)
        sides = np.stack([start + first * length, start + last * length])
        return sides.min(axis=0), sides.max(axis=0)

    def _rings(self) -> tuple[list[np.ndarray], list[int]]:
        """Each bar as points along the foot and out from it, and the row each came from."""
        begin, end = self._sides()
        amounts = numbers(self.amounts)
        side = 0 if self.lying else 1
        out = self._out(amounts, side)
        rings, kept = [], []
        for n in np.flatnonzero(np.isfinite(amounts) & (end - begin > _TOUCHING_PX)):
            feet = self._feet(int(n), begin[n], end[n], side)
            top = np.array([[begin[n], out[n]], [end[n], out[n]]])
            rings.append(np.concatenate([top, feet[::-1]]))
            kept.append(int(n))
        return rings, kept

    def _out(self, amounts: np.ndarray, side: int) -> np.ndarray:
        """Where amounts fall along the way the bars run, in full-size pixels."""
        level = self.on.up if side else self.on.across
        share = level.share(np.where(np.isfinite(amounts), amounts, level.value(0.0)))
        left, top, right, bottom = self.on.box
        return bottom + share * (top - bottom) if side else left + share * (right - left)

    def _feet(self, row: int, begin: float, end: float, side: int) -> np.ndarray:
        """The foot of one bar, from its beginning to its end."""
        edge = self.on.box[3] if side else self.on.box[0]
        if self.foot is None:
            return np.array([[begin, edge], [end, edge]])
        if isinstance(self.foot, Curve):
            points = np.concatenate([np.empty(0), *(run[:, 0] for run in self.foot.runs())])
            within = points[(points > begin) & (points < end)]
            x = np.concatenate([[begin], np.unique(within), [end]])
            level = self.foot.level_at(np.clip(x, begin + 1e-6, end - 1e-6))
            known = np.isfinite(level)
            # Where the line stops within the bar its last value holds to the bar's side.
            level = np.interp(x, x[known], level[known]) if known.any() else np.full(len(x), edge)
            return np.stack([x, level], axis=1)
        feet = numbers(self.foot)
        level = float(self._out(feet[[row if len(feet) > 1 else 0]], side)[0])
        return np.array([[begin, level], [end, level]])


def _check_places(at: np.ndarray, amounts: np.ndarray, share: np.ndarray) -> None:
    """Refuse places that bars cannot run between from each to the next, and say what the last row's amount comes to."""
    given = bool(np.isfinite(amounts[-1:]).any())
    if len(at) == 1 and given:
        raise ValueError("Bars: one row has no next for its bar to run to: say how wide it is")
    steps = np.diff(share)
    twice = np.flatnonzero(steps == 0)
    if len(twice):
        row = int(twice[0])
        raise ValueError(
            f"Bars: rows {row} and {row + 1} of at are both {at[row]}, and a bar runs from its place to the next: give "
            "each place once, and what stacks as a second Bars with a foot"
        )
    back = np.flatnonzero(np.sign(steps) != np.sign(steps[:1])) + 1
    if len(back):
        raise ValueError(
            f"Bars: row {back[0]} of at, {at[back[0]]}, turns back, and a bar runs from its place to the next: sort the "
            "rows, or say how wide a bar is"
        )
    if given:
        log.warning(
            "Bars: row %d, %s at %s, is not drawn: the last row only closes the bar before it. Say how wide a bar is, or "
            "end the table with a place that has no amount",
            len(at) - 1,
            amounts[-1],
            at[-1],
        )
