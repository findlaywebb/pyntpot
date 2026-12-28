"""Names lettered over a map: of seas along their middle, of ranges along their crest, of countries where they are roomiest.

Key type: `Names`.

It draws nothing and works in full-size pixels. The names of cities are for `Cities`.

Invariants: no two names touch; a name keeps inside what it is the name of, spread along it, and is made smaller before it is left out; the name of a water is moved
along it to where it covers least land, and isn't lettered mostly over land; a name that has no
room is told of in the log. Names of water are in the manner's face for words, which is an italic in most, and names of land in its face for figures.
"""

import logging
import math
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field, replace
from functools import cache, cached_property

import numpy as np

from pyntpot.atlas.areas import asked_names
from pyntpot.atlas.carried import held_set
from pyntpot.atlas.country_names import told_apart
from pyntpot.atlas.lakes_on_page import LakesOnPage, lakes_on
from pyntpot.atlas.lettering_room import Shore, Taken, told, word_discs
from pyntpot.atlas.map_panel import Area, MapPanel
from pyntpot.atlas.name_setting import along_line, inside_area
from pyntpot.atlas.page_cutting import on_page_lines, on_page_shapes
from pyntpot.atlas.place_names import feature_name
from pyntpot.atlas.regions import Region, nearest
from pyntpot.atlas.sphere import along_great_circles, vectors
from pyntpot.atlas.standing import holds_points, square_px
from pyntpot.charts import ChartPart, Drawn, Manner
from pyntpot.letters import Setting

logger = logging.getLogger(__name__)

#: What the set calls the things that each word asks for.
_KINDS = {
    "continent": ("continent",),
    "ocean": ("ocean",),
    "sea": ("sea", "gulf", "bay", "strait", "channel", "sound"),
    "mountain": ("range/mtn",),
    "desert": ("desert",),
    "plateau": ("plateau",),
    "plain": ("plain", "lowland", "basin", "tundra", "valley", "delta", "wetlands"),
    "island": ("island", "island group"),
    "cape": ("pen/cape", "peninsula", "isthmus"),
    "region": ("geoarea", "coast", "foothills"),
}
_WATER = {*_KINDS["ocean"], *_KINDS["sea"], "lake", "river", "reef"}
_COUNTRIES = "country"
#: The rank a country's name goes by, beside those of the set.
_COUNTRY_RANK = 2
#: How much of a sea's name may be on land or close by it, how heavily each part of it that is there weighs, and how much worse a place is where any
#: is: a letter on Gotland is a small part of "Baltic Sea" and is seen at once.
_ASTRAY, _HEAVY, _TOUCHING = 0.4, 2.5, 0.12
#: What stands in water: its name is on it or in the sea beside it, and other land is to it what any land is to a sea.
_ISLES = set(_KINDS["island"])
_STEP_DEG = 1.0
#: Whole numbers to a degree in the line that the set has for each name.
_SPINE_WHOLE = 50.0


@dataclass(frozen=True)
class _Named:
    """Something with a name, and either the line it is lettered along or the outlines it is lettered in, with those of what is cut out of them and of its lakes.

    `known` is its own name where the caller has it lettered otherwise. A country that is an island too has both, and the line is for where the outlines have no room.
    """

    text: str
    rank: int
    large: float
    water: bool = False
    isle: bool = False
    line: np.ndarray | None = None
    outlines: Sequence[np.ndarray] = ()
    holes: Sequence[np.ndarray] = ()
    lakes: Sequence[np.ndarray] = ()
    known: str = ""


@dataclass(frozen=True, eq=False)
class Names:
    """Names of seas, ranges, deserts, islands and countries, each inside what it is the name of.

    `Names(africa, ("mountains", "deserts", "seas"))` letters each that is large enough on the map for its name. A caller's own
    numbers go in countries as `Names(world, "countries", called={"FRA": "68", "DEU": "84"}, within=("FRA", "DEU"))`.
    A country's name is level, and aslant where it has no room to be, as Norway's and Portugal's have none. One that is an island too, as Iceland is, is
    named as a country, and along the line of its islands where it has no room, as Seychelles is.

    Attributes:
        on: The map.
        which: Kinds, or names of the caller's choice, or both. The kinds are `"continents"`, `"countries"`, `"oceans"`, `"seas"`, `"mountains"`, `"deserts"`,
            `"plateaus"`, `"plains"`, `"islands"`, `"capes"` and `"regions"`, such as Siberia; seas have gulfs, bays and straits among them, and one of a kind is
            that kind too. A name that several places have, such as `"Cordillera Central"`, is lettered on each.
        within: The place they are in: only countries of it are named, and only features whose middle is on it. None is all of the map.
        called: What to letter instead of a name: another language's, shorter, or a number. It goes by the name, and for a country by its code as well.
        rank: The least important that is there of a kind, from 0, an ocean or a continent, to 4. It isn't read for countries.
        ink: The colour of the letters; `"label"` is the manner's black.
        clear_of: Parts of the same chart whose words these keep off.

    Raises:
        ValueError: When a name is of nothing in the set and of no country, or `called` has one that isn't among those asked for.
    """

    on: MapPanel
    which: str | Sequence[str]
    within: Area | None = None
    called: Mapping[str, str] = field(default_factory=dict)
    rank: int = 4
    ink: str = "label"
    clear_of: Sequence[ChartPart] = ()

    def __post_init__(self) -> None:
        """Refuse a name that finds nothing."""
        _ = self._asked

    @cached_property
    def _asked(self) -> tuple[list[_Named], list[_Named]]:
        """What is on the map of the names that were asked for, and of the kinds."""
        asked = asked_names("Names", self.which)
        unread = {told_apart(name): name for name in self.called}
        renamed = {told_apart(name): text for name, text in self.called.items()}
        by_kind: dict[int | str, _Named] = {}
        by_name: dict[int | str, _Named] = {}
        for each in asked:
            kind = _kind(each)
            for thing in self._found(each, kind):
                own = thing.text if isinstance(thing, _Named) else thing.name
                also = () if isinstance(thing, _Named) else (thing.code, *thing.also)
                keys = [key for key in map(told_apart, (own, *also)) if key in renamed]
                for key in keys:
                    unread.pop(key, None)
                placed = self._placed(thing)
                if placed is not None:
                    if keys:
                        placed = replace(placed, text=renamed[keys[0]], known=own)
                    # Asked for twice, as by its kind and by its name, or as an island and a country, a thing is lettered once.
                    which_one = own if told_apart(own) in self._own_names else id(thing)
                    those = by_kind if kind else by_name
                    those[which_one] = _both(those.get(which_one), placed)
        if unread:
            name = next(iter(unread.values()))
            raise ValueError(f"Names: called has {name!r}, which is not among the names asked for")
        of_a_kind = [thing for one, thing in by_kind.items() if one not in by_name]
        return list(by_name.values()), of_a_kind

    def _found(self, asked: str, kind: str) -> "list[_Named | Region]":
        """What a word asks for: all of a kind, or what has that name: features, and the country of it."""
        features = _features()
        if kind == _COUNTRIES:
            return list(self.on.found(self.within))
        if kind:
            return [f for k, f in features if k in _KINDS[kind] and f.rank <= self.rank]
        key = told_apart(asked)
        found: list[_Named | Region] = [f for _, f in features if told_apart(f.text) == key]
        if not found or key in self._own_names:
            found.append(self._region(asked))
        return found

    @cached_property
    def _own_names(self) -> frozenset[str]:
        """What the countries that may be named are called, without the other names that find them: Great Britain is an island."""
        every = self.on.countries if self.within is None else self.on.found(self.within)
        return frozenset(told_apart(region.name) for region in every)

    def _region(self, name: str) -> Region:
        """The country of a name.

        Raises:
            ValueError: When there is none.
        """
        every = self.on.countries if self.within is None else self.on.found(self.within)
        if name in every:
            return every[name]
        if self.on.countries.has_part(name):
            return self.on.found(name).regions[0]
        names = {told_apart(f.text): f.text for _, f in _features()}
        names |= {told_apart(region.name): region.name for region in every}
        kinds = ", ".join(_plural(kind) for kind in (*_KINDS, _COUNTRIES))
        raise ValueError(
            f"Names: nothing in the set is called {name!r}{nearest(name, names)}; the kinds are {kinds}"
        )

    def _placed(self, thing: "_Named | Region") -> _Named | None:
        """Something with its line or its outlines on the page, or None where none of it is there."""
        if isinstance(thing, Region):
            outlines, holes = on_page_shapes(thing.rings, self.on)
            if not outlines:
                return None
            large = max(map(square_px, outlines))
            lakes = self._lakes.water
            return _Named(
                thing.name, _COUNTRY_RANK, large, outlines=outlines, holes=holes, lakes=lakes
            )
        spine = vectors(np.asarray(thing.line, np.float64))
        lines = on_page_lines([along_great_circles(spine, _STEP_DEG)], self.on)
        if not lines:
            return None
        line = max(lines, key=_long)
        if self.within is not None and not self._on_land(line[len(line) // 2]):
            return None
        return replace(thing, line=line)

    @cached_property
    def _lakes(self) -> LakesOnPage:
        """The lakes that `Land` draws, which a country's name keeps off where it can."""
        return lakes_on(self.on)

    def _on_land(self, point: np.ndarray) -> bool:
        """Whether a point of the page is in the place that the names are kept to."""
        outlines, holes = on_page_shapes(self.on.land(self.within).rings(), self.on)
        inside = sum(int(holds_points(ring, point[None])[0]) for ring in (*outlines, *holes))
        return inside % 2 == 1

    def drawn(self, manner: Manner) -> Drawn:
        """The names that have room, those of the caller's choice first and then the most important."""
        # Another part may ask for them too, to keep off them, and they are told of once.
        if manner not in self._lettered:
            self._lettered[manner] = self._let(manner)
        return self._lettered[manner]

    @cached_property
    def _lettered(self) -> dict[Manner, Drawn]:
        """What is drawn in each manner that was asked for."""
        return {}

    def _let(self, manner: Manner) -> Drawn:
        """The names that have room in a manner; those that have none are told of."""
        taken = Taken(self.on)
        taken.take_words(self.clear_of, manner)
        shore = Shore(self.on)
        words: list[Setting] = []
        left_out: dict[int, list[str]] = {logging.WARNING: [], logging.INFO: []}
        for things in self._asked:
            for thing in sorted(things, key=lambda each: (each.rank, -each.large)):
                word = _best_word(thing, taken, shore, manner)
                if word is not None:
                    taken.take(word_discs(word, manner.faces.words))
                    words.append(replace(word, ink=self.ink))
                    continue
                # What the caller named or gave the words for is missed; of a kind, the small ones are bound to go.
                chosen = thing.known or things is self._asked[0]
                same = thing.known in {"", thing.text}
                known = thing.text if same else f"{thing.known} ({thing.text})"
                left_out[logging.WARNING if chosen else logging.INFO].append(known)
        for level, those in left_out.items():
            if those:
                msg = "Names: %d have no room on this map and are left out: %s"
                logger.log(level, msg, len(those), told(those))
        return Drawn(words=words)


@cache
def _features() -> tuple[tuple[str, _Named], ...]:
    """Everything of the set that has a name and a line along its middle, with its kind, the most important first."""
    held = held_set()
    spines = held["name_spine"] / _SPINE_WHOLE
    out: list[tuple[str, _Named]] = []
    for n, kind in enumerate(map(str, held["name_kind"])):
        text = feature_name(str(held["name_text"][n]))
        # The larger of a rank is first in the set, and the smaller is less.
        wet, isle = kind in _WATER, kind in _ISLES
        thing = _Named(text, int(held["name_rank"][n]), -n, wet, isle, spines[n])
        out.append((kind, thing))
    return tuple(out)


def _both(one: _Named | None, other: _Named) -> _Named:
    """Two things of one name as one: a country with the line of the island that it is."""
    if one is None:
        return other
    country, island = (one, other) if one.outlines else (other, one)
    return replace(country, line=country.line if island.line is None else island.line)


def _kind(asked: str) -> str:
    """The kind that a word asks for, in the singular or the plural, or empty when it is a name."""
    word = asked.strip().casefold()
    kinds = (*_KINDS, _COUNTRIES)
    return next((kind for kind in kinds if word in {kind, _plural(kind)}), "")


def _plural(kind: str) -> str:
    """The word for several of a kind."""
    return "countries" if kind == _COUNTRIES else f"{kind}s"


def _best_word(thing: _Named, taken: Taken, shore: Shore, manner: Manner) -> Setting | None:
    """A name where it has room and is least on the wrong side of the shore, or None when it has no room."""
    inside = inside_area(thing.text, thing.outlines, thing.holes, thing.lakes, manner)
    word = _best_of(inside, thing, taken, shore, manner) if thing.outlines else None
    if word is not None or thing.line is None:
        return word
    along = along_line(thing.text, thing.line, thing.rank, manner, water=thing.water)
    thing = replace(thing, isle=thing.isle or bool(thing.outlines))
    return _best_of(along, thing, taken, shore, manner)


def _best_of(
    tried: Iterable[tuple[float, Setting]],
    thing: _Named,
    taken: Taken,
    shore: Shore,
    manner: Manner,
) -> Setting | None:
    """The best of the places that a name may go, or None when it has room in none."""
    best: Setting | None = None
    least = math.inf
    own = shore.under(thing.line) if thing.isle and thing.line is not None else None
    for worse, word in tried:
        if worse >= least:
            break
        discs = word_discs(word, manner.faces.words)
        if not taken.has_room(discs):
            continue
        land = shore.share(discs)
        astray, across = land if thing.water else 1 - land, 0.0
        if own is not None:
            on_it = shore.share(discs, own)
            # Wholly on its own ground is as good as wholly at sea, and across the coast is worse than either.
            astray, across = max(land - on_it, 0.0), min(on_it, 1 - on_it)
        wet = thing.water or thing.isle
        if wet and astray > _ASTRAY:
            continue
        cost = worse + _HEAVY * (astray + across) + (_TOUCHING if wet and astray else 0.0)
        if cost < least:
            best, least = word, cost
    return best


def _long(line: np.ndarray) -> float:
    """How long a line is."""
    return float(np.hypot(*np.diff(line, axis=0).T).sum())
