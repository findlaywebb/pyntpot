"""A GeoJSON file of areas read into regions, and the lines between them found.

Key functions: `read_areas`; `lines_between`, the lines of any rings that part areas from each other.

It reads `Polygon` and `MultiPolygon` and no other shape, and holds a file to its own rule: longitude and latitude in degrees. It mends
what files differ in: which way an outline runs, and how one that crosses 180 degrees or holds a pole is written.

Invariants: a side that two areas have is one line with an area on either hand; a side along 180 degrees or at a pole, where
the format cuts a shape, is no line of any area.
"""

import json
from collections.abc import Mapping, Sequence
from itertools import pairwise
from pathlib import Path
from typing import Any

import numpy as np

from pyntpot.atlas.regions import Region, middled
from pyntpot.atlas.shared_lines import NOTHING, SharedLines
from pyntpot.atlas.sphere import on_earth, square_radians

#: How near two points are that are one, and how near a side is to 180 degrees or a pole, in degrees.
_SAME_DEG = 1e-6
#: The fewest points of a ring that has an inside.
_RING = 3


def read_areas(path: Path, *, name: str, code: str = "") -> tuple[tuple[Region, ...], SharedLines]:
    """The areas of a file as regions, and the lines they are made of.

    Args:
        path: The file.
        name: The property with an area's name.
        code: The property with its code, or empty.

    Raises:
        ValueError: When the file is not a collection of areas, or an area has not the property, has no outline or is not in degrees.
    """
    told = json.loads(path.read_text(encoding="utf-8-sig"))
    features = told.get("features") if isinstance(told, dict) else None
    if not features:
        raise ValueError(f"{path.name} is not a GeoJSON FeatureCollection with areas in it")
    order: dict[tuple[str, str], int] = {}
    rings: list[np.ndarray] = []
    owners: list[int] = []
    for n, feature in enumerate(features):
        properties = feature.get("properties") or {}
        called = _told(properties, name, path, n)
        coded = _told(properties, code, path, n) if code else ""
        part = order.setdefault((called, coded), len(order))
        for polygon in _polygons(feature.get("geometry") or {}, path, called):
            for k, ring in enumerate(polygon):
                if not len(ring):
                    continue
                try:
                    places = on_earth(np.asarray(ring, np.float64)[:, :2])
                except ValueError as exc:
                    raise ValueError(f"{path.name}: {called!r}: {exc}") from exc
                turned = _turned(places, hole=k > 0)
                if len(turned) >= _RING:
                    rings.append(turned)
                    owners.append(part)
    bare = [called for (called, _), part in order.items() if part not in owners]
    if bare:
        raise ValueError(
            f"{path.name}: {bare[0]!r} has no outline with an inside: leave it out of the file, or mend it"
        )
    lines = lines_between(rings, owners, tuple(called for called, _ in order))
    regions = [Region(called, coded, (n,), lines) for (called, coded), n in order.items()]
    return tuple(middled(region) for region in regions), lines


def _told(properties: Mapping[str, Any], key: str, path: Path, row: int) -> str:
    """A property of an area, or a refusal that names those it has."""
    if properties.get(key) in {None, ""}:
        held = ", ".join(map(repr, properties)) or "none"
        raise ValueError(f"{path.name}: area {row} has no property {key!r}; it has {held}")
    return str(properties[key])


def _polygons(geometry: Mapping[str, Any], path: Path, called: str) -> Sequence[Any]:
    """The polygons of an area, each an outline and its holes."""
    match geometry.get("type"):
        case "Polygon":
            return [geometry.get("coordinates") or []]
        case "MultiPolygon":
            return geometry.get("coordinates") or []
        case other:
            raise ValueError(
                f"{path.name}: {called!r} is a {other}, and a region is a Polygon or a MultiPolygon"
            )


def _turned(ring: np.ndarray, *, hole: bool) -> np.ndarray:
    """A ring without its last point again, run so that what it bounds is on its left."""
    if np.abs(ring[0] - ring[-1]).max() < _SAME_DEG:
        ring = ring[:-1]
    ring = ring[np.append(True, np.abs(np.diff(ring, axis=0)).max(axis=1) > 0)]
    if len(ring) < _RING:
        return ring
    after = np.roll(ring, -1, axis=0)
    jumps = (np.abs(after - ring)[:, 0] > 180) & ~_is_cut(ring, after)  # noqa: PLR2004 - half round
    if jumps.any():
        area = square_radians(ring)
        # Round a pole each way has an area, and the one that is meant is the smaller.
        left = 0 < area <= 2 * np.pi
    else:
        x, y = ring.T
        left = bool(np.dot(x, after[:, 1]) - np.dot(y, after[:, 0]) > 0)
    return ring if left != hole else ring[::-1]


def _is_cut(ring: np.ndarray, after: np.ndarray) -> np.ndarray:
    """Which sides run along 180 degrees or at a pole."""
    ends = np.stack([ring, after])
    at_180 = (np.abs(np.abs(ends[..., 0]) - 180) < _SAME_DEG).all(axis=0)
    at_180 &= np.sign(ring[:, 0]) == np.sign(after[:, 0])
    at_a_pole = (np.abs(np.abs(ends[..., 1]) - 90) < _SAME_DEG).all(axis=0)
    return at_180 | at_a_pole


def lines_between(
    rings: Sequence[np.ndarray], owners: Sequence[int], names: tuple[str, ...]
) -> SharedLines:
    """The rings of some parts as lines, a side that two have only once."""
    points = np.concatenate(rings)
    # A place is one whether it is called 180 or -180.
    fine = np.rint(points / _SAME_DEG).astype(np.int64)
    fine[:, 0] %= round(360 / _SAME_DEG)
    place = np.unique(fine, axis=0, return_inverse=True)[1].ravel()
    starts = np.cumsum([0, *map(len, rings)])
    onward = np.arange(len(points)) + 1
    onward[starts[1:] - 1] = starts[:-1]
    owner = np.repeat(np.asarray(owners), np.diff(starts))
    other = _across(place, place[onward], owner)
    cut = _is_cut(points, points[onward])
    lines, sides = [], []
    for first, last in pairwise(starts):
        for run in _runs(np.where(cut[first:last], -2, other[first:last])):
            facing, mine = int(other[first + run[0]]), int(owner[first])
            if cut[first + run[0]] or facing == mine or NOTHING < facing < mine:
                continue
            line = points[[*(first + run), onward[first + run[-1]]]]
            lines.append(_unwrapped(line))
            sides.append((mine, facing))
    return SharedLines(lines, np.array(sides).reshape(-1, 2), np.zeros(len(lines), bool), names)


def _across(start: np.ndarray, end: np.ndarray, owner: np.ndarray) -> np.ndarray:
    """The part on the far side of each side: the owner of the same side run the other way, or nothing."""
    count = int(max(start.max(), end.max())) + 1
    ours, theirs = start * count + end, end * count + start
    order = np.argsort(ours, kind="stable")
    at = np.minimum(np.searchsorted(ours, theirs, sorter=order), len(order) - 1)
    found = order[at]
    return np.where(ours[found] == theirs, owner[found], NOTHING)


def _runs(facing: np.ndarray) -> list[np.ndarray]:
    """The sides of a ring in stretches that face one thing, the first not begun in its middle."""
    changes = np.flatnonzero(facing != np.roll(facing, 1))
    count = len(facing)
    if not len(changes):
        return [np.arange(count)]
    ends = np.append(changes[1:], changes[0] + count)
    return [np.arange(a, b) % count for a, b in zip(changes, ends, strict=True)]


def _unwrapped(line: np.ndarray) -> np.ndarray:
    """A line whose longitudes go on past 180 where it crosses there."""
    return np.stack([np.unwrap(line[:, 0], period=360), line[:, 1]], axis=1)
