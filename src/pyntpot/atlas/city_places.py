"""The cities that the package carries, by name, each at its longitude and latitude.

Key function: `cities`, each a `City`, the most important first.

It draws nothing: `Cities` puts them on a map, and `Discs` and `Flows` take the places. The set has the larger ones and the capitals, some 1,195
from Natural Earth, in the public domain, with more of the towns of Britain and Ireland than of other countries. Its numbers of people are of whole towns about the year 2005, to say which is the larger and not to
paint data from.

Invariants: a city is in the country that counts its ground, so it goes with that when `disputed` moves it.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from functools import cache

import numpy as np

from pyntpot.atlas.carried import Disputed, countries, held_set
from pyntpot.atlas.country_names import told_apart
from pyntpot.atlas.place_names import CITY_PLACES, city_names
from pyntpot.atlas.regions import Region, nearest


@dataclass(frozen=True)
class City:
    """A city.

    Attributes:
        name: What it is called in English, or in its own country where English has no other name for it.
        at: Its longitude and latitude, in degrees.
        country: The name of the country that counts its ground; empty in one of the caller's own that is in none.
        people: How many live in it, about the year 2005.
        capital: Whether a government sits there. Jerusalem, Taipei, Hargeisa and Pristina are among these, as Natural Earth has them.
        rank: How important it is, 0 for the 27 that a map of the world has and up to 8. Those past 4 are small capitals and towns of Britain and Ireland.
        also: The other names it is found by.
    """

    name: str
    at: tuple[float, float]
    country: str = ""
    people: int = 0
    capital: bool = False
    rank: int = 4
    also: tuple[str, ...] = ()


def cities(*which: str, disputed: Disputed = "restored") -> list[City]:
    """The cities of the set, or those of some names.

    Args:
        which: Names: `"Kyiv"`, or with the country, `"Hyderabad, Pakistan"` or `"Hyderabad, PAK"`. None is every city.
        disputed: Which country counts the ground that two claim, and so the cities on it.

    Raises:
        ValueError: When a name finds nothing, and the message has the nearest there is; or when it is the name of several, and the
            message has what to ask for.
    """
    every = countries(disputed=disputed)
    if not which:
        return _with_countries(range(len(_held())), every.regions)
    found = [cities_called(name, disputed=disputed) for name in which]
    return list(
        dict.fromkeys(one_city(name, some) for name, some in zip(which, found, strict=True))
    )


def cities_called(name: str, *, disputed: Disputed = "restored") -> list[City]:
    """Every city that a name finds, several where the name alone does not tell them apart.

    Raises:
        ValueError: When it finds nothing.
    """
    regions = countries(disputed=disputed).regions
    found = _called().get(told_apart(name))
    if found is not None:
        return _with_countries(found, regions)
    alone, _, place = name.rpartition(",")
    held = _with_countries(_called().get(told_apart(alone), ()), regions)
    codes = {region.name: (region.name, region.code, *region.also) for region in regions}
    there = [
        city
        for city in held
        if told_apart(place) in map(told_apart, (*codes[city.country], _within_country(city)))
    ]
    if there:
        return there
    if held:
        raise ValueError(f"no {alone} of the set is in {place.strip()!r}: ask for {_asked(held)}")
    names = {key: _held()[some[0]][0].name for key, some in _called().items()}
    raise ValueError(
        f"no city of the set, which has the larger ones only, is called {name!r}"
        f"{nearest(alone or name, names)}; one of your own is City(name, (longitude, latitude))"
    )


def one_city(name: str, found: Sequence[City]) -> City:
    """The one city that was found.

    Raises:
        ValueError: When there are several.
    """
    if len(found) > 1:
        raise ValueError(f"{len(found)} cities are called {name!r}: ask for {_asked(found)}")
    return found[0]


def _asked(found: Sequence[City]) -> str:
    """What to ask for, for each of some cities."""
    told = (f"{city.name}, {_within_country(city) or city.country}" for city in found)
    return " or ".join(map(repr, told))


def _within_country(city: City) -> str:
    """Where in its country a city is that has a namesake there, or empty."""
    places = CITY_PLACES.get(city.name, {})
    return places[min(places, key=lambda lng: abs(lng - city.at[0]))] if places else ""


@cache
def _held() -> tuple[tuple[City, int], ...]:
    """Every city of the set and the part of the map it is on, in the set's order, with no country."""
    held = held_set()
    columns = ("name", "at", "people", "capital", "rank", "part")
    out: list[tuple[City, int]] = []
    for name, at, people, capital, rank, part in zip(
        *(held[f"city_{key}"].tolist() for key in columns), strict=True
    ):
        called, *also = city_names(name)
        lng, lat = np.round(at, 4).tolist()
        city = City(called, (lng, lat), "", int(people), bool(capital), int(rank), tuple(also))
        out.append((city, int(part)))
    return tuple(out)


@cache
def _called() -> dict[str, list[int]]:
    """The cities that each name finds."""
    found: dict[str, list[int]] = {}
    for n, (city, _) in enumerate(_held()):
        for each in dict.fromkeys(map(told_apart, (city.name, *city.also))):
            found.setdefault(each, []).append(n)
    return found


def _with_countries(which: Sequence[int], regions: Sequence[Region]) -> list[City]:
    """Some cities, each with the country that counts its ground."""
    owner = {part: region.name for region in regions for part in region.parts}
    held = _held()
    return [
        City(c.name, c.at, owner[part], c.people, c.capital, c.rank, c.also)
        for c, part in (held[n] for n in which)
    ]
