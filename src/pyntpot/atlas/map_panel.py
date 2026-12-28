"""The place of a map on its sheet: where a longitude and latitude falls, and what of a line or an area is on it.

Key type: `MapPanel`, a box with a projection in it. `MapPanel.of` makes a map of a country or a continent, `between` of a
stretch of degrees, `about` of what lies round a place, `world` of the whole Earth and `globe` of half of it as it is seen.

It draws nothing. A part of the atlas stands on it, as do a chart's `Note` and `Tallies`, which want a place; whatever else
`pyntpot.charts` draws stands on `page`, in pixels, with `lines` and `shapes` to turn degrees into them.

Invariants: longitude comes first and is in degrees; everything given back is in full-size pixels, y down, and lies on the
map; a line between two places runs the shortest way over the Earth and is bent as the map bends it; no line runs along
the edge of the map because an area was cut there.
"""

import logging
import math
from dataclasses import dataclass, field, replace
from functools import cached_property
from typing import Self

import numpy as np
import numpy.typing as npt

from pyntpot.atlas import fitting
from pyntpot.atlas.areas import Area, land_in, placing, regions_in
from pyntpot.atlas.carried import Disputed, countries
from pyntpot.atlas.page_cutting import on_page_lines, on_page_shapes
from pyntpot.atlas.projections import (
    Azimuthal,
    EqualEarth,
    Globe,
    GlobeProjection,
    Mercator,
    spread,
)
from pyntpot.atlas.regions import Regions
from pyntpot.atlas.sphere import (
    along_degrees,
    along_great_circles,
    degrees,
    on_earth,
    paired,
    square_radians,
    vectors,
)
from pyntpot.charts import Linear, Panel
from pyntpot.charts.clipping import shape_within
from pyntpot.ink import Box, Sheet, filled

logger = logging.getLogger(__name__)

#: The furthest apart that the points of a line between two places are, in degrees of the Earth.
_STEP_DEG = 1.0
#: The room left round what a map is of, as a share of it.
_ROOM = 0.04
#: How much of a place may be left out of a map of it before that is told, as a share of its area.
_TOLD = 0.1
#: How far past the edge a place is still on the map, in pixels.
_ON_PX = 0.5


@dataclass(frozen=True)
class MapPanel:
    """A box of the sheet with the Earth, or a part of it, laid flat in it.

    The carried outlines suit a country up to about 1,500 pixels from end to end. At 2,000 its small islands have corners, and at 4,000 its coast is
    straight pieces: read a finer file with `Regions.read`, and give it to `Land` as `of` and to `Sea` as `round`.

    Attributes:
        box: The left, top, right and bottom of the map, in full-size pixels.
        projection: How the Earth is laid flat.
        middle: What of the projection's plane is at the middle of the box.
        px_each: How many pixels the Earth's radius is there.
        left_out: What `of` had no room for because it lies far from the rest, by name.
        disputed: Which country counts the ground that two claim, on this map and for every part that stands on it.
    """

    box: Box
    projection: GlobeProjection
    middle: tuple[float, float]
    px_each: float
    left_out: tuple[str, ...] = ()
    disputed: Disputed = field(default="restored", hash=False)

    @classmethod
    def of(
        cls,
        box: Box,
        which: Area,
        *,
        projection: GlobeProjection | None = None,
        whole: bool = False,
        disputed: Disputed = "restored",
    ) -> Self:
        """A map of a country, a continent or several, as large as fits a box, and whatever is round it there.

        Pieces that lie far off are left out: from the largest piece, each is taken in that lies within 200 kilometres of one
        that is. So a map of France has Corsica and not Guiana, and one of the United States has not Alaska; `left_out` has
        their names. Of several countries none is left out, though a far piece of one may be: "Oceania" has New Zealand, and
        "Europe" all of Russia. Use `between` for less.

        Args:
            box: The room there is, in full-size pixels. The map fills it.
            which: A country, a continent, or several: names, codes or regions.
            projection: How to lay it flat; None chooses one that keeps areas and suits the place.
            whole: Whether to fit every piece, however far off.
            disputed: Which country counts the ground that two claim.

        Raises:
            ValueError: When a name finds nothing.
        """
        regions = regions_in(which, countries(disputed=disputed), disputed)
        rings = regions.rings()
        asked = [region.rings for region in placing(which, regions)] if len(regions) > 1 else []
        ours, apart = (rings, []) if whole else fitting.gathered(rings, asked)
        places = np.concatenate(ours)
        made = cls._fitted(box, places, projection, disputed, room=_ROOM)
        if not apart:
            return made
        missing = regions.names_along(apart)
        share = fitting.share_of(apart, rings)
        if share > _TOLD:
            logger.warning(
                "a map of %s leaves out %s, %d per cent of it; whole=True fits everything",
                ", ".join(region.name for region in regions.regions[:3]),
                ", ".join(missing),
                round(100 * share),
            )
        return replace(made, left_out=missing)

    @classmethod
    def between(
        cls,
        box: Box,
        *,
        lngs: tuple[float, float],
        lats: tuple[float, float],
        projection: GlobeProjection | None = None,
        disputed: Disputed = "restored",
    ) -> Self:
        """A map that has everything between two longitudes and two latitudes, and whatever else its box has room for.

        Args:
            box: The room there is, in full-size pixels. The map fills it.
            lngs: The west and the east, in degrees; `(170, 190)` is across 180 degrees.
            lats: The south and the north.
            projection: How to lay it flat; None chooses one that keeps areas and suits the place.
            disputed: Which country counts the ground that two claim.

        Raises:
            ValueError: When an edge is not to the east or the north of the other.
        """
        (west, east), (south, north) = lngs, lats
        if not (west < east <= west + 360 and -90 <= south < north <= 90):  # noqa: PLR2004 - the Earth
            raise ValueError(f"a map runs west to east and south to north, got {lngs} and {lats}")
        # A hair inside, so that the whole way round does not come back to its own beginning.
        west, east = west + 1e-7, east - 1e-7
        corners = [(west, south), (east, south), (east, north), (west, north), (west, south)]
        round_it = along_degrees(np.array(corners, np.float64), _STEP_DEG)
        places = vectors(round_it)
        laid = projection or fitting.suited(places, sum(lngs) / 2)
        return cls._fitted(box, places, laid, disputed, room=0.0)

    @classmethod
    def about(
        cls,
        box: Box,
        centre: tuple[float, float],
        reach_deg: float,
        *,
        projection: GlobeProjection | None = None,
        disputed: Disputed = "restored",
    ) -> Self:
        """A round map of what lies about a place: a pole, or half the Earth.

        Args:
            box: The room there is, in full-size pixels. The map is the largest circle in the middle of it.
            centre: The longitude and latitude of its middle.
            reach_deg: How far from there it goes, in degrees of the Earth, under 180.
            projection: How to lay it flat; None keeps areas.
            disputed: Which country counts the ground that two claim.
        """
        return cls._whole(box, projection or Azimuthal(centre, reach_deg), disputed)

    @classmethod
    def world(
        cls,
        box: Box,
        middle_lng: float = 0.0,
        *,
        projection: GlobeProjection | None = None,
        disputed: Disputed = "restored",
    ) -> Self:
        """A map of the whole Earth, as large as fits a box and in the middle of it.

        Args:
            box: The room there is, in full-size pixels. The map is a little over twice as wide as it is tall.
            middle_lng: The longitude down its middle. It is cut down the opposite one: at 11 that is the Bering Strait, and no
                country is in two.
            projection: How to lay it flat; None is `EqualEarth`, which keeps areas.
            disputed: Which country counts the ground that two claim.

        Raises:
            ValueError: When the projection is `Mercator`, which has no end to the north.
        """
        laid = projection or EqualEarth(middle_lng)
        if isinstance(laid, Mercator):
            raise ValueError(  # noqa: TRY004 - the type is right, and the place for it is not
                "Mercator has no place for a pole: use MapPanel.between, up to 75 or so"
            )
        return cls._whole(box, laid, disputed)

    @classmethod
    def globe(cls, box: Box, over: tuple[float, float], *, disputed: Disputed = "restored") -> Self:
        """The Earth as it is seen from far off, the largest circle in the middle of a box.

        It keeps neither areas nor angles, so it is a picture and no map to shade by an amount: `about` with a reach of 90 has the same half
        of the Earth with its areas right.

        Args:
            box: The room there is, in full-size pixels.
            over: The longitude and latitude it is seen from over.
            disputed: Which country counts the ground that two claim.
        """
        return cls._whole(box, Globe(over), disputed)

    @classmethod
    def _whole(cls, box: Box, projection: GlobeProjection, disputed: Disputed) -> Self:
        """All that a projection shows, in a box no larger than it."""
        edge = projection.edge
        flat = projection.plane(edge.border(0.0, edge.round))
        middle, px_each = fitting.placed(box, flat, room=0.0)
        w, h = np.ptp(flat, axis=0) * px_each / 2
        x, y = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
        own = (float(x - w), float(y - h), float(x + w), float(y + h))
        return cls(own, projection, middle, px_each, disputed=disputed)

    @classmethod
    def _fitted(
        cls,
        box: Box,
        places: np.ndarray,
        projection: GlobeProjection | None,
        disputed: Disputed,
        *,
        room: float,
    ) -> Self:
        """A map that has some places on it, as large as fits a box."""
        laid = projection or fitting.suited(places)
        kept = places[laid.edge.has(places)]
        if not len(kept):
            raise ValueError(f"no part of this place is on {laid}")
        flat = laid.plane(laid.edge.turned(kept))
        return cls(box, laid, *fitting.placed(box, flat, room=room), disputed=disputed)

    @cached_property
    def countries(self) -> Regions:
        """Every country, with the ground that two claim where this map counts it."""
        return countries(disputed=self.disputed)

    def found(self, which: Area | None) -> Regions:
        """The regions of a name or of several, as this map counts them, or as they were given; None is every country.

        Raises:
            ValueError: When a name finds nothing.
        """
        return regions_in(which, self.countries, self.disputed)

    def land(self, which: Area | None) -> Regions:
        """The ground of a place, for what is painted: a continent's has French Guiana or Réunion too, which `found` counts in France.

        Raises:
            ValueError: When a name finds nothing.
        """
        return land_in(which, self.countries, self.disputed)

    @property
    def page(self) -> Panel:
        """The map's box as a panel in full-size pixels, for the parts of `pyntpot.charts` that draw lines and areas.

        `charts.Lines(world.page, world.lines(route))` draws a route on a map of the world.
        """
        left, top, right, bottom = self.box
        return Panel(self.box, across=Linear(left, right), up=Linear(bottom, top))

    @cached_property
    def rim(self) -> np.ndarray:
        """The edge of the map itself: its box, a globe's circle or the oval of the Earth."""
        edge = self.projection.edge
        round_it = edge.border(0.0, edge.round)[:-1]
        return shape_within(self.pixels(round_it), self.box)

    def pixels(self, turned: np.ndarray) -> np.ndarray:
        """Where places fall that are turned as the projection's edge is, whether or not that is on the map."""
        return self._from_plane(self.projection.plane(turned))

    def _from_plane(self, flat: np.ndarray) -> np.ndarray:
        """Points of the projection's plane as pixels."""
        left, top, right, bottom = self.box
        x = (left + right) / 2 + (flat[:, 0] - self.middle[0]) * self.px_each
        y = (top + bottom) / 2 - (flat[:, 1] - self.middle[1]) * self.px_each
        return np.stack([x, y], axis=1)

    def at(self, lngs: npt.ArrayLike, lats: npt.ArrayLike) -> np.ndarray:
        """Where longitudes and latitudes fall: `(n, 2)` full-size pixels. One value is taken with each of the other's.

        Raises:
            ValueError: When one of them is not on the map, past its edge or on the far side of a globe; the message has its
                row, and `shows` tells which are.
        """
        places = paired(lngs, lats)
        there = self.shows(places)
        if not there.all():
            row = int(np.flatnonzero(~there)[0])
            lng, lat = places[row]
            raise ValueError(
                f"place {row} is at longitude {lng:g} and latitude {lat:g}, which is not on this map; "
                "MapPanel.shows tells which places are"
            )
        return self.pixels(self.projection.edge.turned(vectors(places)))

    def read(self, points: npt.ArrayLike) -> tuple[np.ndarray, np.ndarray]:
        """The longitudes and latitudes at some points of the sheet: what `at` undoes. Off the map they are NaN."""
        left, top, right, bottom = self.box
        given = np.asarray(points, np.float64).reshape(-1, 2)
        x = self.middle[0] + (given[:, 0] - (left + right) / 2) / self.px_each
        y = self.middle[1] - (given[:, 1] - (top + bottom) / 2) / self.px_each
        turned = self.projection.globe(np.stack([x, y], axis=1))
        lng, lat = degrees(self.projection.edge.unturned(turned)).T
        return lng, lat

    def shows(self, places: npt.ArrayLike) -> np.ndarray:
        """Which places, `(n, 2)` longitudes and latitudes, are on the map; what is no place on the Earth is refused."""
        points = vectors(places)
        px = self.pixels(self.projection.edge.turned(points))
        low, high = np.array(self.box[:2]) - _ON_PX, np.array(self.box[2:]) + _ON_PX
        return self.projection.edge.has(points) & ((px >= low) & (px <= high)).all(axis=1)

    def lines(self, places: npt.ArrayLike) -> list[np.ndarray]:
        """What the map has of a line through some places, each two joined the shortest way over the Earth.

        Args:
            places: `(n, 2)` longitudes and latitudes, in degrees.

        Returns:
            Its pieces in full-size pixels, `(n, 2)` each and in order: two for a flight over the edge of the map.

        Raises:
            ValueError: When two that follow one another are on opposite sides of the Earth, where every way is as short.
        """
        points = vectors(places)
        opposite = np.flatnonzero((points[:-1] * points[1:]).sum(axis=1) < -1 + 1e-9)
        if len(opposite):
            row = int(opposite[0])
            raise ValueError(
                f"places {row} and {row + 1} are on opposite sides of the Earth, and every way between them is as "
                "short: put a place between them"
            )
        return on_page_lines([along_great_circles(points, _STEP_DEG)], self)

    def shapes(self, ring: npt.ArrayLike) -> list[np.ndarray]:
        """What the map has of an area with one outline, its sides straight in degrees as GeoJSON's are.

        Args:
            ring: `(n, 2)` longitudes and latitudes, in degrees. The area is the smaller of the two that they part the Earth in.
        """
        given = on_earth(ring)
        round_it = np.concatenate([given, given[:1]])
        round_it[:, 0] = np.unwrap(round_it[:, 0], period=360)
        points = along_degrees(round_it, _STEP_DEG)[:-1]
        size = square_radians(points)
        turned = vectors(points if 0 < size <= 2 * math.pi else points[::-1])
        return on_page_shapes([turned], self)[0]

    def mask(self, which: Area, sheet: Sheet) -> np.ndarray:
        """Where a country or a continent is on a sheet, `(h, w)` in 0 to 1, for `pyntpot.ink`'s own washes and brushes.

        Args:
            which: A country, a continent, or several: names, codes or regions. A continent has all that lies on it, as in `Land`.
            sheet: The paper. Its `scale` is the proof's.
        """
        outlines, holes = on_page_shapes(self.land(which).rings(), self)
        shapes, bare = ([ring * sheet.scale for ring in rings] for rings in (outlines, holes))
        return filled(shapes, w=sheet.w, h=sheet.h, holes=bare)

    def area_scale(self, places: npt.ArrayLike) -> np.ndarray:
        """How large an area is drawn at some places beside one at the middle of the map, 1 all over where areas are kept.

        Args:
            places: `(n, 2)` longitudes and latitudes that the map shows.
        """
        middle = self.projection.globe(np.array([self.middle]))
        there = spread(self.projection, self.projection.edge.turned(vectors(places)))
        return there / spread(self.projection, middle) if np.isfinite(middle).all() else there
