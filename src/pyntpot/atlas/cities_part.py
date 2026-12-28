"""Cities on a map: a dot for each, a ring round it for a capital, and its name beside it where there is room.

Key type: `Cities`.

It draws nothing and works in full-size pixels. Which cities there are is for `cities`, and what is made of their numbers for `Discs`.

Invariants: no two names touch, and no name covers another city's dot; the more important city is served first, and one whose name has no
room is left out, dot and all, with a line in the log that says so.
"""

import logging
import math
from collections.abc import Sequence
from dataclasses import dataclass
from functools import cached_property

import numpy as np

from pyntpot.atlas.areas import asked_names
from pyntpot.atlas.carried import countries
from pyntpot.atlas.city_places import City, cities, cities_called, one_city
from pyntpot.atlas.lakes_on_page import lakes_on
from pyntpot.atlas.lettering_room import CLEAR_PX, MIDDLE, Taken, told, word_discs
from pyntpot.atlas.map_panel import Area, MapPanel
from pyntpot.atlas.page_cutting import on_page_lines, on_page_shapes
from pyntpot.atlas.sphere import on_earth
from pyntpot.atlas.standing import holds_points
from pyntpot.charts import ChartPart, Drawn, Inked, Manner
from pyntpot.letters import Align, Setting, measure_setting

logger = logging.getLogger(__name__)

#: How large a name is by the city's rank, in a figure's type size, and how wide its dot across.
_SIZES = (1.25, 1.15, 1.05, 0.95, 0.88)
_DOTS = (0.36, 0.33, 0.3, 0.26, 0.23)
#: How far out the ring round a capital's dot is, in dots.
_RING = 1.75
#: How far a name stands from the dot, in type sizes.
_AWAY = 0.28
#: Where a name may stand, the best first: across from the dot and down, each to the left, on or to the right, and above, level or below.
_PLACES = ((1, 0), (-1, 0), (1, -1), (1, 1), (-1, -1), (-1, 1), (0, -1), (0, 1))
#: How far to a side a name goes that stands above or below, beside one that is level, and how much worse each next place is.
_ASLANT, _WORSE = 0.55, 0.3
#: How much worse a place is where the name would cover the dot of a city that is still to come, which then has none.
_LOSES = 1.0
#: How far apart the coast is felt for under a name, in pixels.
_FELT_PX = 3.0


@dataclass(frozen=True, eq=False)
class Cities:
    """Cities, each a dot with its name.

    A name stands where it covers the least of the coast and of the lakes' shores: those of ports are mostly at sea. It goes to another side for the dot of a
    lesser city, which would otherwise be left out.

    Attributes:
        on: The map.
        which: Which cities: names, as `cities` takes them, or each a `City`, the caller's own among them. Of a name that several have, the one that is on
            the map is meant. None is every city of the set up to `rank`.
        within: The land they are in, such as `"Italy"`; None is all of the map. It isn't read for those that `which` names.
        rank: The least important that is there when `which` names none: 0 is 27 in all the world, 1 is 68, 2 is 186, 3 is 522 and 4 is 1,128.
            Past that are only small capitals and, to 8, towns of Britain and Ireland.
        clear_of: Parts of the same chart whose words these keep off, such as its `Names`.

    Raises:
        ValueError: When a name finds nothing, or nothing that is on the map, or several that are.
    """

    on: MapPanel
    which: str | Sequence[str | City] | None = None
    within: Area | None = None
    rank: int = 2
    clear_of: Sequence[ChartPart] = ()

    def __post_init__(self) -> None:
        """Refuse a city that would be left out without a word."""
        if self.rank < 0:
            raise ValueError(f"Cities: rank is 0 for the most important and more, got {self.rank}")
        _ = self.shown

    @cached_property
    def shown(self) -> tuple[City, ...]:
        """The cities that are on the map and asked for, the most important first. One whose name has no room there isn't drawn."""
        if self.which is not None:
            named = dict.fromkeys(self._one(each) for each in asked_names("Cities", self.which))
            return tuple(sorted(named, key=lambda city: (city.rank, -city.people)))
        ranked = [city for city in cities(disputed=self.on.disputed) if city.rank <= self.rank]
        there = self.on.shows([city.at for city in ranked])
        seen = [city for city, is_there in zip(ranked, there, strict=True) if is_there]
        return tuple(seen if self.within is None or not seen else self._inside(seen))

    def _one(self, asked: str | City) -> City:
        """The city that is on the map of those that a name finds.

        Raises:
            ValueError: When none is, or several.
        """
        if isinstance(asked, City):
            found = [asked]
            try:
                on_earth([np.nan if each is np.ma.masked else each for each in asked.at])
            except ValueError as exc:
                raise ValueError(f"Cities: {asked.name}: {exc}") from exc
        else:
            found = cities_called(asked, disputed=self.on.disputed)
        there = [city for city in found if self.on.shows([city.at])[0]]
        if not there:
            raise ValueError(
                f"Cities: {found[0].name} is not on this map; MapPanel.shows tells which places are"
            )
        return one_city(asked, there) if isinstance(asked, str) else there[0]

    def _inside(self, seen: Sequence[City]) -> list[City]:
        """Those of some cities that are in the land asked for: by their country where the set counts them, and by their place in other regions."""
        regions = self.on.land(self.within)
        every = countries(disputed=self.on.disputed)
        if regions.lines is every.lines:
            whole = {region.name for region in every if {*region.parts} <= {*regions.parts}}
            split = {region.name for region in every if {*region.parts} & {*regions.parts}} - whole
        else:
            whole, split = set(), {city.country for city in seen}
        outlines, holes = on_page_shapes(regions.rings(), self.on)
        points = self.on.at(*np.array([city.at for city in seen]).T)
        inside = np.zeros(len(seen), int)
        for ring in (*outlines, *holes):
            inside += holds_points(ring, points)
        return [
            city
            for city, count in zip(seen, inside, strict=True)
            if city.country in whole or (city.country in split and count % 2)
        ]

    def drawn(self, manner: Manner) -> Drawn:
        """The dots, the rings of the capitals and the names, of every city that has room."""
        taken = Taken(self.on)
        taken.take_words(self.clear_of, manner)
        coast = self._coast()
        dots: list[np.ndarray] = []
        words: list[Setting] = []
        left_out: list[str] = []
        named = self.which is not None
        points = self.on.at(*np.array([c.at for c in self.shown]).T) if self.shown else ()
        marks = [self._mark(city, at, manner) for city, at in zip(self.shown, points, strict=True)]
        dots_of = np.array([(*at, radius) for at, radius, _ in marks]).reshape(-1, 3)
        for n, (city, (at, radius, size)) in enumerate(zip(self.shown, marks, strict=True)):
            if not named and not taken.has_room(np.array([[*at, radius]])):
                left_out.append(city.name)
                continue
            # No name may lie on the dot of a city that is asked for by name; the dot of one that is there by its rank gives way if it must.
            around = (
                _Around(taken, coast, np.delete(dots_of, n, axis=0), math.inf)
                if named
                else _Around(taken, coast, dots_of[n + 1 :], _LOSES)
            )
            word = _best_word(city.name, (at, radius, size), around, manner)
            if word is None:
                left_out.append(city.name)
                continue
            words.append(word)
            taken.take(word_discs(word, manner.faces.words))
            taken.take(np.array([[*at, radius]]))
            dots += _dot(at, radius, ringed=city.capital)
        if left_out:
            level = logging.WARNING if named else logging.INFO
            msg = "Cities: %d have no room for their names and are left out: %s"
            logger.log(level, msg, len(left_out), told(left_out))
        return Drawn(lines=[Inked(dots, "fine", "exact", gives_way=False)], words=words)

    def _mark(self, city: City, at: np.ndarray, manner: Manner) -> tuple[np.ndarray, float, float]:
        """Where a city's dot is, how far its mark goes out from there, and how large its name is."""
        rank = min(city.rank, len(_SIZES) - 1)
        radius = _DOTS[rank] * manner.type_size() / 2
        return at, radius * (_RING if city.capital else 1), _SIZES[rank] * manner.type_size()

    def _coast(self) -> np.ndarray:
        """Points close together along every coast on the map and round every lake, `(n, 2)`."""
        lines = on_page_lines(self.on.countries.coasts(), self.on)
        lines += [np.concatenate([ring, ring[:1]]) for ring in lakes_on(self.on).water]
        return np.concatenate([_felt(line) for line in lines]) if lines else np.zeros((0, 2))


def _felt(line: np.ndarray) -> np.ndarray:
    """A line as points evenly apart."""
    run = np.concatenate([[0.0], np.cumsum(np.hypot(*np.diff(line, axis=0).T))])
    at = np.arange(0, max(run[-1], _FELT_PX), _FELT_PX)
    return np.stack([np.interp(at, run, line[:, axis]) for axis in (0, 1)], axis=1)


@dataclass(frozen=True, eq=False)
class _Around:
    """What a name has to keep off: what is taken already, points along the coast, and the dots of other cities, with how much worse it is to cover one."""

    taken: Taken
    coast: np.ndarray
    dots: np.ndarray
    loses: float

    def cost(self, discs: np.ndarray, wide: float) -> float:
        """How bad it is for a name to stand there: how much of the coast it covers, beside its length, and how many dots."""
        low, high = discs[:, :2].min(0) - discs[0, 2], discs[:, :2].max(0) + discs[0, 2]
        over = ((self.coast > low) & (self.coast < high)).all(axis=1).sum() * _FELT_PX / wide
        off = np.hypot(*(self.dots[:, None, :2] - discs[None, :, :2]).transpose(2, 0, 1))
        covered = (off < self.dots[:, 2:] + discs[None, :, 2] + CLEAR_PX).any(axis=1).sum()
        return float(over + (self.loses * covered if covered else 0))


def _best_word(
    name: str, mark: tuple[np.ndarray, float, float], around: _Around, manner: Manner
) -> Setting | None:
    """A name where it has room beside its mark, covers least of the coast and spares other cities; None when it has no room."""
    (x, y), radius, size = mark
    face = manner.faces.words
    wide, _ = measure_setting(Setting(name, size, anchor=(0, 0), face=face))
    aligned: dict[int, Align] = {1: "start", 0: "middle", -1: "end"}
    best, least = None, np.inf
    for place, (across, down) in enumerate(_PLACES):
        aside = (radius + _AWAY * size) * (_ASLANT if down else 1)
        foot = y + MIDDLE * size + down * (radius + _AWAY * size + 0.3 * size)
        anchor = (float(x + across * aside), float(foot))
        word = Setting(name, size, anchor=anchor, align=aligned[across], face=face)
        discs = word_discs(word, face)
        if not around.taken.has_room(discs):
            continue
        cost = around.cost(discs, wide) + _WORSE * place
        if cost < least:
            best, least = word, cost
    return best


def _dot(at: np.ndarray, radius: float, *, ringed: bool) -> list[np.ndarray]:
    """A dot as rings one inside another, and the ring round a capital's."""
    solid = radius / _RING if ringed else radius
    rings = np.arange(solid, 0, -1.0)
    return [_ring(at, each) for each in (*([radius] if ringed else []), *rings)]


def _ring(at: np.ndarray, radius: float) -> np.ndarray:
    """A circle, closed."""
    turn = np.linspace(0, 2 * np.pi, 33)
    return at + radius * np.stack([np.cos(turn), np.sin(turn)], axis=1)
