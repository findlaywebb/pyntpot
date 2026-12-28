"""Amounts as discs on a map, or as discs cut into wedges: what Charles Joseph Minard drew over the departments of France.

Key type: `Discs`.

It works in full-size pixels and draws nothing.

Invariants: a disc's area is its amount, at one scale for all of them, and a wedge's turn is its share of its disc; a smaller disc
lies over a larger; every row has its disc or is accounted for.
"""

import logging
import math
from collections.abc import Sequence
from dataclasses import dataclass
from functools import cached_property
from itertools import pairwise

import numpy as np
import numpy.typing as npt

from pyntpot.atlas.areas import rows_of
from pyntpot.atlas.map_panel import Area, MapPanel
from pyntpot.atlas.pushing import pushed_apart
from pyntpot.atlas.standing import Standing, standing_places
from pyntpot.atlas.step_colours import whole_strength
from pyntpot.atlas.table_rows import on_the_map
from pyntpot.charts import Coloured, Drawn, Inked, Manner
from pyntpot.charts.table_checks import all_there, as_long_as, numbers
from pyntpot.letters import Setting, measure_setting

logger = logging.getLogger(__name__)

#: The paper between two discs that are moved apart, in pixels.
_GAP_PX = 2.5
#: How far apart the points of a disc's edge are, in pixels, and the fewest there are.
_STEP_PX, _FEWEST = 1.0, 24
#: How far a name's corners may be from the middle of its disc, as a share of its radius; the paper before one that stands
#: beside its disc, how far apart its rows are and how far a letter's feet are under its middle, in its own size.
_FULL, _AWAY, _ROWS_APART, _FEET = 0.94, 0.4, 1.06, 0.33
#: How large the dot is at a place whose disc is elsewhere, in pixels.
_DOT_PX = 2.2


@dataclass(frozen=True, eq=False)
class Discs:
    """An amount at each place as a disc of its area, or several as the wedges of one.

    A disc lies on the map wherever the map is, so it is as true on a globe as on a map that keeps areas.

    Attributes:
        on: The map.
        which: Whose amounts they are: names or codes, whose discs stand well inside the country; or the places themselves,
            `(n, 2)` longitudes and latitudes.
        amounts: One for each row; or a row of them for each cause, as `charts.Wedges` has, and each disc is then cut by its
            causes' shares, the first from the top and clockwise. One of 0 has no disc.
        most: The amount whose disc has the radius `radius_px`. No amount is over it.
        radius_px: That radius, in full-size pixels.
        colours: One for all or one for each disc; or one for each cause. None is the manner's pots.
        among: What the names are looked up in: a continent, some countries, or regions of the caller's own.
        names: What each disc is called, lettered in it where there is room and to the right of it where there is not; a line break
            begins a new row, and empty is no name.
        off_px: How far each disc is moved off its place, `(n, 2)` pixels to the right and down, so that it is clear of another.
            A hair line leads back to the place.
        apart: Whether the discs are moved until none overlaps, each as near its place as it can be. This is a cartogram: it
            says how much and beside whom, and no longer where, so it goes without the land under it. A name with no room in its
            disc is then left out, and the log says which.
        may_leave_out: Whether rows that are not on this map are left out, and are then in `left_out`. Otherwise they
            are refused.

    Raises:
        ValueError: When a name finds nothing, two rows are one country, a row is not on the map, an amount is missing, under 0 or over
            `most`, a column is not as long as the table, or there is no room for the discs apart.
    """

    on: MapPanel
    which: Sequence[str] | npt.ArrayLike
    amounts: npt.ArrayLike
    most: float
    radius_px: float
    colours: str | Sequence[str] | None = None
    among: Area | None = None
    names: Sequence[str] | npt.ArrayLike = ()
    off_px: npt.ArrayLike | None = None
    apart: bool = False
    may_leave_out: bool = False

    def __post_init__(self) -> None:
        """Refuse a table that no discs stand for."""
        if not (0 < self.most < math.inf and 0 < self.radius_px < math.inf):
            raise ValueError("Discs: most and radius_px are over 0 and finite")
        stood, table = self._stood, self._table
        as_long_as("Discs", which=stood.names, amounts=table[0])
        if self._called:
            as_long_as("Discs", which=stood.names, names=self._called)
        if self.off_px is not None and np.shape(self.off_px) != (len(stood.names), 2):
            raise ValueError(
                f"Discs: off_px is a move across and one down for each of {len(stood.names)} rows"
            )
        if self.off_px is not None:
            all_there("Discs", "off_px", self.off_px)
        for cause, row in zip(*np.nonzero(~(np.isfinite(table) & (table >= 0))), strict=True):
            of = f" for cause {cause}" if len(table) > 1 else ""
            told = "no amount" if np.isnan(table[cause, row]) else f"{table[cause, row]:g}"
            raise ValueError(
                f"Discs: row {row}, {stood.names[row]}, has {told}{of}: a disc is of 0 or more, so leave the row "
                "out and say on the map that it is"
            )
        over = np.flatnonzero(self.totals > self.most * (1 + 1e-9))
        if len(over):
            row = over[0]
            raise ValueError(
                f"Discs: row {row}, {stood.names[row]}, has {self.totals[row]:g}, which is over most, {self.most:g}"
            )
        self._check_colours()
        self.centres  # noqa: B018 - refuses rows off the map, and discs there is no room for

    def _check_colours(self) -> None:
        """Refuse colours that are neither one for all nor one for each."""
        if self.colours is None or isinstance(self.colours, str):
            if isinstance(self.colours, str) and len(self._table) > 1:
                raise ValueError(f"Discs: {len(self._table)} causes have a colour each")
            return
        causes, rows = self._table.shape
        wanted = causes if causes > 1 else rows
        if len(self.colours) != wanted:
            each = "cause" if causes > 1 else "disc"
            raise ValueError(
                f"Discs: there is a colour for each {each}, {wanted}, got {len(self.colours)}"
            )

    @cached_property
    def _stood(self) -> Standing:
        """The place of each row."""
        return standing_places("Discs", self.on, self.which, self.among)

    @cached_property
    def _called(self) -> list[str]:
        """What each disc is called, nothing where the column has a gap; empty when none has a name."""
        return [name if isinstance(name, str) else "" for name in rows_of(self.names)]

    @cached_property
    def _table(self) -> np.ndarray:
        """The amounts, a row for each cause."""
        return np.atleast_2d(numbers(self.amounts))

    @cached_property
    def totals(self) -> np.ndarray:
        """What each disc stands for, one for each row of the table."""
        return self._table.sum(axis=0)

    @cached_property
    def radii(self) -> np.ndarray:
        """Each disc's radius, in full-size pixels, one for each row of the table."""
        return self.radius_px * np.sqrt(self.totals / self.most)

    @property
    def causes(self) -> int:
        """How many amounts each disc is cut by."""
        return len(self._table)

    def radius_of(self, amount: float) -> float:
        """How large the disc of an amount is, in full-size pixels: its radius."""
        return self.radius_px * math.sqrt(amount / self.most)

    @cached_property
    def _there(self) -> np.ndarray:
        """Which rows are on the map."""
        return on_the_map(
            "Discs", self._stood.names, self._stood.shown.tolist(), may_leave_out=self.may_leave_out
        )

    @property
    def left_out(self) -> tuple[str, ...]:
        """The rows that are not on this map, by name."""
        return tuple(
            name for name, there in zip(self._stood.names, self._there, strict=True) if not there
        )

    @cached_property
    def centres(self) -> np.ndarray:
        """Each disc's middle, `(n, 2)` full-size pixels, one for each row of the table; NaN for one that is not on the map."""
        points = self._stood.points.copy()
        if self.off_px is not None:
            points += np.asarray(self.off_px, np.float64)
        rows = np.flatnonzero(self._there & (self.totals > 0))
        if self.apart and len(rows):
            try:
                points[rows] = pushed_apart(points[rows], self.radii[rows], self.on.box, _GAP_PX)
            except ValueError as exc:
                raise ValueError(f"Discs: {exc}") from exc
        return points

    def _order(self) -> list[int]:
        """The rows that have a disc, the largest first, and of two alike the first first."""
        rows = np.flatnonzero(self._there & (self.totals > 0)).tolist()
        return sorted(rows, key=lambda row: (-self.radii[row], row))

    def drawn(self, manner: Manner) -> Drawn:
        """The discs from the largest to the smallest, their edges where no smaller one covers them, and their names."""
        order = self._order()
        colours: list[Coloured] = []
        edges: list[np.ndarray] = []
        for n, row in enumerate(order):
            over = order[n + 1 :]
            laid, lines = self._disc(row, manner)
            colours += laid
            edges += [
                piece
                for line in lines
                for piece in _uncovered(line, self.centres[over], self.radii[over])
            ]
        leads, dots = self._leads(order)
        return Drawn(
            colours=colours,
            lines=[
                Inked(edges, "fine", "exact"),
                Inked(leads, "hair"),
                Inked(dots, "fine", "exact"),
            ],
            words=self._words(order, manner),
        )

    def _disc(self, row: int, manner: Manner) -> tuple[list[Coloured], list[np.ndarray]]:
        """The colours of one disc and its lines: its edge, and the sides of its wedges."""
        centre, radius = self.centres[row], float(self.radii[row])
        strength = whole_strength(manner.colouring)
        if len(self._table) == 1:
            own = manner.pots[0] if self.colours is None else self.colours
            colour = own if isinstance(own, str) else own[row]
            ring = round_edge(centre, radius)
            return [Coloured([ring], colour, strength=strength, solid=True)], [ring]
        pots = manner.pots if self.colours is None else self.colours
        turns = np.concatenate([[0.0], np.cumsum(self._table[:, row]) / self.totals[row]])
        colours, sides = [], []
        for cause, (first, last) in enumerate(pairwise(turns.tolist())):
            if last <= first:
                continue
            arc = _arc(centre, radius, first, last)
            whole = last - first >= 1
            ring = arc if whole else np.concatenate([[centre], arc])
            colour = pots[cause % len(pots)]
            colours.append(Coloured([ring], colour, strength=strength, solid=True))
            if not whole:
                sides.append(_stepped(centre, arc[0]))
        return colours, [round_edge(centre, radius), *sides]

    def _leads(self, order: Sequence[int]) -> tuple[list[np.ndarray], list[np.ndarray]]:
        """A line from each place to a disc that was moved off it, and a dot at the place."""
        if self.off_px is None or self.apart:
            return [], []
        leads, dots = [], []
        for row in order:
            place, centre, radius = self._stood.points[row], self.centres[row], self.radii[row]
            away = float(np.hypot(*(centre - place)))
            if away <= radius:
                continue
            leads.append(np.stack([place, centre + (place - centre) * radius / away]))
            dots.append(round_edge(place, _DOT_PX / 2))
        return leads, dots

    def _words(self, order: Sequence[int], manner: Manner) -> list[Setting]:
        """The names, each in its disc or to the right of it."""
        if not self._called:
            return []
        size, face = manner.type_size(), manner.faces.words
        words: list[Setting] = []
        unnamed: list[str] = []
        for row in order:
            rows = [each for each in self._called[row].split("\n") if each]
            if not rows:
                continue
            (x, y), radius = self.centres[row], float(self.radii[row])
            wide = max(
                measure_setting(Setting(each, size, anchor=(0, 0), face=face))[0] for each in rows
            )
            tall = size * (_ROWS_APART * (len(rows) - 1) + 2 * _FEET)
            inside = math.hypot(wide, tall) / 2 <= _FULL * radius
            if self.apart and not inside:
                unnamed.append(" ".join(rows))
                continue
            foot = y + _FEET * size - _ROWS_APART * size * (len(rows) - 1) / 2
            for n, each in enumerate(rows):
                left = x if inside else x + radius + _AWAY * size
                anchor = (float(left), float(foot + n * _ROWS_APART * size))
                align = "middle" if inside else "start"
                words.append(Setting(each, size, anchor=anchor, align=align, face=face))
        if unnamed:
            logger.warning(
                "Discs: %d names have no room in their discs and are left out: %s",
                len(unnamed),
                ", ".join(unnamed),
            )
        return words


def round_edge(centre: np.ndarray, radius: float) -> np.ndarray:
    """The whole edge of a disc, closed."""
    return _arc(centre, radius, 0.0, 1.0)


def _arc(centre: np.ndarray, radius: float, first: float, last: float) -> np.ndarray:
    """Points round a circle from one turn to another, both from its top and clockwise; all the way round it is closed."""
    count = max(math.ceil(2 * math.pi * radius * (last - first) / _STEP_PX), _FEWEST)
    turns = 2 * math.pi * np.linspace(first, last, count + 1) - math.pi / 2
    return centre + radius * np.stack([np.cos(turns), np.sin(turns)], axis=1)


def _stepped(one: np.ndarray, other: np.ndarray) -> np.ndarray:
    """A straight line with points as close as an edge's."""
    count = max(math.ceil(float(np.hypot(*(other - one))) / _STEP_PX), 1)
    return one + np.linspace(0, 1, count + 1)[:, None] * (other - one)


def _uncovered(line: np.ndarray, centres: np.ndarray, radii: np.ndarray) -> list[np.ndarray]:
    """What of a line no disc covers."""
    if not len(centres):
        return [line]
    away = np.hypot(line[:, None, 0] - centres[None, :, 0], line[:, None, 1] - centres[None, :, 1])
    bare = (away >= radii).all(axis=1)
    if bare.all():
        return [line]
    parts = np.split(np.arange(len(line)), np.flatnonzero(np.diff(bare)) + 1)
    return [line[part] for part in parts if bare[part[0]] and len(part) > 1]
