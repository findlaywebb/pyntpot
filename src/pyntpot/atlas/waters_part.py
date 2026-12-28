"""Rivers and lakes on a map: lines that grow toward the sea, and water inside the land.

Key types: `Rivers`; `Lakes`, coloured.

They draw nothing and work in full-size pixels. `Land` leaves the larger lakes bare and draws their shores, and has no rivers.

Invariants: a river is never thinner lower down than it is higher up, but where it parts; no river is drawn over a lake that the map has.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from functools import cached_property

import numpy as np

from pyntpot.atlas.areas import asked_names
from pyntpot.atlas.lakes_on_page import lakes_on
from pyntpot.atlas.map_panel import Area, MapPanel
from pyntpot.atlas.page_cutting import on_page_lines, on_page_shapes
from pyntpot.atlas.sphere import vectors
from pyntpot.atlas.standing import holds_points
from pyntpot.atlas.waters import RiverCourse, lakes, one_river, rivers, rivers_called
from pyntpot.charts import Coloured, Drawn, Inked, Manner
from pyntpot.charts.lines_and_shapes import water_lining
from pyntpot.charts.water_lines import water_lines
from pyntpot.ink import Pen

#: How a river's width grows with what is above it: a little less than evenly, so that a middling one is still seen.
_GROWS = 0.8
#: How far apart a river's widths are taken, in pixels.
_EACH_PX = 6.0


@dataclass(frozen=True, eq=False)
class Rivers:
    """Rivers that thicken from their source to their mouth.

    Their width goes by how many kilometres of river are above each point, that river's own and its tributaries', and not by how much water they
    carry: the Murray is drawn heavier than the Orinoco, which carries many times as much.

    Attributes:
        on: The map.
        of: Which rivers: names, or those that `rivers` gives. None is every river of the set that is `least_px` long here.
        within: The land they are drawn in, such as `"Africa"`; a river stops at its border. None is all of the map.
        widest_px: How wide the longest of them is at its mouth. The rest have their share of that.
        finest_px: How wide they are at a source.
        colour: A `#rrggbb`, or empty for the manner's black.
        least_px: The shortest river that is drawn unasked, by all that is seen of it here, in pixels.

    Raises:
        ValueError: When a name finds nothing or several rivers of this map, a river that is named is not on it, or `finest_px` is not over 0 and up to `widest_px`.
    """

    on: MapPanel
    of: str | RiverCourse | Sequence[str | RiverCourse] | None = None
    within: Area | None = None
    widest_px: float = 5.0
    finest_px: float = 0.9
    colour: str = ""
    least_px: float = 40.0

    def __post_init__(self) -> None:
        """Refuse widths that are none, and rivers that are not here."""
        if not 0 < self.finest_px <= self.widest_px:
            raise ValueError(
                f"Rivers: finest_px is over 0 and up to widest_px, got {self.finest_px:g} and {self.widest_px:g}"
            )
        _ = self.reaches

    @cached_property
    def reaches(self) -> list[tuple[np.ndarray, np.ndarray]]:
        """What is drawn: each line, `(n, 2)` full-size pixels down the stream, and the kilometres of river above each point of it."""
        named = self._named
        land = (
            None
            if self.within is None
            else on_page_shapes(self.on.land(self.within).rings(), self.on)
        )
        bare = lakes_on(self.on)
        out: list[tuple[np.ndarray, np.ndarray]] = []
        for river in rivers() if named is None else named:
            seen = self._seen(river)
            if named is not None and not seen:
                raise ValueError(f"Rivers: the {river.name or 'river'} is not on this map")
            if named is None and sum(_length(line)[-1] for line, _ in seen) < self.least_px:
                continue
            for reach in seen:
                kept = ~_in(reach[0], bare.water, bare.islands)
                if land is not None:
                    kept &= _in(reach[0], *land)
                out += _runs(reach, kept)
        return out

    @property
    def _named(self) -> list[RiverCourse] | None:
        """The rivers asked for. Of several that have a name, the one that is on the map is meant."""
        if self.of is None:
            return None
        out: list[RiverCourse] = []
        of = [self.of] if isinstance(self.of, RiverCourse) else asked_names("Rivers", self.of)
        for each in of:
            if isinstance(each, RiverCourse):
                out.append(each)
                continue
            found = rivers_called(each)
            here = [river for river in found if self._seen(river)]
            out.append(one_river(each, here or found[:1]))
        return list(dict.fromkeys(out))

    def _seen(self, river: RiverCourse) -> list[tuple[np.ndarray, np.ndarray]]:
        """What the map has of a river, on the page."""
        out = []
        for line, above in zip(river.lines, river.above_km, strict=True):
            for piece in on_page_lines([vectors(line)], self.on):
                fine = _evenly(piece)
                places = np.stack(self.on.read(fine), axis=1)
                if np.isfinite(places).any():
                    out.append((fine, _above(_with_ends(places), line, above)))
        return out

    def drawn(self, manner: Manner) -> Drawn:
        """The lines, each as wide along it as its share."""
        del manner  # A river's width is its own, whatever pens the manner has.
        if not self.reaches:
            return Drawn()
        most = max(float(above[-1]) for _, above in self.reaches)
        more = self.widest_px - self.finest_px
        widths = [
            self.finest_px + more * (_even_steps(line, above) / most) ** _GROWS
            for line, above in self.reaches
        ]
        lines = [line for line, _ in self.reaches]
        pen = Pen(width_px=1.0)
        return Drawn(
            lines=[Inked(lines, pen, "exact", gives_way=True, colour=self.colour, widths=widths)]
        )


@dataclass(frozen=True, eq=False)
class Lakes:
    """The lakes of a map, coloured.

    Attributes:
        on: The map.
        colour: A `#rrggbb`, a pigment's name, None for the manner's next pot, which is what `Sea` has, or empty for no colour.
        of: Which lakes, by name. With no names it is every one of the set that `Land` leaves bare.
        strength: How strong the colour is beside the manner's own.
        lined: How many water-lines shade them from the shore in; a lake too narrow for the last has fewer.

    Raises:
        ValueError: When a name finds nothing, a lake that is named is not on the map, or `lined` is under 0.
    """

    on: MapPanel
    colour: str | None = None
    of: str | Sequence[str] = ()
    strength: float = 1.0
    lined: int = 0

    def __post_init__(self) -> None:
        """Refuse lakes that are not here, and less than no lines."""
        if self.lined < 0:
            raise ValueError(f"Lakes: lined is {self.lined}, and is 0 or more")
        for region in lakes(*self._names) if self._names else ():
            if not on_page_shapes(region.rings, self.on)[0]:
                raise ValueError(f"Lakes: {region.name} is not on this map")

    @property
    def _names(self) -> tuple[str, ...]:
        """The names asked for."""
        return tuple(str(name) for name in asked_names("Lakes", self.of))

    def drawn(self, manner: Manner) -> Drawn:
        """The water and the lines that shade it, and no shore."""
        water, islands = self.shapes()
        if not water:
            return Drawn()
        colour = manner.pots[0] if self.colour is None else self.colour
        lines = water_lines(water, islands, self.on.box, self.lined) if self.lined else []
        paint = Coloured(water, colour, holes=islands, strength=self.strength)
        return Drawn(colours=[paint] if colour else [], lines=water_lining(lines))

    def shapes(self) -> tuple[Sequence[np.ndarray], Sequence[np.ndarray]]:
        """The outlines of the water and of the land in it, in full-size pixels."""
        if self._names:
            return on_page_shapes(lakes(*self._names).rings(), self.on)
        every = lakes_on(self.on)
        return every.water, every.islands


def _with_ends(places: np.ndarray) -> np.ndarray:
    """Places along a line, with the next for one that has none: an end at a globe's edge can be read as just past it."""
    there = np.flatnonzero(np.isfinite(places).all(axis=1))
    every = np.arange(len(places))
    after = np.clip(np.searchsorted(there, every), 0, len(there) - 1)
    return places[there[after]]


def _above(places: np.ndarray, line: np.ndarray, above: np.ndarray) -> np.ndarray:
    """The kilometres of river above some places on a line: those of the nearest of its points, and never fewer further down."""
    points = vectors(line)
    nearest = np.concatenate(
        [
            (some @ points.T).argmax(axis=1)
            for some in np.array_split(vectors(places), len(places) // 500 + 1)
        ]
    )
    return np.maximum.accumulate(above[nearest])


def _even_steps(line: np.ndarray, above: np.ndarray) -> np.ndarray:
    """What is above a line at even steps along it, as a pen takes its widths."""
    along = _length(line)
    return np.interp(np.linspace(0, along[-1], len(line)), along, above)


def _evenly(line: np.ndarray) -> np.ndarray:
    """A line with points at even steps along it as well as its own ends."""
    along = _length(line)
    at = np.linspace(0, along[-1], int(along[-1] / _EACH_PX) + 2)
    at = np.union1d(at, along)
    return np.stack([np.interp(at, along, line[:, k]) for k in (0, 1)], axis=1)


def _length(line: np.ndarray) -> np.ndarray:
    """How far along a line each of its points is, in pixels."""
    return np.append(0.0, np.cumsum(np.hypot(*np.diff(line, axis=0).T)))


def _in(
    points: np.ndarray, outlines: Sequence[np.ndarray], holes: Sequence[np.ndarray]
) -> np.ndarray:
    """Which points are in an area with some outlines and holes."""
    low, high = points.min(axis=0), points.max(axis=0)
    inside = np.zeros(len(points), bool)
    for rings, there in ((outlines, True), (holes, False)):
        for ring in rings:
            if (ring.min(axis=0) <= high).all() and (ring.max(axis=0) >= low).all():
                inside[holds_points(ring, points)] = there
    return inside


def _runs(
    reach: tuple[np.ndarray, np.ndarray], kept: np.ndarray
) -> list[tuple[np.ndarray, np.ndarray]]:
    """The stretches of a line whose points are kept."""
    line, above = reach
    parts = np.split(np.arange(len(line)), np.flatnonzero(np.diff(kept)) + 1)
    return [(line[part], above[part]) for part in parts if kept[part[0]] and len(part) > 1]
