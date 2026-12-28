"""Cut polygons that touch into arcs, each line kept once, and simplify the arcs.

An arc runs between two places where three or more lines meet, or all the way round an island. A
border is one arc that both countries name, so they still share it when it has been simplified.
"""

from collections import defaultdict
from dataclasses import dataclass, field
from itertools import pairwise

import numpy as np
import shapely  # ty: ignore[import-not-found]

#: Degrees to whole numbers when points are compared: about a tenth of a metre.
KEY = 1_000_000
#: Longitude and latitude beyond which a line is the edge of the data and not a coast.
EAST_EDGE, SOUTH_EDGE = 179.9999, -89.9
#: How near, in degrees, a line has to lie to a doubtful border to be part of it.
SAME = 0.001
#: What a stretch of line is: a coast or a settled border, the edge of the data, or in dispute.
PLAIN, EDGE, DOUBTFUL = range(3)
#: Kilometres in a degree of latitude.
KM = 111.195
#: The fewest points of a closed ring, its first point repeated at the end.
RING = 4
#: The longest step that two bytes hold.
LONGEST = 32_767


@dataclass
class Net:
    """Arcs, and the rings that are made of them."""

    #: Each arc's points, longitude and latitude.
    arcs: list[np.ndarray] = field(default_factory=list)
    #: The parts on either side of each arc, one for a coast and two for a border.
    sides: list[set[int]] = field(default_factory=list)
    #: Whether an arc is plain, the edge of the data (the 180th meridian, the South Pole), or doubtful.
    label: list[int] = field(default_factory=list)
    #: Each ring as signed arc numbers from 1: a negative one runs backwards.
    rings: list[list[int]] = field(default_factory=list)
    #: The part each ring belongs to, and whether the ring is a hole in it.
    part: list[int] = field(default_factory=list)
    hole: list[bool] = field(default_factory=list)


def area(ring: np.ndarray) -> float:
    """The area inside a ring in square kilometres, positive where it runs anticlockwise."""
    x = ring[:, 0] * np.cos(np.radians(ring[:, 1].mean())) * KM
    y = ring[:, 1] * KM
    return float((x[:-1] * y[1:] - x[1:] * y[:-1]).sum() / 2)


def _labels(ring: np.ndarray, doubt: shapely.Geometry) -> np.ndarray:
    """What each step of a ring is, from one point to the next."""
    a, b = ring[:-1], ring[1:]
    meridian = (np.abs(a[:, 0]) > EAST_EDGE) & (np.abs(a[:, 0] - b[:, 0]) < 1 / KEY)
    edge = meridian | ((a[:, 1] < SOUTH_EDGE) & (b[:, 1] < SOUTH_EDGE))
    doubtful = shapely.dwithin(doubt, shapely.points((a + b) / 2), SAME)
    return np.where(edge, EDGE, np.where(doubtful, DOUBTFUL, PLAIN))


def _keys(ring: np.ndarray) -> list[tuple[int, int]]:
    """The points of a ring as pairs of whole numbers, which compare exactly."""
    return [(int(x), int(y)) for x, y in np.rint(ring * KEY)]


def _meetings(rings: list[list[tuple[int, int]]], labels: list[np.ndarray]) -> set[tuple[int, int]]:
    """The points where an arc has to end: where lines meet, or a line changes what it is."""
    near: dict[tuple[int, int], set[tuple[int, int]]] = defaultdict(set)
    ends: set[tuple[int, int]] = set()
    for keys, label in zip(rings, labels, strict=True):
        for i in range(len(keys) - 1):
            near[keys[i]].add(keys[i + 1])
            near[keys[i + 1]].add(keys[i])
            if label[i] != label[i - 1]:
                ends.add(keys[i])
    return ends | {k for k, others in near.items() if len(others) > 2}  # noqa: PLR2004 - a line has 2


def cut(polygons: list[tuple[int, np.ndarray, bool]], doubt: shapely.Geometry) -> Net:
    """Turn rings, each with its part and whether it is a hole, into arcs that are kept once.

    `doubt` is every border that is in dispute, as lines.
    """
    shapely.prepare(doubt)
    rings = [_keys(ring) for _, ring, _ in polygons]
    labels = [_labels(ring, doubt) for _, ring, _ in polygons]
    ends = _meetings(rings, labels)
    net, known = Net(), {}
    for (part, ring, hole), keys, label in zip(polygons, rings, labels, strict=True):
        at = [i for i, k in enumerate(keys[:-1]) if k in ends]
        first = at[0] if at else min(range(len(keys) - 1), key=lambda i: keys[i])
        order = [*range(first, len(keys) - 1), *range(first + 1)]
        turned = [keys[i] for i in order]
        stops = [i for i, k in enumerate(turned) if k in ends] if at else [0, len(turned) - 1]
        members = []
        for a, b in pairwise(stops):
            run = tuple(turned[a : b + 1])
            back = run[::-1]
            if run in known:
                number = known[run]
            elif back in known:
                number = -known[back]
            else:
                net.arcs.append(ring[order[a : b + 1]])
                net.sides.append(set())
                net.label.append(int(label[order[a]]))
                number = known[run] = len(net.arcs)
            net.sides[abs(number) - 1].add(part)
            members.append(number)
        net.rings.append(members)
        net.part.append(part)
        net.hole.append(hole)
    return net


def simpler(line: np.ndarray, near: float | np.ndarray) -> np.ndarray:
    """A line without the points that lie nearer than `near` kilometres to it (Douglas and Peucker).

    `near` is one distance, or one for each point where some stretches need more care. The ends stay where they are. A closed line is cut in two at the point farthest from its start,
    so that an island keeps its length.
    """
    if len(line) < RING:
        return line
    flat = line * (np.cos(np.radians(line[:, 1].mean())) * KM, KM)
    allowed = np.broadcast_to(np.asarray(near, float), len(line))
    keep = np.zeros(len(line), bool)
    keep[[0, -1]] = True
    todo = [(0, len(line) - 1)]
    if np.array_equal(line[0], line[-1]):
        far = int(np.hypot(*(flat - flat[0]).T).argmax())
        keep[far] = True
        todo = [(0, far), (far, len(line) - 1)]
    while todo:
        a, b = todo.pop()
        if b - a < 2:  # noqa: PLR2004 - no point lies between
            continue
        way, off = flat[b] - flat[a], flat[a + 1 : b] - flat[a]
        long = float(way @ way)
        along = np.clip(off @ way / long, 0, 1) if long else np.zeros(len(off))
        away = np.hypot(*(off - along[:, None] * way).T) / allowed[a + 1 : b]
        far = int(away.argmax())
        if away[far] > 1:
            keep[a + 1 + far] = True
            todo += [(a, a + 1 + far), (a + 1 + far, b)]
    return line[keep]


def joined(net: Net, ring: list[int]) -> np.ndarray:
    """The points of a ring, put together from its arcs and closed."""
    runs = [net.arcs[n - 1] if n > 0 else net.arcs[-n - 1][::-1] for n in ring]
    return np.concatenate([runs[0], *(run[1:] for run in runs[1:])])


def packed(name: str, lines: list[np.ndarray], scale: int) -> dict[str, np.ndarray]:
    """Lines as whole numbers: where each begins, the steps between points, and where those start.

    A step is two bytes, `high * 256 + low`, kept apart because they pack a seventh smaller so. A
    step too long for two bytes is split into shorter ones along the same straight line.
    """
    begins, steps, starts = [], [], [0]
    for line in lines:
        whole = np.rint(line * scale).astype(np.int64)
        step = np.diff(whole, axis=0)
        parts = np.ceil(np.abs(step).max(axis=1, initial=0) / LONGEST).astype(int)
        points = [whole[:1]]
        for start, way, k in zip(whole[:-1], step, parts, strict=True):
            points.append(np.rint(start + np.outer(np.arange(1, k + 1) / max(k, 1), way)))
        begins.append(whole[0])
        steps.append(np.diff(np.concatenate(points), axis=0))
        starts.append(starts[-1] + len(steps[-1]))
    step = np.concatenate(steps).astype(np.int16)
    return {
        f"{name}_from": np.array(begins, np.int32).reshape(-1, 2),
        f"{name}_low": np.asfortranarray((step & 255).astype(np.uint8)),
        f"{name}_high": np.asfortranarray((step >> 8).astype(np.int8)),
        f"{name}_start": np.array(starts, np.int32),
    }
