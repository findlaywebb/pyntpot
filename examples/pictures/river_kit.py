"""Rivers for an engraved map: each wider the more of it lies upstream.

Key name: `rivers_on`, the lengths of river on a map and their widths.

The lines are Natural Earth's. They run either way, some to the source and some to the mouth, and one river is in many
lengths. So the way the water goes is found here: a system of joined lengths ends at the sea, or where it has none at its
lowest end, and every length of it runs toward there. A width says how far the water has come, not how much there is. It draws nothing.
"""

import dataclasses
import heapq
from collections import defaultdict
from itertools import pairwise
from pathlib import Path

import numpy as np

from pyntpot import atlas

#: How near two ends are that are one place, in degrees, and how high the mouth of a river is at the most, in metres.
_JOINS, _MOUTH_M = 0.12, 12.0
#: The length of water above a place, in kilometres, at which a river is as wide as it gets, and how its width grows with that.
_LONGEST, _GROWS = 6000.0, 0.8


@dataclasses.dataclass(frozen=True, eq=False)
class River:
    """One length of a river on a map, down the stream: its points, its width at each, and the kilometres of water above each."""

    line: np.ndarray
    wide: np.ndarray
    above: np.ndarray


def rivers_on(
    on: atlas.MapPanel,
    box: tuple[float, float, float, float],
    relief: atlas.Surface,
    *,
    least: float,
    most: float,
) -> list[River]:
    """The rivers in a box of west, south, east and north, from `least` wide at a source to `most` where 6,000 kilometres are above."""
    west, south, east, north = box
    inside = [w for w in _carried() if ((w > (west, south)) & (w < (east, north))).all()]
    ways = [
        part for n, way in enumerate(inside) for part in _split(way, inside[:n] + inside[n + 1 :])
    ]
    place, ends = _places(ways)
    runs = [_kilometres(way) for way in ways]
    far = _to_the_mouth(ends, [run[-1] for run in runs], relief.at(place))
    above = _above(ends, [run[-1] for run in runs], far)
    out = []
    for way, run, (first, last) in zip(ways, runs, ends, strict=True):
        down = far[first] >= far[last]
        along, water = (way, run) if down else (way[::-1], run[-1] - run[::-1])
        water = water + above[first if down else last]
        wide = least + (most - least) * np.clip(water / _LONGEST, 0, 1) ** _GROWS
        out.append(River(on.at(along[:, 0], along[:, 1]), wide, water))
    return out


def _carried() -> list[np.ndarray]:
    """Every length of river there is, as longitudes and latitudes: the one place that knows where they come from."""
    with np.load(Path(__file__).parent / "data" / "atlas" / "rivers-africa.npz") as held:
        return np.split(held["points"] / held["to_a_degree"], held["start"][1:-1])


def _kilometres(way: np.ndarray) -> np.ndarray:
    """How far along a line of longitudes and latitudes each point is."""
    step = np.diff(way, axis=0) * 111.2
    step[:, 0] *= np.cos(np.radians(way[:-1, 1]))
    return np.append(0.0, np.cumsum(np.hypot(*step.T)))


def _split(way: np.ndarray, others: list[np.ndarray]) -> list[np.ndarray]:
    """A line cut wherever another one ends on it, as a tributary does."""
    cuts = set()
    for end in (end for other in others for end in (other[0], other[-1])):
        off = np.hypot(*(way - end).T)
        n = int(off.argmin())
        if off[n] < _JOINS and min(np.hypot(*(way[k] - way[n])) for k in (0, -1)) > _JOINS:
            cuts.add(n)
    edges = [0, *sorted(cuts), len(way) - 1]
    return [way[a : b + 1] for a, b in pairwise(edges) if b > a]


def _places(ways: list[np.ndarray]) -> tuple[np.ndarray, list[tuple[int, int]]]:
    """The places that lines end at, near ones as one, and the two that each line joins."""
    found: list[np.ndarray] = []

    def number(end: np.ndarray) -> int:
        for n, place in enumerate(found):
            if np.hypot(*(place - end)) < _JOINS:
                return n
        found.append(end)
        return len(found) - 1

    ends = [(number(way[0]), number(way[-1])) for way in ways]
    return np.array(found), ends


def _to_the_mouth(
    ends: list[tuple[int, int]], long: list[float], height: np.ndarray
) -> dict[int, float]:
    """How far each place is from the mouth of its system by water, in kilometres."""
    roads = defaultdict(list)
    for (a, b), km in zip(ends, long, strict=True):
        roads[a].append((b, km))
        roads[b].append((a, km))
    far: dict[int, float] = {}
    for start in roads:
        if start in far:
            continue
        system, new = {start}, [start]
        while new:
            new = [b for a in new for b, _ in roads[a] if b not in system]
            system.update(new)
        tips = [n for n in system if len(roads[n]) == 1] or list(system)
        low = [n for n in tips if height[n] < _MOUTH_M] or [min(tips, key=lambda n: height[n])]
        queue = [(0.0, n) for n in low]
        while queue:
            km, n = heapq.heappop(queue)
            if n not in far:
                far[n] = km
                for b, more in roads[n]:
                    heapq.heappush(queue, (km + more, b))
    return far


def _above(
    ends: list[tuple[int, int]], long: list[float], far: dict[int, float]
) -> dict[int, float]:
    """The longest way down to each place, in kilometres."""
    into = defaultdict(list)
    for (a, b), km in zip(ends, long, strict=True):
        high, low = (a, b) if far[a] >= far[b] else (b, a)
        into[high].append((low, km))
    above = dict.fromkeys(far, 0.0)
    for high in sorted(far, key=lambda n: -far[n]):
        for low, km in into[high]:
            above[low] = max(above[low], above[high] + km)
    return above
