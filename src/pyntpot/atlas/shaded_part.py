"""Countries shaded by a number, in steps: what a choropleth is.

Key type: `Shaded`; `StepsKey` in `steps_key` is its key.

It works in full-size pixels and draws nothing. It chooses no steps: where one ends and the next begins is the caller's to say.

Invariants: a country is in the step its number falls in, and a number on the line between two is in the upper; one with no number is
hatched and never left bare or pale; every country in one step is one shape, so none is cut out of the country round it.
"""

from collections.abc import Sequence
from dataclasses import dataclass, replace
from functools import cached_property

import numpy as np
import numpy.typing as npt

from pyntpot.atlas.hatching import hatched
from pyntpot.atlas.lakes_on_page import LakesOnPage, lakes_on
from pyntpot.atlas.land_part import filled_with
from pyntpot.atlas.map_panel import Area, MapPanel
from pyntpot.atlas.page_cutting import on_page_shapes
from pyntpot.atlas.regions import Region, Regions
from pyntpot.atlas.step_colours import step_colours
from pyntpot.atlas.table_rows import amounts_of, on_the_map, refuse_unequal, regions_of, with_rows
from pyntpot.charts import Coloured, Drawn, Manner

#: What is no country, and is hatched only when the table has it.
_NO_COUNTRY = "ATA"


@dataclass(frozen=True, eq=False)
class Shaded:
    """Countries, or any regions, each in the colour of the step that its number is in.

    A colour spread over a country is read as so much for each part of it. So give a share, a rate or a density, and not a total,
    which looks large wherever the country is: totals are for `Discs` and `Dots`.

    A step is laid evenly in every manner: about as dark in one country as in another, and as in its sample in a `StepsKey`.

    Attributes:
        on: The map. It keeps areas, or is refused.
        which: Whose number each is: names or codes. A row may be for a part of a country, such as French Guiana, which is
            then shaded by its own number, and its country without it.
        values: The numbers. None or NaN is none, and the country is hatched, as one is that has no row.
        steps: Where one step ends and the next begins, rising: `(10, 50)` is under 10, 10 to 50, and 50 and over.
        colours: One colour, for a tint of it to a shade of it; or a colour for each step, one more than `steps` has, such as two
            that part at a middle; or None for the manner's first pot.
        among: What the table is about: a continent, some countries, or regions of the caller's own, whose names are then looked
            up. What is not among them is left bare. None is every country; Antarctica is hatched only when the table has it.
        lakes: Whether lakes that are about seven pixels across or more on this map are left bare: no one lives on them, and
            nothing is grown there. `Land` draws their shores.
        may_leave_out: Whether rows that are not on this map are left out, so that a table of the world may be put on
            a map of Europe. Otherwise they are refused.
        accept_unequal_areas: Whether to shade a map that draws some areas over a tenth larger than others.

    Raises:
        ValueError: When a name finds nothing, two rows are one country, a row is not on the map, the columns are not of one length,
            the steps do not rise, there is not one colour for each step, or the map's areas are not equal.
    """

    on: MapPanel
    which: Sequence[str] | npt.ArrayLike
    values: npt.ArrayLike | Sequence[float | None]
    steps: Sequence[float]
    colours: str | Sequence[str] | None = None
    among: Area | None = None
    lakes: bool = True
    may_leave_out: bool = False
    accept_unequal_areas: bool = False

    def __post_init__(self) -> None:
        """Refuse a table that the map cannot show, and a map that would not show it fairly."""
        steps = np.asarray(self.steps, np.float64)
        if not len(steps) or not np.isfinite(steps).all() or (np.diff(steps) <= 0).any():
            raise ValueError(
                f"Shaded: steps rise from one to the next, and there is one at least, got {list(self.steps)}"
            )
        if self.colours is not None and not isinstance(self.colours, str):
            wanted = len(steps) + 1
            if len(self.colours) != wanted:
                raise ValueError(
                    f"Shaded: {len(steps)} steps part {wanted} colours, and {len(self.colours)} are given"
                )
        numbered = [region for region in self._rows if region is not None]
        if not numbered:
            raise ValueError("Shaded: no row of the table that is on this map has a number")
        if not self.accept_unequal_areas:
            outlines = [ring for region in numbered for ring in self._outlines[id(region)]]
            refuse_unequal("Shaded", self.on, outlines, so=", or say accept_unequal_areas=True")

    @cached_property
    def _among(self) -> Regions:
        """What the table is about."""
        return with_rows(self.on.found(self.among), self.which)

    @cached_property
    def _outlines(self) -> dict[int, list[np.ndarray]]:
        """What the map has of each region that the table is about, by the region."""
        return {id(each): on_page_shapes(each.rings, self.on)[0] for each in self._among}

    @cached_property
    def _table(self) -> tuple[list[Region], np.ndarray, np.ndarray]:
        """The region of each row, its number, and whether it is on the map."""
        regions = regions_of("Shaded", self.which, self._among)
        values = amounts_of("Shaded", regions, self.values)
        shown = [bool(self._outlines[id(region)]) for region in regions]
        names = [region.name for region in regions]
        there = on_the_map("Shaded", names, shown, may_leave_out=self.may_leave_out)
        return regions, values, there

    @cached_property
    def _rows(self) -> list[Region | None]:
        """The region of each row that is on the map and has a number, None for the others."""
        regions, values, there = self._table
        kept = there & np.isfinite(values)
        return [region if each else None for region, each in zip(regions, kept, strict=True)]

    @cached_property
    def groups(self) -> tuple[Regions, ...]:
        """The regions in each step, the lowest step first."""
        _, values, _ = self._table
        step = np.searchsorted(np.asarray(self.steps, np.float64), values, side="right")
        return tuple(
            Regions(
                tuple(
                    r for r, at in zip(self._rows, step, strict=True) if r is not None and at == n
                ),
                self._among.lines,
            )
            for n in range(len(self.steps) + 1)
        )

    @cached_property
    def missing(self) -> Regions:
        """The regions on the map that have no number, whether the table has a gap there or no row."""
        numbered = {id(region) for region in self._rows if region is not None}
        named = {id(region) for region in self._table[0]}
        return Regions(
            tuple(
                region
                for region in self._among
                if self._outlines[id(region)]
                and id(region) not in numbered
                and (region.code != _NO_COUNTRY or id(region) in named)
            ),
            self._among.lines,
        )

    def tones(self, manner: Manner) -> list[tuple[str, float]]:
        """The colour of each step and how strong it is laid, the lowest first."""
        if self.colours is None or isinstance(self.colours, str):
            colour = manner.pots[0] if self.colours is None else self.colours
            return step_colours(colour, len(self.steps) + 1, manner.colouring)
        strength = step_colours(manner.pots[0], 1, manner.colouring)[0][1]
        return [(colour, strength) for colour in self.colours]

    def drawn(self, manner: Manner) -> Drawn:
        """Each step's countries as one shape, and lines over those that have no number."""
        lakes = lakes_on(self.on) if self.lakes else LakesOnPage()
        colours: list[Coloured] = []
        for group, (colour, strength) in zip(self.groups, self.tones(manner), strict=True):
            laid = filled_with(self.on, group.rings(), colour, strength=strength, lakes=lakes)
            colours += [replace(each, even=True) for each in laid]
        outlines, holes = on_page_shapes(self.missing.rings(), self.on)
        lines = [hatched([*outlines, *holes], [*lakes.water, *lakes.islands])] if outlines else []
        return Drawn(colours=colours, lines=lines)
