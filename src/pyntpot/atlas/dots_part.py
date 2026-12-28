"""Amounts as dots spread over a country, each for so many: what Armand Frère de Montizon drew of the French in 1830.

Key type: `Dots`.

It works in full-size pixels and draws nothing.

Invariants: a country has as many dots as its amount has of `each`, to the nearest, or the log says how many it lacks; they are spread over the whole of it, so that one cut
by the edge of the map is as thick with them as it would be whole; none is outside it or in a lake, but for the few of a place that is
smaller than they are, such as Hong Kong, which stand together about it.
"""

import logging
import math
from collections.abc import Callable, Sequence
from dataclasses import dataclass, replace
from functools import cached_property

import numpy as np
import numpy.typing as npt

from pyntpot.atlas.lakes_on_page import lakes_on
from pyntpot.atlas.map_panel import Area, MapPanel
from pyntpot.atlas.page_cutting import on_page_shapes
from pyntpot.atlas.regions import Region, Regions
from pyntpot.atlas.scattering import HEAP, heaped, scattered
from pyntpot.atlas.sphere import degrees
from pyntpot.atlas.standing import square_px, well_inside
from pyntpot.atlas.surface import Surface
from pyntpot.atlas.table_rows import on_the_map, refuse_unequal, regions_of, with_rows
from pyntpot.charts import Drawn, Inked, Manner
from pyntpot.charts.measures import figure_text
from pyntpot.charts.table_checks import as_long_as, numbers
from pyntpot.ink import Pen
from pyntpot.ink.keyed import keyed_rng

logger = logging.getLogger(__name__)

#: The radius of the Earth, in kilometres.
_EARTH_KM = 6371.0
#: How much of an area dots may take up when they are thrown on it and kept off one another.
_FULL = 0.5
#: How many of all the dots may be missing for want of room, as a share, before the table is refused.
_SPARED = 0.05
#: How much more of the Earth is asked for than the box has, in its own widths each way.
_ROOM = 12.0


@dataclass(frozen=True, eq=False)
class Dots:
    """Dots spread over countries, one for so many of what is counted.

    The eye adds them up and sees how thick they are, so the map keeps areas or is refused. Say on the map what a dot is, and that it stands for
    so many somewhere in the country and not at that place.

    Attributes:
        on: The map. It keeps areas.
        which: Whose amounts they are: names or codes.
        amounts: One for each row, a total and not a rate.
        each: How much one dot stands for.
        size_px: How large a dot is across, in full-size pixels.
        colours: One for all, or one for each row; None is the manner's black. An island too small for a coast is a black dot as well, so
            give a colour on a map that has such.
        among: What the names are looked up in: a continent, some countries, or regions of the caller's own.
        where: How thick they are from place to place within a country, such as a surface of how many people there are; the count of each country
            is still its own. None is as thick all over it.
        may_leave_out: Whether rows that are not on this map are left out, and are then in `left_out`. Otherwise they
            are refused.

    Raises:
        ValueError: When a name finds nothing, two rows are one country, a row is not on the map, an amount is missing or under 0, over one in
            twenty of all the dots have no room in their countries, or the map draws some areas over a tenth larger than others.
    """

    on: MapPanel
    which: Sequence[str] | npt.ArrayLike
    amounts: npt.ArrayLike
    each: float
    size_px: float = 3.0
    colours: str | Sequence[str] | None = None
    among: Area | None = None
    where: Surface | None = None
    may_leave_out: bool = False

    def __post_init__(self) -> None:
        """Refuse a table that no dots stand for, and a map that would not show it fairly."""
        if not (self.each > 0 and self.size_px > 0):
            raise ValueError("Dots: each and size_px are over 0")
        amounts = numbers(self.amounts)
        as_long_as("Dots", which=self._regions, amounts=amounts)
        if not (self.colours is None or isinstance(self.colours, str)):
            as_long_as("Dots", which=self._regions, colours=self.colours)
        wrong = np.flatnonzero(~(np.isfinite(amounts) & (amounts >= 0)))
        if len(wrong):
            row = int(wrong[0])
            told = "no amount" if np.isnan(amounts[row]) else f"{amounts[row]:g}"
            raise ValueError(
                f"Dots: row {row}, {self._regions[row].name}, has {told}: there are 0 dots or more, so leave the row out "
                "and say on the map that it is"
            )
        rows = np.flatnonzero(self._there).tolist()
        refuse_unequal("Dots", self.on, [ring for n in rows for ring in self._shapes[n][0]], so="")
        self._refuse_crowds()
        self._tell_of_none()

    def _refuse_crowds(self) -> None:
        """Refuse a table with too many dots for its countries, and say in the log what is not painted where only a few places are too small."""
        lost = self._due - self.counts
        if not lost.any():
            return
        if lost.sum() > _SPARED * self._due.sum():
            row = int(lost.argmax())
            count, most = int(self._due[row]), self._most(row)
            times = count / max(most, 1)
            raise ValueError(
                f"Dots: row {row}, {self._regions[row].name}, has {count} dots and room for {most}: make each "
                f"{_two_figures(self.each * times, math.ceil)} or more, or size_px "
                f"{_two_figures(self.size_px / times**0.5, math.floor)} or less"
            )
        logger.warning(
            "Dots: too small for all their dots, so say on the map how many are not painted: %s",
            ", ".join(
                f"{self._regions[row].name} lacks {lost[row]} of {self._due[row]}"
                for row in np.flatnonzero(lost)
            ),
        )

    def _most(self, row: int) -> int:
        """How many dots a row's country has room for."""
        outlines, holes = self._shapes[row]
        room = sum(map(square_px, outlines)) - sum(map(square_px, holes))
        return int(_FULL * room / (np.pi * self.size_px**2 / 4))

    def _tell_of_none(self) -> None:
        """Say in the log which rows have an amount and come to no dot."""
        if self.under_half:
            amounts = numbers(self.amounts)
            lost = sum(
                amounts[n]
                for n, region in enumerate(self._regions)
                if region.name in self.under_half
            )
            logger.warning(
                "Dots: under half a dot, and so with none, %.2g per cent of the whole: %s",
                100 * lost / amounts.sum(),
                ", ".join(self.under_half),
            )

    @cached_property
    def _among(self) -> Regions:
        """What the names are looked up in."""
        return with_rows(self.on.found(self.among), self.which)

    @cached_property
    def _regions(self) -> list[Region]:
        """The region of each row."""
        return regions_of("Dots", self.which, self._among)

    @cached_property
    def _whole(self) -> MapPanel:
        """The map with no edge but its projection's, so that a country is not cut by the box."""
        left, top, right, foot = self.on.box
        wide, tall = _ROOM * (right - left), _ROOM * (foot - top)
        return replace(self.on, box=(left - wide, top - tall, right + wide, foot + tall))

    @cached_property
    def _shapes(self) -> list[tuple[list[np.ndarray], list[np.ndarray]]]:
        """The outlines and the holes of each row's country, past the box as well as in it."""
        return [on_page_shapes(region.rings, self._whole) for region in self._regions]

    @cached_property
    def _there(self) -> np.ndarray:
        """Which rows are on the map."""
        shown = [bool(on_page_shapes(region.rings, self.on)[0]) for region in self._regions]
        names = [region.name for region in self._regions]
        return on_the_map("Dots", names, shown, may_leave_out=self.may_leave_out)

    @property
    def left_out(self) -> tuple[str, ...]:
        """The rows that are not on this map, by name."""
        return self._named(~self._there)

    @cached_property
    def counts(self) -> np.ndarray:
        """How many dots each row has, in the whole of its country: as many as its amount comes to, or as it has room for."""
        room = [max(self._most(row), HEAP) for row in range(len(self._regions))]
        return np.minimum(self._due, room)

    @cached_property
    def _due(self) -> np.ndarray:
        """How many dots each row's amount comes to; of a country that a round map's edge cuts, for the share it has."""
        shares = np.ones(len(self._regions))
        for n, (region, (outlines, holes)) in enumerate(
            zip(self._regions, self._shapes, strict=True)
        ):
            if self._whole.shows(degrees(np.concatenate(region.rings))).all():
                continue
            drawn = sum(map(square_px, outlines)) - sum(map(square_px, holes))
            whole = region.square_km * (self.on.px_each / _EARTH_KM) ** 2
            shares[n] = min(drawn / whole, 1.0)
        return np.where(self._there, np.rint(numbers(self.amounts) * shares / self.each), 0).astype(
            int
        )

    @property
    def under_half(self) -> tuple[str, ...]:
        """The rows with an amount that comes to no dot, by name."""
        return self._named((numbers(self.amounts) > 0) & self._there & (self.counts == 0))

    @property
    def crowded(self) -> tuple[str, ...]:
        """The rows with fewer dots than their amount comes to, for want of room, by name."""
        return self._named(self.counts < self._due)

    def _named(self, rows: np.ndarray) -> tuple[str, ...]:
        """The names of some of the rows, each by whether it is one of them."""
        return tuple(region.name for region, each in zip(self._regions, rows, strict=True) if each)

    @cached_property
    def points(self) -> list[np.ndarray]:
        """The dots of each row that are in the box, `(n, 2)` full-size pixels.

        One that would be cut by the edge of the box is not among them, and the log says how many of whose there are.
        """
        lakes = lakes_on(self._whole)
        (left, top, right, foot), half = self.on.box, self.size_px / 2
        low, high = np.array([left, top]), np.array([right, foot])
        out: list[np.ndarray] = []
        cut: dict[str, int] = {}
        for row, count in enumerate(self.counts.tolist()):
            outlines, holes = self._shapes[row]
            if count > self._most(row):
                dots = heaped(well_inside(outlines, holes), count, self.size_px)
            else:
                rng = keyed_rng(0, "dots", self._regions[row].name)
                bare = [*holes, *lakes.water]
                dots = scattered(outlines, bare, count, self.size_px, rng, self._thick)
            painted = _within(dots, low + half, high - half)
            whole = all(_within(ring, low, high).all() for ring in outlines)
            due = _within(dots, low, high) | whole
            out.append(dots[painted])
            cut[self._regions[row].name] = int((due & ~painted).sum())
        told = ", ".join(f"{count} of {name}" for name, count in cut.items() if count)
        if told:
            logger.warning("Dots: over the edge of the map, and so not painted: %s", told)
        return out

    def _thick(self, points: np.ndarray) -> np.ndarray:
        """How thick the dots are at some points of the page."""
        if self.where is None:
            return np.ones(len(points))
        return self.where.at(np.stack(self._whole.read(points), axis=1))

    def drawn(self, manner: Manner) -> Drawn:
        """The dots, each a touch of a pen as wide as it is."""
        del manner  # With no colour of its own a dot is the manner's black.
        own = self.colours
        by_colour: dict[str, list[np.ndarray]] = {}
        for row, dots in enumerate(self.points):
            colour = (own or "") if own is None or isinstance(own, str) else own[row]
            by_colour.setdefault(colour, []).append(dots)
        inked = [touched(np.concatenate(dots), self.size_px, n) for n, dots in by_colour.items()]
        return Drawn(lines=[each for each in inked if each.lines])


def _within(points: np.ndarray, low: np.ndarray, high: np.ndarray) -> np.ndarray:
    """Which points are in a box."""
    return ((points >= low) & (points <= high)).all(axis=1)


def _two_figures(value: float, rounded: Callable[[float], int]) -> str:
    """A number over 0 to two figures, rounded up or down so that what is said to be enough is."""
    grain = 10.0 ** (math.floor(math.log10(value)) - 1)
    return figure_text(rounded(round(value / grain, 6)) * grain)


def touched(points: np.ndarray, size_px: float, colour: str = "") -> Inked:
    """A dot of ink at each of some points."""
    lines = [np.stack([point, point + (0.01, 0.0)]) for point in points]  # noqa: RUF005 - a sum
    return Inked(lines, Pen(width_px=size_px), "exact", colour=colour)
