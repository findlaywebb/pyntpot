"""The outlines that the package carries: every country, from Natural Earth, and what they are called.

Key functions: `countries`, whole countries by name, code or continent; `parts_of`, the pieces a country has in the set,
such as England and Wales or the North Island. Key type: `Disputed`, which country the ground counts in that two claim.

The set is Natural Earth's survey at 1 to 10 million, in the public domain, made smaller: a coast is within a thousandth
of its country's length, so Iceland is right to 600 metres and Canada to 3.5 kilometres. For anything finer, and for
borders of another year or another authority, read a file with `Regions.read`. It opens no connection.

Whose borders they are: Natural Earth draws who holds the ground. By default this set counts a few places otherwise. The
United Nations declared the change null or invalid for Crimea, which counts in Ukraine, Northern Cyprus in Cyprus, the Golan
Heights in Syria and East Jerusalem in Palestine; and it lists Western Sahara as a territory that does not govern itself,
which counts as one whole. That is a default and not a ruling, and `disputed` changes it.

Invariants: a country's code is its ISO 3166 code of three letters, or XKX for Kosovo; one that ISO has no code for has
Natural Earth's own.
"""

from collections.abc import Mapping
from functools import cache
from pathlib import Path
from typing import Literal

import numpy as np

from pyntpot.atlas.country_names import EITHER, NAMES, in_full, told_apart
from pyntpot.atlas.regions import Region, Regions
from pyntpot.atlas.shared_lines import NOTHING, SharedLines

_SET = Path(__file__).with_name("natural-earth.npz")
#: What `arc_kind` calls a side that is there only because the data was cut.
_CUT = 3
#: Scraps that the set has as countries and no table does, by the country that each belongs to or is let by.
_SCRAPS = {
    "KAB": "KAZ",
    "BRI": "BRA",
    "CLP": "FRA",
    "CSI": "AUS",
    "ATC": "AUS",
    "IOA": "AUS",
    "WSB": "GBR",
    "ESB": "GBR",
    "USG": "CUB",
}
#: The column of the set that says which country a part counts in: the one it was taken from, and the one that holds it.
_COUNTED = {"restored": "part_country", "held": "part_held"}
#: What the set puts for a continent where a place is on none.
_NO_CONTINENT = "Seven seas (open ocean)"
#: The continent of the islands that it says that of, by the part of one that it has them in: Mauritius and Seychelles are in
#: the African Union, and a table of Africa has them.
_ISLANDS_OF = {"Eastern Africa": "Africa", "Western Africa": "Africa", "Southern Asia": "Asia"}

type Disputed = Literal["restored", "held"] | Mapping[str, str]
"""Which country counts the ground that two claim: `"restored"`, the state that Crimea, Northern Cyprus, the Golan Heights and East
Jerusalem were taken from, with Western Sahara whole; `"held"`, whoever controls it; or places by name and the country of
each, over the first of those, such as `{"Crimea": "Russia", "Somaliland": "Somalia"}`."""


def countries(*which: str, disputed: Disputed = "restored") -> Regions:
    """The countries of the world, or some of them.

    Args:
        which: Names, codes of two or three letters, continents or parts of one, such as `"Kenya"`, `"ISL"`, `"South America"`
            or `"Western Africa"`. A part of a country, such as `"Wales"`, may be named as well. None is every country.
            "Micronesia" is the country of that name; the seven of that part of the Pacific are
            `countries(*(each.code for each in countries() if "Micronesia" in each.within))`.
        disputed: Which country counts the ground that two claim.

    Raises:
        ValueError: When a name finds nothing, and then the message has the nearest there is; or when `disputed` is a word that is
            not one of the two.
    """
    every = _view(disputed)
    if not which:
        return every
    parts = _parts(every)
    wanted = [name for name in which if name in every or any(_lies(r, name) for r in every)]
    others = [name for name in which if name not in wanted]
    found = every.only(*wanted) if wanted else Regions((), every.lines)
    if not others:
        return found
    pieces = tuple(parts[name] if name in parts else every[name] for name in others)
    return Regions((*found.regions, *pieces), every.lines)


def _lies(region: Region, name: str) -> bool:
    """Whether a region lies in a place of a name."""
    return any(told_apart(name) == told_apart(each) for each in region.within)


def parts_of(*which: str, disputed: Disputed = "restored") -> Regions:
    """The pieces that the set has of some countries, each a region of its own: `parts_of("GBR")` has Wales.

    Args:
        which: Countries, by name or code. None is every piece there is.
        disputed: Which country counts the ground that two claim.

    Raises:
        ValueError: When a name finds no country.
    """
    return _parts(countries(*which, disputed=disputed))


def _view(disputed: Disputed) -> Regions:
    """Every country, with the ground that two claim where a caller counts it."""
    if isinstance(disputed, str):
        if disputed not in _COUNTED:
            raise ValueError(f"disputed is 'restored', 'held' or places by name, got {disputed!r}")
        return _ready_view(disputed)
    regions = _ready_view("restored")
    for place, country in disputed.items():
        regions = regions.moved(place, to=country)
    return regions


@cache
def held_set() -> dict[str, np.ndarray]:
    """The set's arrays, for the modules that read them."""
    with np.load(_SET, allow_pickle=False) as held:
        return {name: held[name] for name in held.files}


def lines_held(kind: str) -> list[np.ndarray]:
    """Every line of a kind, `arc`, `lake` or `river`, in degrees."""
    held = held_set()
    steps = held[f"{kind}_high"].astype(np.int64) * 256 + held[f"{kind}_low"]
    starts = held[f"{kind}_start"]
    return [
        np.cumsum([first, *steps[starts[n] : starts[n + 1]]], axis=0) / float(held["scale"])
        for n, first in enumerate(held[f"{kind}_from"])
    ]


@cache
def _shared() -> SharedLines:
    """The lines of the set."""
    held = held_set()
    arcs = lines_held("arc")
    # A few borders came down to a single point where three meet.
    long_enough = np.array([len(arc) > 1 for arc in arcs])
    kept = np.flatnonzero((held["arc_kind"] != _CUT) & long_enough)
    # Its rings run clockwise, so what a ring bounds is on the right of a line that it runs along.
    sides = np.full((len(arcs), 2), NOTHING)
    part = np.repeat(held["ring_part"], np.diff(held["ring_start"]))
    run = held["ring_arcs"]
    sides[np.abs(run) - 1, (run > 0).astype(int)] = part
    names = tuple(in_full(str(name)) for name in held["part_name"])
    return SharedLines([arcs[n] for n in kept], sides[kept], held["arc_disputed"][kept], names)


@cache
def _ready_view(name: str) -> Regions:
    """Every country, with disputed ground counted in one of the two ready ways."""
    held, lines = held_set(), _shared()
    codes = held["country_code"].tolist()
    owner = np.array([codes.index(_SCRAPS.get(code, code)) for code in codes])[held[_COUNTED[name]]]
    regions = []
    for n, own in enumerate(codes):
        parts = tuple(np.flatnonzero(owner == n).tolist())
        if not parts:
            continue
        code = str(held["country_iso3"][n]) or own
        called, *others = NAMES.get(code, (str(held["country_name"][n]),))
        also = (
            *others,
            *(str(held[f"country_{key}"][n]) for key in ("name", "short", "iso2")),
            own,
        )
        continent, region = (str(held[f"country_{key}"][n]) for key in ("continent", "region"))
        if continent == _NO_CONTINENT:
            continent = _ISLANDS_OF.get(region, continent)
        lies = (continent, region)
        regions.append(
            Region(
                called,
                code,
                parts,
                lines,
                also=tuple(
                    dict.fromkeys(each for each in also if each not in {"", called, code, *EITHER})
                ),
                within=tuple(dict.fromkeys(each for each in lies if each != _NO_CONTINENT)),
                middle=tuple(held["country_label_at"][n].astype(float).tolist()),
            )
        )
    return Regions(tuple(regions), lines)


def _parts(regions: Regions) -> Regions:
    """The pieces of some countries, each a region."""
    lines = regions.lines
    return Regions(
        tuple(
            Region(lines.names[n], "", (n,), lines, within=(country.name, country.code))
            for country in regions
            for n in country.parts
        ),
        lines,
    )
