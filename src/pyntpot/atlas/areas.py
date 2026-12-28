"""Which ground a caller means by the name of a country, a continent or several.

Key functions: `regions_in`, the countries of a name, which is what a table's rows are of; `land_in`, the ground of it, for what is painted;
`placing`, those whose place decides what a map of several shows; `rows_of`, a column of anything as a list, and `asked_names`, the same of what is
asked for by name.

It draws nothing and knows nothing of a page.

Invariants: a continent's countries are whole, so France's number is French Guiana's too; a continent's land has no hole in it where a country of
another has ground there, and none of its own on another.
"""

import dataclasses
from collections.abc import Mapping, Sequence
from typing import Any

import numpy as np

from pyntpot.atlas.carried import Disputed, countries
from pyntpot.atlas.country_names import told_apart
from pyntpot.atlas.regions import Region, Regions
from pyntpot.charts.columns import read_column

type Area = str | Region | Regions | Sequence[str]
"""A place on the Earth: a name, a region or several."""

#: The parts of a country that lie on another continent than it does, by the one that they lie on.
_LIES_ON = {
    "South America": ("French Guiana",),
    "North America": ("Guadeloupe", "Martinique", "Caribbean Netherlands"),
    "Africa": ("Réunion", "Mayotte"),
}
_CONTINENTS = ("Africa", "Asia", "Europe", "North America", "Oceania", "South America")
#: Islands and banks strewn over an ocean where nobody lives but a garrison: their place says nothing of the continent they are counted in.
_STREWN = ("UMI", "BJN", "SER")


def regions_in(which: Area | None, every: Regions, disputed: Disputed) -> Regions:
    """The regions of a name or of several, or as they were given.

    Args:
        which: The name or names; None is every country.
        every: The countries of the map.
        disputed: Which country counts the ground that two claim, there.

    Raises:
        ValueError: When a name finds nothing.
    """
    if isinstance(which, Regions):
        return which
    if isinstance(which, Region):
        return Regions((which,), which.lines)
    names = _names(which)
    return countries(*names, disputed=disputed) if names else every


def land_in(which: Area | None, every: Regions, disputed: Disputed) -> Regions:
    """The ground of a name or of several: of a continent what lies on it, whosever it is, and no piece twice.

    `regions_in` says what is asked for and what is refused.
    """
    names = () if isinstance(which, Regions | Region) else _names(which)
    asked = {told_apart(name) for name in names}
    continents = [name for name in _CONTINENTS if told_apart(name) in asked]
    if not continents:
        return regions_in(which, every, disputed)
    # Overseas parts stand by themselves here, and each goes to the continent that it lies on.
    lies_on = {part: name for name, parts in _LIES_ON.items() for part in parts}
    alone = every.parted(*(part for part in lies_on if every.has_part(part)))
    whole = [name for name in names if told_apart(name) not in map(told_apart, continents)]
    chosen = list(countries(*whole, disputed=disputed)) if whole else []
    for continent in continents:
        own = [region for region in alone.only(continent) if region.name not in lies_on]
        chosen += [*own, *(alone[part] for part in _LIES_ON.get(continent, ()) if part in alone)]
    kept: list[Region] = []
    seen: set[int] = set()
    for region in chosen:
        parts = tuple(part for part in region.parts if part not in seen)
        if parts:
            same = parts == region.parts
            kept.append(region if same else dataclasses.replace(region, parts=parts))
        seen.update(parts)
    return Regions(tuple(kept), every.lines)


def placing(which: Area, regions: Regions) -> list[Region]:
    """The regions whose place decides what a map of several shows, less those of a group that are only strewn islands.

    Args:
        which: What was asked for. An island that was asked for by its own name is one of them.
        regions: The regions of that.
    """
    named = set() if isinstance(which, Regions | Region) else set(map(told_apart, _names(which)))
    return [
        region
        for region in regions
        if region.code not in _STREWN or not named.isdisjoint(map(told_apart, region.called))
    ]


def rows_of(which: object) -> list[Any]:
    """A column of names, or of anything, as a list: one that is a list already, an array, or a dataframe's own column."""
    held = which if isinstance(which, Sequence) else np.atleast_1d(read_column(which)).tolist()
    return [*held]


def asked_names(part: str, which: object) -> list[Any]:
    """What is asked for by name, one or a column of them, as a list; a thing that is given itself is there as it is.

    Args:
        part: Whose names they are, for the message.
        which: A name, or several.

    Raises:
        ValueError: When one of several is missing, and the message has its number; or when it is a table of what each is called.
    """
    if isinstance(which, Mapping):
        raise ValueError(  # noqa: TRY004 - as every other thing wrong with what is asked for
            f"{part}: what is asked for is a name or several, and this is a mapping of {len(which)}: what names are "
            "lettered as goes in called="
        )
    names = [which] if isinstance(which, str) else rows_of(which)
    for row, name in enumerate(names):
        # A gap is None, masked or empty, and in a dataframe's column of names it is NaN.
        if name is None or name is np.ma.masked or name == "" or isinstance(name, float):
            raise ValueError(f"{part}: row {row} has no name")
    return names


def _names(which: str | Sequence[str] | None) -> tuple[str, ...]:
    """The names of an area, none where it is all there is."""
    if which is None:
        return ()
    return tuple(str(name) for name in asked_names("a place on the map", which))
