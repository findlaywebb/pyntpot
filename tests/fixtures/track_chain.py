"""Join OpenStreetMap ways into one line of points, and measure it: the geometry of `make_track`.

Key types: `Point`, a (lat, lon) pair; `Item`, one `--ways` item; `TrackError`, raised when
the ways cannot be fetched, joined or checked. `parse_items` reads the `--ways` text,
`chain_ref` joins a ref's ways end to end, `part` cuts a way between two of its nodes,
`assemble` puts the items' ways in order and `chain` joins them into one run of points;
`resample`, `length_km` and `distance_to_line` space and measure the line.

Ways are chained where an end of one lies within `JOIN_GAP_M` metres of the last end (a
shared end node is 0 m), reversing a way where needed; a bigger gap, or a way whose two
ends both join, fails. A ref's chain fails, naming way ids and never coordinates, on a
gap, where the ways fork and on a closed way.

It fetches nothing and writes nothing: `fixtures.track_ways` fetches the ways and
`fixtures.make_track` is the command line. It does not read the environment.
"""

import math
from collections.abc import Sequence
from itertools import pairwise
from typing import Any

#: Metres between the points of the written track.
STEP_M = 20.0

#: The widest gap, in metres, between the end of one way and the start of the next.
JOIN_GAP_M = 5.0

_EARTH_M = 6_371_000.0

Point = tuple[float, float]

#: One `--ways` item: a way id or a `ref`, then the optional FROM and TO node ids.
Item = tuple[int | str, int | None, int | None]


class TrackError(RuntimeError):
    """Raised when the ways cannot be fetched, joined or checked."""


def _metres(a: Point, b: Point) -> float:
    """Return the distance in metres between two (lat, lon) points."""
    p, q = math.radians(a[0]), math.radians(b[0])
    dlat, dlon = q - p, math.radians(b[1] - a[1])
    h = math.sin(dlat / 2) ** 2 + math.cos(p) * math.cos(q) * math.sin(dlon / 2) ** 2
    return 2 * _EARTH_M * math.asin(math.sqrt(h))


def _points(way: dict[str, Any]) -> list[Point]:
    """Return a way's geometry as (lat, lon) points."""
    return [(g["lat"], g["lon"]) for g in way["geometry"]]


def _orient(way: dict[str, Any], joined: list[Point], last_node: int | None) -> list[Point]:
    """Return a way's points oriented to continue from the end of `joined`.

    A shared end node decides; failing that, the end within `JOIN_GAP_M` metres does.
    """
    points, ids = _points(way), way["nodes"]
    if last_node is not None and (last_node in (ids[0], ids[-1])) and ids[0] != ids[-1]:
        return points if ids[0] == last_node else points[::-1]
    ahead, behind = _metres(joined[-1], points[0]), _metres(joined[-1], points[-1])
    if ahead <= JOIN_GAP_M and behind <= JOIN_GAP_M:
        raise TrackError(f"way {way['id']} joins at both ends: ambiguous")
    if min(ahead, behind) > JOIN_GAP_M:
        raise TrackError(f"way {way['id']} starts {min(ahead, behind):.1f} m from the last way")
    return points if ahead <= behind else points[::-1]


def _first_orientation(first: dict[str, Any], second: dict[str, Any]) -> list[Point]:
    """Return the first way's points oriented so its end meets the second way."""
    points, ids = _points(first), first["nodes"]
    other, other_ids = _points(second), second["nodes"]
    if ids[0] != ids[-1]:
        meets = [ids[-1] in (other_ids[0], other_ids[-1]), ids[0] in (other_ids[0], other_ids[-1])]
        if meets[0] != meets[1]:
            return points if meets[0] else points[::-1]
    ends = (other[0], other[-1])
    gaps = [min(_metres(p, e) for e in ends) for p in (points[-1], points[0])]
    if gaps[0] <= JOIN_GAP_M and gaps[1] <= JOIN_GAP_M:
        raise TrackError(f"way {first['id']} joins at both ends: ambiguous")
    if min(gaps) > JOIN_GAP_M:
        raise TrackError(f"way {first['id']} is {min(gaps):.1f} m from the next way")
    return points if gaps[0] <= gaps[1] else points[::-1]


def chain(ways: Sequence[dict[str, Any]]) -> list[Point]:
    """Join ways in order into one run of points, reversing a way where needed."""
    if len(ways) == 1:
        return _points(ways[0])
    joined = _first_orientation(ways[0], ways[1])
    last = ways[0]["nodes"][-1] if joined == _points(ways[0]) else ways[0]["nodes"][0]
    for way in ways[1:]:
        points = _orient(way, joined, last)
        forward = points == _points(way)
        last = way["nodes"][-1] if forward else way["nodes"][0]
        joined.extend(points[1:])
    return joined


def part(way: dict[str, Any], start: int | None, stop: int | None) -> dict[str, Any]:
    """Return a copy of a way cut to the stretch from node `start` to node `stop`.

    The stretch runs in the order of `start` then `stop`, so it may run against the way.
    With neither node the way is returned whole.
    """
    if start is None or stop is None:
        return way
    ids = way["nodes"]
    if start not in ids or stop not in ids:
        raise TrackError(f"way {way['id']} lacks node {start} or {stop}")
    a, b = ids.index(start), ids.index(stop)
    if a == b:
        raise TrackError(f"way {way['id']} cut from node {start} to itself")
    lo, hi = min(a, b), max(a, b) + 1
    geometry, nodes = way["geometry"][lo:hi], ids[lo:hi]
    if a > b:
        geometry, nodes = geometry[::-1], nodes[::-1]
    return {**way, "geometry": geometry, "nodes": nodes}


def parse_items(text: str) -> list[Item]:
    """Parse `ID,ID:FROM:TO,ref=REF,ref=REF:FROM:TO,...` into (way id or ref, from, to)."""
    items: list[Item] = []
    for item in text.split(","):
        way, *nodes = item.split(":")
        if len(nodes) not in (0, 2):
            raise TrackError(
                f"bad way item {item!r}: use ID, ID:FROM:TO, ref=REF or ref=REF:FROM:TO"
            )
        key: int | str = way[4:] if way.startswith("ref=") else int(way)
        cut = (int(nodes[0]), int(nodes[1])) if nodes else (None, None)
        items.append((key, *cut))
    return items


def _linked(a: dict[str, Any], b: dict[str, Any], i: int, j: int) -> bool:
    """Return whether end `i` of way `a` and end `j` of way `b` share a node or lie within the gap."""
    if a["nodes"][i] == b["nodes"][j]:
        return True
    return _metres(_points(a)[i], _points(b)[j]) <= JOIN_GAP_M


def chain_ref(ways: Sequence[dict[str, Any]], ref: str) -> dict[str, Any]:
    """Return one way running through all of a ref's ways, joined end to end.

    Ends join where they share a node or lie within `JOIN_GAP_M`. Raises `TrackError`,
    naming way ids, on a closed way, a fork (an end joining two or more ways) and a
    gap (ways left over that join nothing).
    """
    if not ways:
        raise TrackError(f"no highway ways with ref {ref} in the box")
    closed = [w["id"] for w in ways if w["nodes"][0] == w["nodes"][-1]]
    if closed:
        raise TrackError(f"ref {ref}: closed way {closed}: list the stretch's ids explicitly")
    ends = [(k, i) for k in range(len(ways)) for i in (0, -1)]
    joins: dict[tuple[int, int], list[tuple[int, int]]] = {
        (k, i): [(m, j) for m, j in ends if m != k and _linked(ways[k], ways[m], i, j)]
        for k, i in ends
    }
    forks = sorted({ways[k]["id"] for (k, _), found in joins.items() if len(found) > 1})
    if forks:
        raise TrackError(f"ref {ref}: fork at ways {forks}: list the stretch's ids explicitly")
    free = [end for end, found in joins.items() if not found]
    if len(ways) > 1 and len(free) != 2:
        raise TrackError(
            f"ref {ref}: gap over {JOIN_GAP_M:.0f} m among ways {sorted(w['id'] for w in ways)}"
        )
    k, i = free[0] if len(ways) > 1 else (0, 0)
    ordered, seen = [], set()
    while k not in seen:
        seen.add(k)
        points, ids = _points(ways[k]), list(ways[k]["nodes"])
        if i == -1:
            points, ids = points[::-1], ids[::-1]
        ordered.append((ways[k], points, ids))
        far = (k, -1 if i == 0 else 0)
        if not joins[far]:
            break
        k, i = joins[far][0]
    if len(seen) != len(ways):
        gap = sorted(w["id"] for n, w in enumerate(ways) if n not in seen)
        raise TrackError(f"ref {ref}: gap over {JOIN_GAP_M:.0f} m before ways {gap}")
    points, nodes = [], []
    for _, pts, ids in ordered:
        skip = 1 if nodes and nodes[-1] == ids[0] else 0
        points += pts[skip:]
        nodes += ids[skip:]
    geometry = [{"lat": lat, "lon": lon} for lat, lon in points]
    return {"id": f"ref {ref}", "version": 0, "nodes": nodes, "geometry": geometry, "tags": {}}


def assemble(
    items: Sequence[Item], found: dict[int, dict[str, Any]], refs: dict[str, list[dict[str, Any]]]
) -> list[dict[str, Any]]:
    """Return the items' ways in the order given, each cut to its FROM and TO nodes."""
    built = []
    for key, start, stop in items:
        way = chain_ref(refs[key], key) if isinstance(key, str) else found[key]
        built.append(part(way, start, stop))
    return built


def resample(points: Sequence[Point], step_m: float = STEP_M) -> list[Point]:
    """Return points every `step_m` along the line, ending on its last point."""
    out = [points[0]]
    carried = 0.0
    for a, b in pairwise(points):
        length = _metres(a, b)
        at = step_m - carried
        while at <= length:
            t = at / length
            out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
            at += step_m
        carried = length - (at - step_m)
    if _metres(out[-1], points[-1]) > 0.0:
        out.append(points[-1])
    return out


def length_km(points: Sequence[Point]) -> float:
    """Return the length of the line in kilometres."""
    return sum(_metres(a, b) for a, b in pairwise(points)) / 1000.0


def distance_to_line(node: Point, points: Sequence[Point]) -> float:
    """Return the shortest distance in metres from a node to the line."""
    scale = math.cos(math.radians(node[0]))

    def local(p: Point) -> Point:
        return (
            math.radians(p[1] - node[1]) * scale * _EARTH_M,
            math.radians(p[0] - node[0]) * _EARTH_M,
        )

    best = math.inf
    for a, b in pairwise(points):
        (ax, ay), (bx, by) = local(a), local(b)
        dx, dy = bx - ax, by - ay
        span = dx * dx + dy * dy
        t = 0.0 if span == 0 else max(0.0, min(1.0, -(ax * dx + ay * dy) / span))
        best = min(best, math.hypot(ax + t * dx, ay + t * dy))
    return best
