"""Regions: countries, parts of countries and areas of the caller's own, each found by its name or its code.

Key types: `Region`, an area with a name and a code; `Regions`, several, with the lines they share. `pyntpot.atlas.countries`
gives those the package carries and `Regions.read` those of a GeoJSON file, and both are used in the same way.

They draw nothing. Whose borders they are is the affair of the set they come from.

Invariants: these are frozen, so `only`, `named` and `moved` give new ones; every region of a set is made of parts of one
`SharedLines`, so a line between two of them is one line; a name finds one region or is refused.
"""

import dataclasses
import difflib
from collections.abc import Iterator, Mapping, Sequence
from dataclasses import dataclass
from functools import cached_property
from pathlib import Path
from typing import Self

import numpy as np

from pyntpot.atlas.country_names import PART_NAMES, told_apart
from pyntpot.atlas.shared_lines import NOTHING, SharedLines
from pyntpot.atlas.sphere import EARTH_KM, degrees, square_radians

#: How like a name one has to be to be offered in its place.
_LIKE = 0.6
#: The most names that are offered.
_OFFERED = 3


@dataclass(frozen=True, eq=False)
class Region:
    """An area with a name.

    Attributes:
        name: What is lettered on it.
        code: What a table calls it: a country's three letters, or whatever a file has; may be empty.
        parts: The parts of the set's lines that it is made of.
        lines: The lines it shares with the rest of its set.
        also: Other names and codes it is found by.
        within: What it lies in: a country's continent and its part of that, or the country of a part.
        middle: The longitude and latitude that its name goes at.
    """

    name: str
    code: str
    parts: tuple[int, ...]
    lines: SharedLines
    also: tuple[str, ...] = ()
    within: tuple[str, ...] = ()
    middle: tuple[float, float] = (0.0, 0.0)

    @cached_property
    def rings(self) -> list[np.ndarray]:
        """Its outlines and holes as vectors on the sphere, the inside on the left of each."""
        return self.lines.round(self.parts)

    @property
    def square_km(self) -> float:
        """How large it is, in square kilometres, water inside it and all."""
        return sum(square_radians(degrees(ring)) for ring in self.rings) * EARTH_KM**2

    @property
    def called(self) -> tuple[str, ...]:
        """Everything it is found by."""
        return tuple(each for each in (self.name, self.code, *self.also) if each)


@dataclass(frozen=True, eq=False)
class Regions:
    """Some regions of one set, in the set's order.

    Attributes:
        regions: Each region.
        lines: The lines they share, with each other and with what is not among them.
    """

    regions: tuple[Region, ...]
    lines: SharedLines

    @classmethod
    def read(cls, path: Path, *, name: str, code: str = "") -> Self:
        """The areas of a GeoJSON file: counties, states, a parish.

        Its longitudes and latitudes are in degrees, as the format says. It does not matter which way its outlines run, nor whether one
        that crosses 180 degrees is cut there. Two areas share a line where they have the same points along it; a file whose neighbours were
        simplified each by itself has two coasts there and no border.

        Args:
            path: The file: a `FeatureCollection` of `Polygon` and `MultiPolygon`.
            name: The property that has each area's name. Areas of one name and one code are one region.
            code: The property that has its code, if it has one.

        Raises:
            ValueError: When the file is not such a collection, or an area has no such property.
        """
        from pyntpot.atlas.geojson import read_areas  # noqa: PLC0415 - it makes the regions of this module

        return cls(*read_areas(path, name=name, code=code))

    def __len__(self) -> int:
        """How many there are."""
        return len(self.regions)

    def __iter__(self) -> Iterator[Region]:
        """Each in turn."""
        return iter(self.regions)

    def __contains__(self, name: object) -> bool:
        """Whether a region, or one of a name or a code, is among them."""
        if isinstance(name, Region):
            return name in self.regions
        return isinstance(name, str) and told_apart(name) in self._found

    def __getitem__(self, which: str | int) -> Region:
        """The region of a name or a code, or the one of a number.

        Raises:
            ValueError: When none is called that; the message has the nearest there is.
        """
        if not isinstance(which, str):
            return self.regions[which]
        at = self._found.get(told_apart(which))
        if at is None:
            raise ValueError(f"no region is called {which!r}{_nearest(which, self._names)}")
        return self.regions[at]

    @cached_property
    def _found(self) -> dict[str, int]:
        """The number of the region that each name and code finds, a name before another's other names."""
        found: dict[str, int] = {}
        for names in ("name", "code", "also"):
            for n, region in enumerate(self.regions):
                held = getattr(region, names)
                for each in (held,) if isinstance(held, str) else held:
                    if each:
                        found.setdefault(told_apart(each), n)
        return found

    @property
    def _names(self) -> dict[str, str]:
        """What each region is called, by everything it is found by."""
        return {found: self.regions[n].name for found, n in self._found.items()}

    def only(self, *which: str) -> Self:
        """Those of some names, codes or places they lie within, such as `only("Kenya", "South America")`.

        They keep the set's order, each once.

        Raises:
            ValueError: When a name finds nothing.
        """
        kept: set[int] = set()
        for name in which:
            inside = [n for n, r in enumerate(self.regions) if told_apart(name) in self._within(r)]
            itself = [self.regions.index(self[name])] if name in self or not inside else []
            kept.update(inside, itself)
        return dataclasses.replace(self, regions=tuple(self.regions[n] for n in sorted(kept)))

    @staticmethod
    def _within(region: Region) -> set[str]:
        """What a region lies in, as names are compared."""
        return {told_apart(each) for each in region.within}

    def named(self, names: Mapping[str, str]) -> Self:
        """The same regions with other names lettered, such as `named({"DEU": "Deutschland"})`.

        A region is still found by the name it had.

        Raises:
            ValueError: When a name or a code finds nothing.
        """
        new = {self.regions.index(self[which]): name for which, name in names.items()}
        return dataclasses.replace(
            self,
            regions=tuple(
                dataclasses.replace(r, name=new[n], also=(r.name, *r.also)) if n in new else r
                for n, r in enumerate(self.regions)
            ),
        )

    def moved(self, which: str, *, to: str) -> Self:
        """The same regions with a part, or a whole region, counted in another: `moved("Crimea", to="RUS")`.

        The line between the two is still a line of the set, and one that is disputed is still drawn as that.

        Args:
            which: A part's name, such as "Crimea" or "French Guiana", or a region.
            to: The region it goes to.

        Raises:
            ValueError: When either finds nothing.
        """
        goes = self._parts_of(which)
        target = self[to]
        moved = []
        for region in self.regions:
            parts = {*region.parts, *goes} if region is target else {*region.parts} - goes
            if parts:
                moved.append(dataclasses.replace(region, parts=tuple(sorted(parts))))
        return dataclasses.replace(self, regions=tuple(moved))

    def parted(self, *which: str) -> Self:
        """The same regions with some parts made regions of their own, and the countries they were in without them.

        For a table that has a row for French Guiana beside the one for France, by its name or its code.

        Raises:
            ValueError: When a name finds no part.
        """
        out = self
        for name in which:
            goes = out._parts_of(name)
            owner = next(region for region in out.regions if goes <= {*region.parts})
            if goes == {*owner.parts}:
                continue
            called = out.lines.names[min(goes)]
            code, *also = PART_NAMES.get(called, ("",))
            within = (owner.name, owner.code, *owner.within)
            part = Region(called, code, tuple(sorted(goes)), out.lines, tuple(also), within)
            rest = dataclasses.replace(owner, parts=tuple(sorted({*owner.parts} - goes)))
            kept = tuple(rest if region is owner else region for region in out.regions)
            out = dataclasses.replace(out, regions=(*kept, middled(part)))
        return out

    def has_part(self, name: str) -> bool:
        """Whether a part of one of them, and none of them, is called that."""
        return name not in self and told_apart(name) in self._part_names

    @cached_property
    def _part_names(self) -> dict[str, list[int]]:
        """The parts that each name or code of a part finds."""
        found: dict[str, list[int]] = {}
        for n in self.parts:
            name = self.lines.names[n]
            for each in dict.fromkeys(map(told_apart, (name, *PART_NAMES.get(name, ())))):
                found.setdefault(each, []).append(n)
        return found

    def _parts_of(self, which: str) -> frozenset[int]:
        """The parts of a name: a region's, or else those of the parts called that."""
        if which in self:
            return frozenset(self[which].parts)
        named = frozenset(self._part_names.get(told_apart(which), ()))
        if not named:
            also = {name: self.lines.names[parts[0]] for name, parts in self._part_names.items()}
            told = _nearest(which, {**also, **self._names})
            raise ValueError(f"no region or part is called {which!r}{told}")
        return named

    @property
    def parts(self) -> tuple[int, ...]:
        """Every part that one of them is made of, in order."""
        return tuple(sorted({part for region in self.regions for part in region.parts}))

    def rings(self) -> list[np.ndarray]:
        """The outlines and holes of all of them taken as one, as vectors, the inside on the left of each."""
        return self.lines.round(self.parts)

    def names_along(self, rings: Sequence[np.ndarray]) -> tuple[str, ...]:
        """What the parts are called that some of the outlines are of, in the outlines' order, each once.

        A piece of a part that has the name of its whole region is "part of" that: Borneo's of Malaysia is "part of Malaysia".
        """
        own = {region.name for region in self.regions}
        lines, ours = self.lines, self.parts
        near = np.flatnonzero(np.isin(lines.sides, ours).any(axis=1))
        begins = np.array([lines.bent[n][k] for n in near for k in (0, -1)])
        names: dict[str, None] = {}
        for ring in rings:
            line = near[int(np.argmin(np.abs(begins - ring[0]).max(axis=1))) // 2]
            part = next(int(side) for side in lines.sides[line] if side in ours)
            name = lines.names[part]
            names.setdefault(f"part of {name}" if name in own else name)
        return tuple(names)

    def coasts(self) -> list[np.ndarray]:
        """The lines where they end and no other region of the set begins, as vectors, each once."""
        sides = self.lines.sides
        ours = np.isin(sides, self.parts)
        return [self.lines.bent[n] for n in np.flatnonzero(ours.any(1) & (sides == NOTHING).any(1))]

    def borders(self) -> list[np.ndarray]:
        """The lines between two regions of the set, one of them or both among these, as vectors, each once."""
        return self._between(self._apart)

    def settled_borders(self) -> list[np.ndarray]:
        """Those of the borders that nobody disputes."""
        return self._between(self._apart & ~np.asarray(self.lines.disputed, bool))

    def disputed_lines(self) -> list[np.ndarray]:
        """The lines that are disputed, those too that run inside a region as it is counted here."""
        return self._between(np.asarray(self.lines.disputed, bool))

    @property
    def _apart(self) -> np.ndarray:
        """Which lines have two regions on their two sides."""
        left, right = self._owners[self.lines.sides].T
        return left != right

    def _between(self, kept: np.ndarray) -> list[np.ndarray]:
        """Those of some lines that have land on both sides, and one of these regions on one."""
        sides = self.lines.sides
        ours = np.isin(sides, self.parts).any(1) & (sides != NOTHING).all(1)
        return [self.lines.bent[n] for n in np.flatnonzero(ours & kept)]

    @cached_property
    def _owners(self) -> np.ndarray:
        """The number of the region that each part is in; one that is in none of these has a number of its own."""
        count = int(self.lines.sides.max(initial=0)) + 1
        owners = -1 - np.arange(count)
        for n, region in enumerate(self.regions):
            owners[np.array(region.parts)] = n
        return owners


def middled(region: Region) -> Region:
    """A region with the middle of its largest outline as the place for its name."""
    largest = max(region.rings, key=lambda ring: square_radians(degrees(ring)))
    place = degrees(largest.mean(axis=0)[None])[0]
    return dataclasses.replace(region, middle=(float(place[0]), float(place[1])))


def _nearest(name: str, names: Mapping[str, str]) -> str:
    """What to say of a name that finds nothing: those that have it in them, such as both Koreas, or the one most like it."""
    asked = told_apart(name)
    like = [each for each in names if asked and f" {asked} " in f" {each} "]
    like = like or difflib.get_close_matches(asked, names, n=1, cutoff=_LIKE)
    offered = list(dict.fromkeys(repr(names[each]) for each in like))[:_OFFERED]
    return f"; is it {' or '.join(offered)}?" if offered else ""
