"""Land cover, wood and coast rings from the cached features payloads.

Key names: `cover_rings`, the land cover polygons by pigment class, clipped to the card
and simplified; `wood_rings`, the woods of the feature payload; `coastline_chains`, the
coast as surveyed, joined and never smoothed; `COVER_TAGS` and `COVER_ORDER`, the
tag-to-pigment table and the default painting order, which a theme's `cover.cover_order`
replaces; `cover_order_problems`, what is wrong with such an order; `PAINTED_AS`, the classes
washed in another class's pigment. The sea made from the coast is in `sea`.

It does not fetch payloads, project a track, or paint anything: it reads the files the
cache already holds and returns rings in card metres. Invariants: a missing payload
is an empty result, never an error; the coast keeps its own vertices and an open chain
ends on the card edge; an order with no problem names every class of `COVER_ORDER` once,
and a class later in it is painted over an earlier one, so a plate carries one class per
pixel.
"""

from __future__ import annotations

import logging
import math
from typing import TYPE_CHECKING

from pyntpot.ink.chains import join_chains
from pyntpot.ink.naming import did_you_mean
from pyntpot.ink.polyline import Box, Point, simplify
from pyntpot.maps.osm_elements import polygon_rings
from pyntpot.maps.providers.payload import FeaturePayload, FeatureWay
from pyntpot.maps.rings import clip_ring, cut_line

if TYPE_CHECKING:
    from collections.abc import Sequence

    from pyntpot.maps.cache import Cache
    from pyntpot.maps.projection import Projection

log = logging.getLogger(__name__)

#: A ring needs more points than this to be kept.
RING_POINTS_OVER = 3

#: Metres within which two coastline ways are joined into one chain.
JOIN_TOL_M = 2.0

#: Chains shorter than this are offshore rocks, in metres.
MIN_COAST_M = 300.0

#: OSM tag to pigment class. An element that matches on more than one key takes
#: the class of the last of `amenity`, `landuse`, `natural` and `leisure` that matches,
#: so a college's own garden or meadow keeps its green. Education land (schools,
#: colleges, universities) is `campus`: washed as `built`, but labelled below the greens,
#: so a quad or college meadow inside it keeps its own colour.
COVER_TAGS: tuple[tuple[str, str, str], ...] = (
    ("landuse", "farmland", "farmland"),
    ("landuse", "farmyard", "built"),
    ("landuse", "meadow", "meadow"),
    ("landuse", "grass", "meadow"),
    ("landuse", "village_green", "meadow"),
    ("landuse", "recreation_ground", "meadow"),
    ("leisure", "park", "meadow"),
    ("leisure", "garden", "meadow"),
    ("leisure", "pitch", "meadow"),
    ("leisure", "golf_course", "meadow"),
    ("natural", "grassland", "meadow"),
    ("landuse", "orchard", "orchard"),
    ("landuse", "vineyard", "orchard"),
    ("landuse", "allotments", "orchard"),
    ("natural", "scrub", "scrub"),
    ("leisure", "nature_reserve", "scrub"),
    ("natural", "heath", "heath"),
    ("natural", "moor", "heath"),
    ("natural", "beach", "sand"),
    ("natural", "sand", "sand"),
    ("natural", "shingle", "sand"),
    ("natural", "bare_rock", "rock"),
    ("natural", "scree", "rock"),
    ("natural", "cliff", "rock"),
    ("natural", "wetland", "wetland"),
    ("landuse", "residential", "built"),
    ("landuse", "commercial", "built"),
    ("landuse", "retail", "built"),
    ("landuse", "cemetery", "built"),
    ("landuse", "education", "campus"),
    ("amenity", "university", "campus"),
    ("amenity", "college", "campus"),
    ("landuse", "industrial", "works"),
    ("landuse", "quarry", "works"),
    ("landuse", "greenhouse_horticulture", "works"),
    ("landuse", "forest", "wood"),
    ("natural", "wood", "wood"),
)

#: The default painting order, low to high (`CoverStyle.cover_order`). A later class replaces an earlier one where they
#: overlap, so the plate carries one class per pixel and no two land pigments stack.
COVER_ORDER: tuple[str, ...] = (
    "campus",
    "farmland",
    "meadow",
    "orchard",
    "scrub",
    "heath",
    "sand",
    "rock",
    "wetland",
    "built",
    "works",
    "wood",
)

#: A class labelled at its own place in `COVER_ORDER` but washed as another, in that
#: class's pigment and as one wash with it. Education land is the town's ground, yet a
#: green inside it is painted over it, where a green inside the town is painted under.
PAINTED_AS: dict[str, str] = {"campus": "built"}


def cover_order_problems(order: Sequence[str]) -> tuple[str, ...]:
    """What is wrong with a painting order: it names every class of `COVER_ORDER` once.

    Args:
        order: The classes, low to high.

    Returns:
        One message for each entry that is no cover class or repeats one, in the order given,
        then one naming every class left out; empty when the order is whole.
    """
    found: list[str] = []
    seen: set[str] = set()
    for name in order:
        if name not in COVER_ORDER:
            found.append(f"{name!r} is not a cover class{did_you_mean(name, COVER_ORDER)}")
        elif name in seen:
            found.append(f"{name} is named twice")
        seen.add(name)
    if missing := [name for name in COVER_ORDER if name not in seen]:
        found.append(f"leaves out {', '.join(missing)}; it must name every cover class once")
    return tuple(dict.fromkeys(found))


def cover_rings(
    key: str, proj: Projection, clip: Box, eps: float, cache: Cache
) -> dict[str, list[list[Point]]]:
    """Land cover rings by pigment class, clipped to the card and simplified.

    Args:
        key: The track's cache key, naming the cache file.
        proj: The track's projection.
        clip: The card, in metres.
        eps: Simplification tolerance in metres.
        cache: Where the payload lives.

    Returns:
        Rings by class; empty when there is no land cover cached.
    """
    path = cache.landcover_path(key)
    out: dict[str, list[list[Point]]] = {}
    if not path.exists():
        return out
    lookup = {(key, value): cls for key, value, cls in COVER_TAGS}
    for entry in FeaturePayload.from_json(path.read_text()).elements:
        tags = entry.tags
        cls = None
        for tag_key in ("amenity", "landuse", "natural", "leisure"):
            if tag_key in tags:
                cls = lookup.get((tag_key, tags[tag_key]), cls)
        if cls is None:
            continue
        outer, _inner = polygon_rings(entry, proj)
        for ring in outer:
            cut = clip_ring(ring, clip)
            if len(cut) > RING_POINTS_OVER:
                out.setdefault(cls, []).append(simplify(cut, eps))
    return out


def wood_rings(
    key: str, proj: Projection, clip: Box, eps: float, cache: Cache
) -> list[list[Point]]:
    """Wood rings from the cached feature payload, clipped to the card and simplified."""
    path = cache.features_path(key)
    rings: list[list[Point]] = []
    if not path.exists():
        return rings
    for entry in FeaturePayload.from_json(path.read_text()).elements:
        tags = entry.tags
        if tags.get("landuse") != "forest" and tags.get("natural") != "wood":
            continue
        outer, _ = polygon_rings(entry, proj)
        for ring in outer:
            cut = clip_ring(ring, clip)
            if len(cut) > RING_POINTS_OVER:
                rings.append(simplify(cut, eps))
    return rings


def _chain_length(chain: list[Point]) -> float:
    """The length of a chain, vertex by vertex."""
    return sum(math.dist(chain[i], chain[i + 1]) for i in range(len(chain) - 1))


def coastline_chains(
    key: str,
    proj: Projection,
    clip: Box,
    cache: Cache,
    min_length_m: float = MIN_COAST_M,
) -> list[list[Point]]:
    """Coastline ways as surveyed: cut at the card edge, joined, and never smoothed.

    The coast is the one line on the map a reader would notice being wrong,
    so it keeps its own vertices. Offshore rocks come back as their own
    little rings and are ink specks at plate size, so only chains of real coast
    are kept. A way is cut where it crosses the card edge, not at its last vertex
    inside, so an open chain ends on the edge however far apart the survey's vertices
    are, and `sea.sea_from_coast` can close the land along the edge.
    """
    path = cache.features_path(key)
    if not path.exists():
        return []
    ways: list[list[Point]] = []
    for entry in FeaturePayload.from_json(path.read_text()).elements:
        if not isinstance(entry, FeatureWay) or entry.tags.get("natural") != "coastline":
            continue
        pts = [proj(lat, lon) for lat, lon in entry.points]
        ways += cut_line(pts, clip)
    joined = [c for c in join_chains(ways, tol=JOIN_TOL_M) if len(c) > RING_POINTS_OVER]
    return [c for c in joined if _chain_length(c) > min_length_m]
