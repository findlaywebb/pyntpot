"""The rivers and lakes that the package carries, by name, as lines and outlines in degrees.

Key functions: `rivers`, each a `RiverCourse` with its lines run from its source to its mouth; `lakes`, as regions, so that whatever
takes a country takes a lake.

They draw nothing: `Rivers` and `Lakes` put them on a map. The set has the larger ones only, some 415 rivers that have a name and 176 lakes,
from Natural Earth, in the public domain. It says how long a river is and not how much water it has.

Invariants: a river's lines run downstream, whichever way the survey drew them; an island in a lake is no part of it.
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from functools import cache

import numpy as np

from pyntpot.atlas.carried import held_set, lines_held
from pyntpot.atlas.geojson import lines_between
from pyntpot.atlas.regions import Region, Regions, middled, nearest
from pyntpot.atlas.sphere import EARTH_KM, vectors
from pyntpot.atlas.standing import holds_points
from pyntpot.atlas.water_names import (
    SHARED_RIVERS,
    lake_names,
    river_name,
    river_names_too,
    water_key,
)

#: What the set's degrees are whole numbers of.
_GRAIN = 1000
#: How near two lines of one name are that are one river, as the cosine of three degrees of the Earth.
_ONE_RIVER = float(np.cos(np.radians(3.0)))


@dataclass(frozen=True, eq=False)
class RiverCourse:
    """A river, or a branch of one that has a name of its own.

    Attributes:
        name: What it is called in English; empty for one the set has no name for.
        lines: Its lines, `(n, 2)` longitudes and latitudes each, every one run toward the sea and the one with the least river above it first.
            There is more than one where another river joins it, or where it parts round an island.
        above_km: How many kilometres of river there are above each point of each line: its own and those of every river of the set that
            has joined it by then; where a river parts, each arm has its share. It is no measure of how much water it carries, which rain and evaporation settle.
        also: The other names it is found by, that of its own country among them.
    """

    name: str
    lines: tuple[np.ndarray, ...]
    above_km: tuple[np.ndarray, ...]
    also: tuple[str, ...] = ()


def rivers(*which: str) -> list[RiverCourse]:
    """The rivers of the set, or those of some names.

    Args:
        which: Names, in English or in the river's own country: `"Danube"`, `"Donau"`, `"Rio Negro, Brazil"`. None is every river.

    Raises:
        ValueError: When a name finds nothing, and the message has the nearest there is; or when it is the name of several rivers, and the
            message has what to ask for.
    """
    if not which:
        return list(_rivers())
    return list(dict.fromkeys(one_river(name, rivers_called(name)) for name in which))


def rivers_called(name: str) -> list[RiverCourse]:
    """Every river that a name finds, several where the name alone does not tell them apart.

    Raises:
        ValueError: When it finds nothing.
    """
    every = _rivers()
    return [every[n] for n in _at(name, _called([(r.name, *r.also) for r in every]), "river")]


def one_river(name: str, found: Sequence[RiverCourse]) -> RiverCourse:
    """The one river that was found.

    Raises:
        ValueError: When there are several.
    """
    if len(found) > 1:
        asked = " or ".join(repr(river.also[0]) for river in found)
        raise ValueError(f"{len(found)} rivers are called {name!r}: ask for {asked}")
    return found[0]


def lakes(*which: str) -> Regions:
    """The lakes of the set, or those of some names, each a region: `Land(on, "cerulean", of=lakes("Lake Chad"), lakes=False)` paints one.

    Waters that open into one another, such as Lake Michigan and Lake Huron, share no line when both are asked for.

    Args:
        which: Names: `"Lake Victoria"`, `"Victoria"`, `"Titicaca"`. None is every lake once, a bay of one not again.

    Raises:
        ValueError: When a name finds nothing; the message has the nearest there is.
    """
    every, again = _lakes()
    if not which:
        kept = [n for n in range(len(every)) if n not in again]
    else:
        found = _called([region.called for region in every])
        kept = sorted({n for name in which for n in _at(name, found, "lake")})
    return Regions(tuple(every.regions[n] for n in kept), every.lines)


def _called(names: Sequence[Sequence[str]]) -> dict[str, dict[int, str]]:
    """Which of some rivers or lakes each name finds, and what the first of its own names is."""
    found: dict[str, dict[int, str]] = {}
    for n, own in enumerate(names):
        for name in own:
            if name:
                found.setdefault(water_key(name), {})[n] = own[0]
    return found


def _at(name: str, found: Mapping[str, Mapping[int, str]], kind: str) -> list[int]:
    """Which a name finds."""
    held = found.get(water_key(name))
    if held is None:
        names = {key: next(iter(each.values())) for key, each in found.items()}
        like = nearest(water_key(name), names)
        raise ValueError(
            f"no {kind} of the set, which has the larger ones only, is called {name!r}{like}"
        )
    return list(held)


@cache
def _rivers() -> tuple[RiverCourse, ...]:
    """Every river, the longest first."""
    held = held_set()
    every = lines_held("river")
    first = held["river_above"].astype(np.float64)
    above = [start + _along_km(line) for start, line in zip(first, every, strict=True)]
    named = [river_name(name) for name in held["river_name"].tolist()]
    own = held["river_local"].tolist()
    called: dict[str, list[int]] = {}
    for n, name in enumerate(held["river_called"]):
        called.setdefault(named[name], []).append(n)
    out = []
    # A line without a name is a river of its own.
    alone = [("", [n]) for n in called.pop("", [])]
    for name, mine in [*alone, *called.items()]:
        mine.sort(key=lambda n: -above[n][-1])
        apart = _by_place(mine, every, held["river_system"])
        where = SHARED_RIVERS.get(name, ("",) * len(apart))
        for place, group in zip(where, apart, strict=True):
            group.sort(key=lambda n: first[n])
            local = (own[held["river_known"][n]] for n in group)
            told = (f"{name}, {place}",) if place else ()
            names = dict.fromkeys((*told, *local, *river_names_too(name)))
            also = tuple(each for each in names if each not in {"", name})
            lines, sums = (tuple(some[n] for n in group) for some in (every, above))
            out.append(RiverCourse(name, lines, sums, also))
    return tuple(sorted(out, key=lambda river: -max(each[-1] for each in river.above_km)))


def _by_place(
    mine: Sequence[int], every: Sequence[np.ndarray], system: np.ndarray
) -> list[list[int]]:
    """Some lines of one name in the rivers they are of: those of one system are one river, and so are those near one another, as arms are."""
    groups: list[list[int]] = []
    for n in mine:
        points = vectors(every[n])
        near = [
            group
            for group in groups
            if system[n] in system[group]
            or max(float((points @ vectors(every[m]).T).max()) for m in group) > _ONE_RIVER
        ]
        groups = [group for group in groups if group not in near]
        groups.append([*(m for group in near for m in group), n])
    place = {n: k for k, n in enumerate(mine)}
    return sorted(groups, key=lambda group: min(place[n] for n in group))


def _along_km(line: np.ndarray) -> np.ndarray:
    """How far along a line each of its points is, in kilometres."""
    points = vectors(line)
    steps = np.linalg.norm(np.diff(points, axis=0), axis=1)
    return np.append(0.0, np.cumsum(steps)) * EARTH_KM


@cache
def _lakes() -> tuple[Regions, frozenset[int]]:
    """Every lake as a region, and the numbers of those that another has in it: the set has Georgian Bay alone and in Lake Huron."""
    names = held_set()["lake_name"].tolist()
    # Its rings run clockwise round the water, so each is turned about.
    rings = [line[-2::-1] for line in lines_held("lake")]
    waters = [n for n, ring in enumerate(rings) if _turn(ring) > 0]
    again = _again([rings[n] for n in waters])
    pairs = [(rings[n], k) for k, n in enumerate(waters)]
    for ring in (ring for n, ring in enumerate(rings) if n not in waters):
        # An island is cut out of the smallest lake it is in, and out of each bay that is there alone as well.
        inside = [k for k, n in enumerate(waters) if holds_points(rings[n], ring[:1])[0]]
        lake = sorted((k for k in inside if k not in again), key=lambda k: _turn(rings[waters[k]]))
        pairs += [(ring, k) for k in (*lake[:1], *(k for k in inside if k in again))]
    called = [lake_names(names[n]) for n in waters]
    lines = lines_between(*zip(*pairs, strict=True), tuple(own[0] for own in called))
    found = [middled(Region(own[0], "", (k,), lines, also=own[1:])) for k, own in enumerate(called)]
    return Regions(tuple(found), lines), again


def _again(waters: Sequence[np.ndarray]) -> frozenset[int]:
    """Which of some waters are a part of a larger one: most of their points are in it or are its own corners."""
    corners = [set(map(tuple, np.rint(ring * _GRAIN).tolist())) for ring in waters]
    size = [_turn(ring) for ring in waters]
    kept: list[int] = []
    for n in sorted(range(len(waters)), key=lambda n: -size[n]):
        ring = waters[n]
        if not any(
            2 * _within(ring, waters[m], corners[n] & corners[m]) >= len(ring)
            for m in kept
            if (ring.min(axis=0) >= waters[m].min(axis=0)).all()
            and (ring.max(axis=0) <= waters[m].max(axis=0)).all()
        ):
            kept.append(n)
    return frozenset(range(len(waters))).difference(kept)


def _within(line: np.ndarray, other: np.ndarray, shared: set[tuple[float, ...]]) -> int:
    """How many points of a line are corners of another or inside it."""
    on_it = np.array([tuple(p) in shared for p in np.rint(line * _GRAIN).tolist()])
    return int((on_it | holds_points(other, line)).sum())


def _turn(ring: np.ndarray) -> float:
    """How large a ring is in square degrees, under nought when it runs clockwise."""
    x, y = (ring - ring[0]).T
    return float(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1))) / 2
