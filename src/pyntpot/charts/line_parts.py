"""Lines and the space between them: the parts of a chart that follow a quantity along its panel.

Key types: `Curve`, a quantity as a line, with a stripe of colour along it; `Between`, the space between two lines,
coloured for which of them is on top. Lines that are only lines, such as a coast, are in `lines_and_shapes`.

They work in full-size pixels and draw nothing.

Invariants: a line goes through its values to within the manner's `stray_px`; a missing value is a gap, and is never drawn
or coloured across; every value that is given is seen.
"""

import itertools
from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np
import numpy.typing as npt

from pyntpot.charts.columns import read_column
from pyntpot.charts.drawn import Coloured, Drawn, Inked, PenName, Striped
from pyntpot.charts.manner import Manner
from pyntpot.charts.places import Panel
from pyntpot.charts.table_checks import as_long_as, none_missing, numbers, on_the_side
from pyntpot.ink import Pen
from pyntpot.letters import Setting, TickStyle, axis

#: The fewest points of a line.
_LINE = 2
#: How far the stripe lies over its line, as a share of its own width.
_STRIPE_OVER = 0.55
#: The gap between a line and its name, in type sizes.
_NAME_GAP = 0.45
#: How large the ring round a value alone is, from its middle, and how far its name's feet are under that, in type sizes.
_RING, _FEET = 0.3, 0.33


@dataclass(frozen=True, eq=False)
class Curve:
    """A quantity as a line, from value to value.

    No line goes through a value with a gap on both sides, or through the only one there is: that one is a small ring
    at its place, filled with the stripe's colour.

    Attributes:
        on: The panel it is on.
        across: Where each value stands across the panel, running one way.
        up: The values; None or NaN is a gap.
        colour: The colour of the stripe along it: a `#rrggbb`, a pigment's name, None for the manner's next
            pot, or empty for no stripe.
        name: What is lettered along it, or beside its first value where every one stands alone.
        name_at: How far along the line the middle of its name is, 0 to 1.
        pen: What it is drawn with.
        stripe_px: How wide the stripe is.

    Raises:
        ValueError: When the columns are not of one length, a value is off the panel, there is no value at all, or
            `across` has a gap or a place twice, or turns back.
    """

    on: Panel
    across: npt.ArrayLike
    up: npt.ArrayLike | Sequence[float | None]
    colour: str | None = None
    name: str = ""
    name_at: float = 0.7
    pen: PenName | Pen = "outline"
    stripe_px: float = 9.0

    def __post_init__(self) -> None:
        """Refuse a table that no line goes through."""
        across, up = np.atleast_1d(read_column(self.across)), numbers(self.up)
        as_long_as("Curve", across=across, up=up)
        if np.isnan(up).all():
            raise ValueError("Curve: no row of up has a value, so there is no line: leave it out")
        none_missing("Curve", "across", across, self.on.across)
        on_the_side("Curve", "across", across, self.on.across)
        on_the_side("Curve", "up", up, self.on.up)
        steps = np.diff(self.on.across.share(across))
        twice = np.flatnonzero(steps == 0) + 1
        if len(twice):
            raise ValueError(
                f"Curve: row {twice[0]} of across is {across[twice[0]]}, the same as the row before, and a line has "
                "one value at a place; Lines takes lines that run straight up"
            )
        if not ((steps > 0).all() or (steps < 0).all()):
            raise ValueError("Curve: across has to run one way; Lines takes lines that turn back")

    def runs(self) -> list[np.ndarray]:
        """The line in full-size pixels, a piece for each run of two values or more with no gap in it."""
        return [piece for piece in self._known() if len(piece) >= _LINE]

    def _known(self) -> list[np.ndarray]:
        """The places of the values that are there, a piece for each run with no gap in it, however short."""
        points = self.on.at(self.across, numbers(self.up))
        known = np.isfinite(points).all(axis=1)
        edges = np.flatnonzero(np.diff(known.astype(int))) + 1
        pieces = np.split(np.arange(len(points)), edges)
        return [points[piece] for piece in pieces if known[piece[0]]]

    def level_at(self, x: np.ndarray) -> np.ndarray:
        """How far down the sheet the line is at each x, in full-size pixels; NaN where there is no line."""
        out = np.full(len(x), np.nan)
        for run in self.runs():
            ordered = run[np.argsort(run[:, 0])]
            here = (x >= ordered[0, 0]) & (x <= ordered[-1, 0])
            out[here] = np.interp(x[here], ordered[:, 0], ordered[:, 1])
        return out

    def drawn(self, manner: Manner) -> Drawn:
        """The line, its stripe and its name, and a ring at each value that stands alone."""
        runs = self.runs()
        alone = [piece[0] for piece in self._known() if len(piece) < _LINE]
        colour = manner.pots[0] if self.colour is None else self.colour
        beside = [_over(run, _STRIPE_OVER * self.stripe_px) for run in runs]
        stripes = (Striped(beside, colour, self.stripe_px),) if colour else ()
        lines = [Inked(runs, self.pen, hand="free")]
        turn = np.linspace(0, 2 * np.pi, 25)
        round_it = _RING * manner.type_size() * np.stack([np.cos(turn), np.sin(turn)], axis=1)
        rings = [place + round_it for place in alone]
        if rings:
            lines.append(Inked(rings, "fine", hand="exact"))
        words = ()
        if self.name:
            words = (
                self._named(max(runs, key=len), manner) if runs else self._beside(alone[0], manner)
            )
        return Drawn(
            colours=[Coloured([ring[:-1] for ring in rings], colour, solid=True)]
            if rings and colour
            else (),
            stripes=stripes if runs else (),
            lines=lines,
            words=words,
        )

    def _beside(self, place: np.ndarray, manner: Manner) -> tuple[Setting, ...]:
        """The name level beside a value that stands alone, on the side where the panel has more room."""
        size = manner.type_size(1.1)
        left, _, right, _ = self.on.box
        side = 1 if place[0] < (left + right) / 2 else -1
        off = _RING * manner.type_size() + _NAME_GAP * size
        foot = (float(place[0] + side * off), float(place[1] + _FEET * size))
        align = "start" if side > 0 else "end"
        return (Setting(self.name, size, anchor=foot, align=align, face=manner.faces.words),)

    def _named(self, run: np.ndarray, manner: Manner) -> tuple[Setting, ...]:
        """The name along the longest run, on a smoother line than the values make."""
        size = manner.type_size(1.1)
        pattern = Setting("", size, anchor=(0.0, 0.0), face=manner.faces.words)
        x = np.linspace(run[:, 0].min(), run[:, 0].max(), 200)
        level = self.level_at(x)
        wide = max(round(0.5 * len(self.name) * size / (x[1] - x[0])), 1)
        shares = np.arange(-wide, wide + 1)
        near = np.clip(np.arange(len(x))[:, None] + shares[None], 0, len(x) - 1)
        smooth = np.stack([x, level[near].mean(axis=1)], axis=1)
        length = float(np.hypot(*np.diff(smooth, axis=0).T).sum())
        gap = _NAME_GAP * size + self.stripe_px * (1 if self.colour != "" else 0)
        beside = TickStyle(side=-1, tick_px=0, gap_px=gap, turned="along")
        named = axis([(self.name_at * length, self.name)], smooth, pattern, style=beside)
        return tuple(named.words)


def _over(run: np.ndarray, by_px: float) -> np.ndarray:
    """A line moved square to itself, to the side that is up the page."""
    way = np.gradient(run, axis=0)
    way /= np.maximum(np.hypot(*way.T)[:, None], 1e-9)
    aside = np.stack([way[:, 1], -way[:, 0]], axis=1)
    return run + by_px * aside * np.where(aside[:, 1] > 0, -1, 1)[:, None]


@dataclass(frozen=True, eq=False)
class Between:
    """The space between two lines, in one colour where the first is on top and another where the second is.

    The two are compared as they lie on the sheet, so they may be on two panels that share a box and measure
    different things. Where either has a gap, or has stopped, the paper is bare.

    Attributes:
        one: The first line.
        other: The second, or a value on the first one's panel, for the space down to it.
        colour: The colour where the first is on top: a `#rrggbb`, a pigment's name, None for the manner's
            next pot, or empty for bare paper.
        other_colour: The colour where the second is.

    Raises:
        ValueError: When it is drawn, if the second is a value that is missing or off the panel.
    """

    one: Curve
    other: Curve | float
    colour: str | None = None
    other_colour: str | None = None

    def drawn(self, manner: Manner) -> Drawn:
        """The space as shapes, a colour for each side."""
        over, under = self.spaces()
        pots = manner.pots
        first = pots[0] if self.colour is None else self.colour
        second = pots[1 % len(pots)] if self.other_colour is None else self.other_colour
        colours = [
            Coloured(shapes, colour)
            for shapes, colour in ((over, first), (under, second))
            if shapes and colour
        ]
        return Drawn(colours=colours)

    def spaces(self) -> tuple[list[np.ndarray], list[np.ndarray]]:
        """The shapes where the first line is on top, and those where the second is, in full-size pixels."""
        x, one, other = self._levels()
        # Down the sheet is larger, so the line on top has the smaller level.
        gap = other - one
        crossed = np.flatnonzero(gap[:-1] * gap[1:] < 0)
        share = gap[crossed] / (gap[crossed] - gap[crossed + 1])
        places = x[crossed] + share * (x[crossed + 1] - x[crossed])
        levels = one[crossed] + share * (one[crossed + 1] - one[crossed])
        order = np.argsort(np.concatenate([x, places]), kind="stable")
        x, one, other = (
            np.concatenate(pair)[order] for pair in ((x, places), (one, levels), (other, levels))
        )
        over: list[np.ndarray] = []
        under: list[np.ndarray] = []
        side = np.sign(np.nan_to_num((other - one)[:-1] + (other - one)[1:]))
        # Both ends of a step may be there with a gap between them.
        middle = (x[:-1] + x[1:]) / 2
        for line in (self.one, self.other):
            if isinstance(line, Curve):
                side[np.isnan(line.level_at(middle))] = 0
        for value, group in itertools.groupby(range(len(side)), key=lambda n: side[n]):
            steps = list(group)
            if value == 0:
                continue
            part = slice(steps[0], steps[-1] + 2)
            there = np.stack([x[part], one[part]], axis=1)
            back = np.stack([x[part], other[part]], axis=1)[::-1]
            (over if value > 0 else under).append(np.concatenate([there, back]))
        return over, under

    def _levels(self) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """Every x that either line has a point at, and how far down each line is there."""
        runs = self.one.runs()
        if isinstance(self.other, Curve):
            runs = runs + self.other.runs()
        x = np.unique(np.concatenate([run[:, 0] for run in runs])) if runs else np.empty(0)
        one = self.one.level_at(x)
        if isinstance(self.other, Curve):
            return x, one, self.other.level_at(x)
        on = self.one.on
        if np.isnan(numbers(self.other)).any():
            raise ValueError(
                "Between: other is missing: give the value the space goes down to, or a Curve"
            )
        on_the_side("Between", "other", self.other, on.up)
        return x, one, np.full(len(x), on.at(on.across.value(0.0), self.other)[0, 1])
