"""Lines and the space between them: the parts of a chart that follow a quantity along its panel.

Key types: `Line`, a quantity as a line, with a stripe of colour along it; `Between`, the space between two lines,
coloured for which of them is on top; `Paths`, lines that are only lines, such as a coast or a river; `Areas`,
shapes in the panel's own measures, such as a lake.

They work in full-size pixels and draw nothing.

Invariants: a line goes through its values to within the manner's `stray_px`; a missing value is a gap and is never drawn
across.
"""

import itertools
from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np
import numpy.typing as npt

from pyntpot.charts.clipping import lines_within, shape_within
from pyntpot.charts.drawn import Coloured, Drawn, Inked, PenName, Striped
from pyntpot.charts.manner import Manner
from pyntpot.charts.places import Panel
from pyntpot.charts.table_checks import as_long_as, numbers, on_the_side
from pyntpot.ink import Pen
from pyntpot.letters import Setting, TickStyle, axis

#: The fewest points of a line and of a shape.
_LINE, _SHAPE = 2, 3
#: How far the stripe lies over its line, as a share of its own width.
_STRIPE_OVER = 0.55
#: The gap between a line and its name, in type sizes.
_NAME_GAP = 0.45


@dataclass(frozen=True, eq=False)
class Line:
    """A quantity as a line, from value to value.

    Attributes:
        on: The panel it is on.
        across: Where each value stands across the panel, running one way.
        up: The values; None or NaN is a gap.
        colour: The colour of the stripe along it: a `#rrggbb`, a pigment's name, None for the manner's next
            pot, or empty for no stripe.
        name: What is lettered along it.
        name_at: How far along the line the middle of its name is, 0 to 1.
        pen: What it is drawn with.
        stripe_px: How wide the stripe is.

    Raises:
        ValueError: When the columns are not of one length, a value is off the panel, or `across` turns back.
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
        across, up = np.atleast_1d(np.asarray(self.across)), numbers(self.up)
        as_long_as("Line", across=across, up=up)
        on_the_side("Line", "across", across, self.on.across)
        on_the_side("Line", "up", up, self.on.up)
        steps = np.diff(self.on.across.share(across))
        if not ((steps > 0).all() or (steps < 0).all()):
            raise ValueError("Line: across has to run one way; Paths takes lines that turn back")

    def runs(self) -> list[np.ndarray]:
        """The line in full-size pixels, a piece for each run of values with no gap in it."""
        points = self.on.at(self.across, numbers(self.up))
        known = np.isfinite(points).all(axis=1)
        edges = np.flatnonzero(np.diff(known.astype(int))) + 1
        pieces = np.split(np.arange(len(points)), edges)
        return [points[piece] for piece in pieces if known[piece[0]] and len(piece) >= _LINE]

    def level_at(self, x: np.ndarray) -> np.ndarray:
        """How far down the sheet the line is at each x, in full-size pixels; NaN where there is no line."""
        out = np.full(len(x), np.nan)
        for run in self.runs():
            ordered = run[np.argsort(run[:, 0])]
            here = (x >= ordered[0, 0]) & (x <= ordered[-1, 0])
            out[here] = np.interp(x[here], ordered[:, 0], ordered[:, 1])
        return out

    def drawn(self, manner: Manner) -> Drawn:
        """The line, its stripe and its name."""
        runs = self.runs()
        colour = manner.pots[0] if self.colour is None else self.colour
        beside = [_over(run, _STRIPE_OVER * self.stripe_px) for run in runs]
        stripes = (Striped(beside, colour, self.stripe_px),) if colour else ()
        words = self._named(max(runs, key=len), manner) if self.name and runs else ()
        return Drawn(stripes=stripes, lines=(Inked(runs, self.pen, hand="free"),), words=words)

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
    different things.

    Attributes:
        one: The first line.
        other: The second, or a value on the first one's panel, for the space down to it.
        colour: The colour where the first is on top: a `#rrggbb`, a pigment's name, None for the manner's
            next pot, or empty for bare paper.
        other_colour: The colour where the second is.
    """

    one: Line
    other: Line | float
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
        if isinstance(self.other, Line):
            runs = runs + self.other.runs()
        x = np.unique(np.concatenate([run[:, 0] for run in runs])) if runs else np.empty(0)
        one = self.one.level_at(x)
        if isinstance(self.other, Line):
            return x, one, self.other.level_at(x)
        on = self.one.on
        on_the_side("Between", "other", self.other, on.up)
        return x, one, np.full(len(x), on.at(on.across.value(0.0), self.other)[0, 1])


@dataclass(frozen=True, eq=False)
class Paths:
    """Lines in a panel's measures that are only lines: a coast, a river, a road.

    What runs past the panel is cut off at its edge.

    Attributes:
        on: The panel.
        lines: The lines, `(n, 2)` values each, across and up: longitude first on a map.
        pen: What they are drawn with.
        colour: A `#rrggbb`, or empty for the manner's black.
        dash_px: The lengths of a dash and of the gap after it; empty for whole lines.
    """

    on: Panel
    lines: Sequence[npt.ArrayLike]
    pen: PenName | Pen = "fine"
    colour: str = ""
    dash_px: tuple[float, ...] = ()

    def drawn(self, manner: Manner) -> Drawn:
        """The lines, as loosely as the hand draws them."""
        placed = [self.on.at(*np.asarray(line, np.float64).T) for line in self.lines]
        inside = lines_within(placed, self.on.box)
        return Drawn(
            lines=(Inked(inside, self.pen, "free", dash_px=self.dash_px, colour=self.colour),)
        )


@dataclass(frozen=True, eq=False)
class Areas:
    """Shapes in a panel's measures: a lake, a county, a year marked off.

    What runs past the panel is cut off at its edge, and no line is drawn along the cut.

    Attributes:
        on: The panel.
        shapes: Each shape's outline, `(n, 2)` values, across and up: longitude first on a map.
        colour: A `#rrggbb`, a pigment's name, None for the manner's next pot, or empty for no colour.
        holes: Shapes left bare, an island in a lake.
        pen: What the outlines are drawn with; None draws none.
        strength: How strong the colour is beside the manner's own.
    """

    on: Panel
    shapes: Sequence[npt.ArrayLike]
    colour: str | None = None
    holes: Sequence[npt.ArrayLike] = ()
    pen: PenName | Pen | None = "fine"
    strength: float = 1.0

    def drawn(self, manner: Manner) -> Drawn:
        """The shapes filled and their outlines."""
        colour = manner.pots[0] if self.colour is None else self.colour
        shapes, holes = (
            [self.on.at(*np.asarray(ring, np.float64).T) for ring in rings]
            for rings in (self.shapes, self.holes)
        )
        kept, bare = (
            [ring for ring in (shape_within(r, self.on.box) for r in rings) if len(ring) >= _SHAPE]
            for rings in (shapes, holes)
        )
        colours = [Coloured(kept, colour, holes=bare, strength=self.strength)]
        rings = [np.concatenate([ring, ring[:1]]) for ring in shapes + holes]
        edges = lines_within(rings, self.on.box)
        return Drawn(
            colours=colours if colour and kept else [],
            lines=[Inked(edges, self.pen, "free")] if self.pen is not None else [],
        )
