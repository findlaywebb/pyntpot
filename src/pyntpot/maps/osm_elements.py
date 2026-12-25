"""Sorting the elements of a features payload into the map's layers.

Key names: `sort_element`, which files one payload element under the layer it belongs
to; `Harvest`, the layers collected so far; `Scope`, what every element is read against;
`_geom` and `polygon_rings`, which project one element's points; `_soften`, the line
tidying the road, river and coast layers share; `LANDMARK_TAG_KEYS`, the tags a
landmark candidate carries forward.

A road and a stream are kept or dropped per road and per watercourse, not per way:
a named one is gathered by its name (or a road's number), and an unnamed way files its
two ends (`Harvest.road_ends`, `Harvest.stream_ends`) so the layer above can join it to
the way it carries on as. A watercourse's underground length is gathered by name so the
layer above can drop a buried one whole. A road's piece tagged as a bridge is marked `b`. It
does not read
the payload file, generalise the filled layers, or choose which landmarks the map
labels. Invariants: everything is cut to the clip box; elements are sorted in payload
order, so the order of every list is the payload's.
"""

from __future__ import annotations

import logging
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any, NamedTuple

from pyntpot.ink.chains import join_chains
from pyntpot.ink.polyline import Box, Point, clip_line, length, simplify, smooth
from pyntpot.maps.candidates.landmark_classes import OFFERED_CLASSES, classify
from pyntpot.maps.providers.overpass import MAJOR_ROADS
from pyntpot.maps.providers.payload import FeatureNode, FeatureRelation, FeatureWay
from pyntpot.maps.rings import Rings, clip_ring
from pyntpot.maps.svg_path import path_d

if TYPE_CHECKING:
    from pyntpot.maps.projection import Projection
    from pyntpot.maps.style_groups import BasemapStyle
    from pyntpot.maps.track_index import TrackIndex

log = logging.getLogger(__name__)

#: The tags a candidate carries forward, so the caller can see what a thing
#: is and `landmark_reach` can see how tall it stands.
LANDMARK_TAG_KEYS = (
    "tourism",
    "historic",
    "natural",
    "place",
    "man_made",
    "building",
    "amenity",
    "leisure",
    "bridge",
    "height",
    "building:levels",
    "artwork_type",
    "artist_name",
    "ele",
    "start_date",
    "memorial",
    "wikidata",
    "wikipedia",
    "heritage",
    "listed_status",
    "shop",
    "brand",
    "brand:wikidata",
)

#: Fewer points than this is not a line.
MIN_LINE_POINTS = 2

#: A ring needs more points than this to enclose anything.
RING_POINTS_OVER = 3

#: How far a landmark's distance from the track is measured, in metres.
DISTANCE_CAP_M = 3000.0

#: Metres within which two chains of one polygon's members are joined.
JOIN_TOL_M = 1.0

#: Decimal places of a metre a way's end is keyed at: the centimetre.
END_DIGITS = 2

#: A coastline is simplified at this share of the river tolerance.
COAST_EPS_SHARE = 0.6


#: A protected area is simplified this much coarser than a wood.
PARK_EPS_FACTOR = 1.6

#: One element of a features payload, and its tags.
Element = FeatureNode | FeatureWay | FeatureRelation
Tags = Mapping[str, str]


class Scope(NamedTuple):
    """What every element is read against."""

    proj: Projection
    clip: Box
    index: TrackIndex
    options: BasemapStyle
    derived: dict[str, Any]


@dataclass
class Harvest:
    """The layers collected so far, in payload order."""

    wood: list[list[Point]] = field(default_factory=list)
    wood_holes: list[list[Point]] = field(default_factory=list)
    park: list[list[Point]] = field(default_factory=list)
    lakes: list[list[Point]] = field(default_factory=list)
    lake_holes: list[list[Point]] = field(default_factory=list)
    sea_polys: list[list[Point]] = field(default_factory=list)
    # Every way of one road, and whether any of it earned the road a place.
    ways: dict[tuple[str, str], list[dict[str, Any]]] = field(default_factory=dict)
    road_keep: dict[tuple[str, str], bool] = field(default_factory=dict)
    # Each unnamed road's ends, by highway and point, so a way can be joined to
    # the way it carries on as.
    road_ends: dict[tuple[str, Point], list[tuple[str, str]]] = field(default_factory=dict)
    rivers: list[dict[str, Any]] = field(default_factory=list)
    # Whether any of each watercourse earned it a place, and each unnamed one's
    # ends, by waterway and point.
    stream_keep: dict[str, bool] = field(default_factory=dict)
    stream_ends: dict[tuple[str, Point], list[str]] = field(default_factory=dict)
    # Metres of each watercourse OSM tags as underground, against its whole run.
    under: dict[str, float] = field(default_factory=dict)
    overall: dict[str, float] = field(default_factory=dict)
    coast: list[dict[str, Any]] = field(default_factory=list)
    candidates: list[dict[str, Any]] = field(default_factory=list)
    counts: dict[str, int] = field(
        default_factory=lambda: {"road_dropped": 0, "stream_dropped": 0, "wood_relations": 0}
    )


def _line(points: tuple[tuple[float, float], ...], proj: Projection) -> list[Point]:
    """Project `(lat, lon)` points into metres."""
    return [proj(lat, lon) for lat, lon in points]


def _geom(entry: Element, proj: Projection) -> list[Point]:
    """A way's own line in metres. A node and a relation have none."""
    return _line(entry.points, proj) if isinstance(entry, FeatureWay) else []


def polygon_rings(entry: Element, proj: Projection) -> Rings:
    """Outer and inner rings of one way or relation, in metres. A node has none."""
    if isinstance(entry, FeatureWay):
        pts = _geom(entry, proj)
        return ([pts], []) if len(pts) > RING_POINTS_OVER else ([], [])
    outer, inner = [], []
    for member in entry.members if isinstance(entry, FeatureRelation) else ():
        pts = _line(member.points, proj)
        if len(pts) < MIN_LINE_POINTS:
            continue
        (inner if member.role == "inner" else outer).append(pts)
    return (
        [c for c in join_chains(outer, tol=JOIN_TOL_M) if len(c) > RING_POINTS_OVER],
        [c for c in join_chains(inner, tol=JOIN_TOL_M) if len(c) > RING_POINTS_OVER],
    )


def _soften(line: list[Point], eps: float, options: BasemapStyle) -> list[Point]:
    """Simplify a line, then round its corners off.

    A road drawn from OSM nodes is a survey; up to two Chaikin passes, when the
    options generalise, make it a line someone drew, like the rest of the map.
    """
    out = simplify(line, eps)
    if options.generalise and options.smooth_passes:
        # Chaikin quadruples the points, so the curve is simplified again at a
        # tolerance it cannot see: the line stays round and the layer stays small.
        out = simplify(smooth(out, passes=min(2, options.smooth_passes), closed=False), eps * 0.3)
    return out


def _inside(x: float, y: float, clip: Box) -> bool:
    """Whether a point lies in the clip box."""
    xmin, ymin, xmax, ymax = clip
    return xmin <= x <= xmax and ymin <= y <= ymax


def _name(tags: Tags, name_tags: tuple[str, ...]) -> str:
    """The first of the style's name tags the element carries and fills, else empty."""
    for key in name_tags:
        if tags.get(key, ""):
            return str(tags[key])
    return ""


def _candidate(name: str, tags: Tags, at: Point, index: TrackIndex) -> dict[str, Any]:
    """One landmark candidate at a point, with how far off the track it sits."""
    x, y = at
    return {
        "n": name,
        "cls": classify(tags),
        "x": round(x, 1),
        "y": round(y, 1),
        "d": round(index.distance(x, y, cap_m=DISTANCE_CAP_M)),
        "tags": {k: v for k, v in tags.items() if k in LANDMARK_TAG_KEYS},
    }


def _area_rings(entry: Element, eps: float, scope: Scope) -> Rings:
    """Outer and inner rings of an area, cut to the box and simplified."""
    outer, inner = polygon_rings(entry, scope.proj)
    cut = [clip_ring(r, scope.clip) for r in outer]
    holes = [clip_ring(r, scope.clip) for r in inner]
    return (
        [simplify(r, eps) for r in cut if len(r) > RING_POINTS_OVER],
        [simplify(r, eps) for r in holes if len(r) > RING_POINTS_OVER],
    )


def _ends(entry: Element, kind: str, proj: Projection) -> list[tuple[str, Point]]:
    """A way's two ends as it was mapped, before any clip, filed under its kind.

    Two ways OSM joins share the node at the join, so its projected point is the
    same float pair in both; rounding to the centimetre only steadies the key.
    """
    pts = _geom(entry, proj)
    if len(pts) < MIN_LINE_POINTS:
        return []
    return [(kind, (round(x, END_DIGITS), round(y, END_DIGITS))) for x, y in (pts[0], pts[-1])]


def _road(entry: Element, tags: Tags, scope: Scope, found: Harvest) -> None:
    """File the pieces of one way under its road, and decide whether the road is kept."""
    options = scope.options
    within = scope.derived["interaction_m"]
    run_m = scope.derived["interaction_run_m"]
    name = _name(tags, options.name_tags)
    highway = tags["highway"]
    major = highway in MAJOR_ROADS
    ref = str(tags.get("ref") or "")
    bridged = tags.get("bridge") not in (None, "", "no")
    # Kept or dropped per *road*, not per way. OSM cuts a street at
    # every junction, and answering the interaction test for each cut
    # alone would keep the block that crosses the route and drop the
    # next block along, so every side street would come off the route
    # as a stub and the map would read as a comb. A road the track ran
    # along or across is on the card for as long as the card holds it.
    # A way with neither a number nor a name has no name to be gathered by,
    # so it files its ends, and the layer above joins it to the way it carries
    # on as: an unnamed lane is cut wherever a tag changes, too.
    road = (ref or name or f"~{entry.id}", highway)
    if not (ref or name):
        for end in _ends(entry, highway, scope.proj):
            found.road_ends.setdefault(end, []).append(road)
    for piece in clip_line(_geom(entry, scope.proj), scope.clip):
        line = _soften(piece, scope.derived["road_eps_m"], options)
        if len(line) < MIN_LINE_POINTS:
            continue
        found.ways.setdefault(road, []).append(
            {
                "c": "major" if major else "minor",
                "n": name,
                # The road number, which is what a map calls a road:
                # "A66" says where the route went and "Lake Road"
                # says nothing at 26 m a pixel.
                "r": ref,
                "k": highway,
                "d": path_d(line),
                **({"b": True} if bridged else {}),
            }
        )
        if road not in found.road_keep:
            found.road_keep[road] = (
                (options.roads == "all" and highway in options.minor_road_classes)
                or major
                or name in options.pick_roads
            )
        if not found.road_keep[road] and options.roads == "key":
            found.road_keep[road] = scope.index.interacts(piece, within, run_m)


def _waterway(entry: Element, tags: Tags, scope: Scope, found: Harvest) -> None:
    """Collect the pieces of a river, always kept, or of a stream the options keep.

    Kept or dropped per *watercourse*, not per way, as a road is: a brook the
    track crossed is on the card for as long as the card holds it, rather than
    for the one way OSM cut it into that the track met, which stopped dead on
    the land a few pixels from the route. A named one is gathered by its name;
    an unnamed one files its ends, for the layer above to join it to the way it
    carries on as.
    """
    options = scope.options
    within = scope.derived["interaction_m"]
    run_m = scope.derived["interaction_run_m"]
    name = _name(tags, options.name_tags)
    waterway = tags["waterway"]
    buried = tags.get("tunnel") not in (None, "", "no")
    key = name or f"~{entry.id}"
    if not name:
        for end in _ends(entry, waterway, scope.proj):
            found.stream_ends.setdefault(end, []).append(key)
    for piece in clip_line(_geom(entry, scope.proj), scope.clip):
        if not found.stream_keep.get(key, False):
            found.stream_keep[key] = (
                options.rivers == "all"
                or waterway == "river"
                or (options.rivers == "key" and scope.index.interacts(piece, within, run_m))
            )
        line = _soften(piece, scope.derived["river_eps_m"], options)
        if len(line) < MIN_LINE_POINTS:
            continue
        # How much of this watercourse OSM says is underground, gathered
        # by name so the question is asked of the river and not of each
        # way. A river passing under one bridge is not a buried river.
        run = length(line)
        found.under[key] = found.under.get(key, 0.0) + (run if buried else 0.0)
        found.overall[key] = found.overall.get(key, 0.0) + run
        found.rivers.append(
            {
                "c": "river" if waterway == "river" else "stream",
                "n": name,
                "k": key,
                "d": path_d(line),
            }
        )


def _coastline(entry: Element, tags: Tags, scope: Scope, found: Harvest) -> None:
    """Collect the pieces of a coastline way."""
    eps = scope.derived["river_eps_m"] * COAST_EPS_SHARE
    for piece in clip_line(_geom(entry, scope.proj), scope.clip):
        line = _soften(piece, eps, scope.options)
        if len(line) >= MIN_LINE_POINTS:
            found.coast.append({"n": _name(tags, scope.options.name_tags), "d": path_d(line)})


def _area(entry: Element, tags: Tags, scope: Scope, found: Harvest) -> None:
    """Collect a wood, a protected area or a lake into its layer.

    A lake keeps its inner rings, so an island in the water stays dry land.
    """
    wood_eps = scope.derived["wood_eps_m"]
    if tags.get("landuse") == "forest" or tags.get("natural") == "wood":
        outer, inner = _area_rings(entry, wood_eps, scope)
        if isinstance(entry, FeatureRelation) and outer:
            found.counts["wood_relations"] += 1
        found.wood += outer
        found.wood_holes += inner
    elif tags.get("boundary") in ("national_park", "protected_area"):
        outer, _ = _area_rings(entry, wood_eps * PARK_EPS_FACTOR, scope)
        found.park += outer
    elif tags.get("natural") in ("water", "bay"):
        outer, inner = _area_rings(entry, scope.derived["river_eps_m"], scope)
        if tags.get("natural") == "bay":
            found.sea_polys += outer
        else:
            found.lakes += outer
            found.lake_holes += inner


def _area_landmark(entry: Element, tags: Tags, scope: Scope, found: Harvest) -> None:
    """Offer a named way or relation as a landmark, at the mean of its points.

    Any way whose tags put it in an offered class counts, and so does a relation: OSM holds a
    zoo as a multipolygon, and a multipolygon is a relation, so a card can
    offer the zoo as well as the statue that stands in it.
    """
    rings, _holes = polygon_rings(entry, scope.proj)
    pts = [p for ring in rings for p in ring] if rings else _geom(entry, scope.proj)
    if not pts:
        return
    cx = sum(p[0] for p in pts) / len(pts)
    cy = sum(p[1] for p in pts) / len(pts)
    if _inside(cx, cy, scope.clip):
        name = _name(tags, scope.options.name_tags)
        found.candidates.append(_candidate(name, tags, (cx, cy), scope.index))


def sort_element(entry: Element, scope: Scope, found: Harvest) -> None:
    """Sort one payload element into the layer it belongs to."""
    tags = entry.tags
    name = _name(tags, scope.options.name_tags)
    if isinstance(entry, FeatureNode):
        x, y = scope.proj(entry.lat, entry.lon)
        if _inside(x, y, scope.clip):
            found.candidates.append(_candidate(name, tags, (x, y), scope.index))
        return
    if tags.get("highway", ""):
        _road(entry, tags, scope, found)
    elif tags.get("waterway") in ("river", "stream"):
        _waterway(entry, tags, scope, found)
    elif tags.get("natural") == "coastline":
        _coastline(entry, tags, scope, found)
    else:
        _area(entry, tags, scope, found)
    if name and classify(tags) in OFFERED_CLASSES:
        _area_landmark(entry, tags, scope, found)
