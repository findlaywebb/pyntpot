"""The land of a map: its coasts, the borders in it, and its colour.

Key type: `Land`.

It draws nothing and works in full-size pixels. It has no numbers: a map that shades countries by an amount puts the part
that does so beside this one, which then has no colour and gives it its lines.

Invariants: every line is drawn once, though two countries have it; no border is broken but a disputed one; what is drawn stops at the edge of the map, with no line along it.
"""

from collections.abc import Sequence
from dataclasses import dataclass, replace

import numpy as np

from pyntpot.atlas.lakes_on_page import LakesOnPage, lakes_on
from pyntpot.atlas.map_panel import Area, MapPanel
from pyntpot.atlas.page_cutting import on_page_lines, on_page_shapes
from pyntpot.atlas.regions import Region, Regions
from pyntpot.atlas.shared_lines import joined
from pyntpot.atlas.shores import edging
from pyntpot.atlas.standing import holds_points
from pyntpot.charts import Coloured, Drawn, Inked, Manner, PenName, Tone
from pyntpot.ink import Pen

#: A disputed border's dash and the gap after it, in pixels.
_BROKEN_PX = (7.0, 6.0)
#: The smallest island whose coast is drawn, across its longer side, in pixels; a smaller one is a dot of this size.
_LEAST_PX = 1.2

#: How many points of a region's outlines are felt for others from, when colours go round.
_FELT = 24


@dataclass(frozen=True, eq=False)
class Land:
    """Countries: their coasts, their borders, and a colour if one is given.

    Attributes:
        on: The map.
        colour: A `#rrggbb`, a pigment's name, or several to go round the countries, no two neighbours alike. Empty is no colour,
            for a map whose countries another part shades.
        of: Which land: a country, a continent, or several. None is all of it. A continent has all that lies on it: French Guiana is in South America, and
            not in Europe with France.
        strength: How strong the colour is beside the manner's own.
        coast: What the coasts are drawn with; None draws none.
        borders: What the borders are drawn with; None draws none.
        broken: Whether a disputed border is drawn broken. False draws it as any other, and leaves out a line that is
            inside a country as the map counts it, such as the one across the isthmus of Crimea.
        lakes: Whether lakes that are about seven pixels across or more on this map are left bare, with a shore drawn as a coast is. They are by default,
            so the lines that `drawn` gives have the shores of lakes among the coasts; `lakes=False` is for coasts and borders alone.
        edged_px: How wide a band the colour is laid in along the inside of each coast and of each border between two colours; 0 lays it over all
            of the land. The band is no wider for a small country, which is then all colour.
        coast_dash_px: The lengths of a dash of the coast and of the gap after it, as for one that no one has surveyed; `(1, 5)` is dots, and empty is
            a whole line.

    Raises:
        ValueError: When a name finds nothing, or `edged_px` is under 0.
    """

    on: MapPanel
    colour: str | Sequence[str] = ""
    of: Area | None = None
    strength: float = 1.0
    coast: PenName | Pen | None = "fine"
    borders: PenName | Pen | None = "hair"
    broken: bool = True
    lakes: bool = True
    edged_px: float = 0.0
    coast_dash_px: tuple[float, ...] = ()

    def __post_init__(self) -> None:
        """Refuse land that has no name here, and a band of no width."""
        self.on.land(self.of)
        if self.edged_px < 0:
            raise ValueError(f"Land: edged_px is {self.edged_px:g}, and is 0 or more")

    def drawn(self, manner: Manner) -> Drawn:
        """The colour, and the lines over it."""
        del manner  # Its pens are named, and it has no colour that this part takes unasked.
        regions = self.on.land(self.of)
        lakes = lakes_on(self.on) if self.lakes else LakesOnPage()
        lines = []
        if self.borders is not None:
            settled = regions.settled_borders() if self.broken else regions.borders()
            disputed = regions.disputed_lines() if self.broken else []
            for some, dash in ((settled, ()), (disputed, _BROKEN_PX)):
                placed = on_page_lines(some, self.on)
                lines.append(Inked(placed, self.borders, "free", gives_way=True, dash_px=dash))
        if self.coast is not None:
            coast = [
                line if np.ptp(line, axis=0).max() > _LEAST_PX else _dot(line)
                for line in on_page_lines(joined(regions.coasts()), self.on)
            ]
            land = None if self.of is None else on_page_shapes(regions.rings(), self.on)[0]
            shores = lakes.shores(land)
            lines.append(
                Inked(
                    [*coast, *shores],
                    self.coast,
                    "free",
                    gives_way=True,
                    dash_px=self.coast_dash_px,
                )
            )
        colours = self._colours(regions, lakes)
        return Drawn(colours=colours, lines=[each for each in lines if each.lines])

    def _colours(self, regions: Regions, lakes: LakesOnPage) -> list[Coloured]:
        """The land filled: with one colour as one shape, or country by country."""
        if isinstance(self.colour, str):
            colours, groups = [self.colour], [regions]
        else:
            colours, groups = self.colour, apart(regions, len(self.colour))
        return [
            each
            for colour, group in zip(colours, groups, strict=True)
            if colour
            for each in filled_with(
                self.on, group.rings(), colour, strength=self._strength(group), lakes=lakes
            )
        ]

    def _strength(self, regions: Regions) -> float | Tone:
        """How strong the colour is: the same all over, or in a band along their edge."""
        if not self.edged_px:
            return self.strength
        band = edging(self.on, *on_page_shapes(regions.rings(), self.on), self.edged_px)
        return replace(band, values=band.values * self.strength)


def _dot(line: np.ndarray) -> np.ndarray:
    """A dot of ink where an island is too small to have a coast."""
    x, y = (line.min(axis=0) + line.max(axis=0)) / 2
    r = _LEAST_PX / 2
    return np.array([(x - r, y), (x, y - r), (x + r, y), (x, y + r), (x - r, y)])


def filled_with(
    on: MapPanel,
    rings: Sequence[np.ndarray],
    colour: str,
    *,
    strength: float | Tone = 1.0,
    lakes: LakesOnPage | None = None,
) -> list[Coloured]:
    """What a map has of an area less its lakes, filled with a colour: none when there is none of it or no colour.

    A piece that lies in a hole of the area, as an island does in its lake, is in a set of its own, because a hole is cut out
    of every shape it is given with.
    """
    outlines, holes = on_page_shapes(rings, on) if colour else ([], [])
    if not outlines:
        return []
    inner = [
        n
        for n, ring in enumerate(outlines)
        if any(holds_points(hole, ring[:1])[0] for hole in holes)
    ]
    outer = [ring for n, ring in enumerate(outlines) if n not in inner]
    lakes = lakes or LakesOnPage()
    out = [Coloured(outer, colour, holes=[*holes, *lakes.water], strength=strength)]
    # An island in a lake is land of whichever country has the ground there.
    ours = [ring for ring in lakes.islands if _in(outer, holes, ring[0])]
    pieces = [*(outlines[n] for n in inner), *ours]
    if pieces:
        out.append(Coloured(pieces, colour, strength=strength))
    return out


def _in(outlines: Sequence[np.ndarray], holes: Sequence[np.ndarray], point: np.ndarray) -> bool:
    """Whether a point of the page is in an area with some outlines and holes."""
    there, bare = (
        any(holds_points(ring, point[None])[0] for ring in rings) for rings in (outlines, holes)
    )
    return there and not bare


def apart(regions: Regions, count: int) -> list[Regions]:
    """Regions in groups, so that no two that share a border are in one, as far as so many groups allow.

    The next to be placed is always the one with the fewest groups left to it, in the group with none of its neighbours whose
    nearest is the farthest off, so that two shores of a strait differ too.

    Args:
        regions: The regions.
        count: How many groups. Four are enough for every country of the Earth.
    """
    owner = {part: n for n, region in enumerate(regions) for part in region.parts}
    beside: dict[int, set[int]] = {n: set() for n in range(len(regions))}
    for left, right in regions.lines.sides.tolist():
        one, other = owner.get(left), owner.get(right)
        if one is not None and other is not None and one != other:
            beside[one].add(other)
            beside[other].add(one)
    near = _nearness(regions)
    groups: list[list[int]] = [[] for _ in range(count)]
    left = set(beside)
    while left:
        shut = {n: sum(not beside[n].isdisjoint(group) for group in groups) for n in left}
        n = max(left, key=lambda n: (shut[n], len(beside[n]), -n))
        left.discard(n)
        fit = [
            (len(beside[n].intersection(group)), near[n, group].max(initial=-1), len(group))
            for group in groups
        ]
        groups[fit.index(min(fit))].append(n)
    every: tuple[Region, ...] = regions.regions
    return [Regions(tuple(every[n] for n in sorted(group)), regions.lines) for group in groups]


def _nearness(regions: Regions) -> np.ndarray:
    """How near each region is to each other, `(n, n)`: the cosine of the angle between the nearest of some points of their outlines."""
    outlines = [np.concatenate(region.rings) for region in regions]
    points = np.stack(
        [ring[np.linspace(0, len(ring) - 1, _FELT).astype(int)] for ring in outlines]
    ).astype(np.float32)
    every = points.reshape(-1, 3).T
    return np.stack(
        [
            np.einsum("ik,kj->ij", some, every).max(axis=0).reshape(-1, _FELT).max(axis=1)
            for some in points
        ]
    )
