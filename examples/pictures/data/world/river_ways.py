"""Rivers as the ways that water takes: where one flows into another, which way each runs, and how much river is above it.

Key functions: `run_downhill`, the lines of a survey cut where rivers meet and turned to run down their streams; `river_above`, the length of river that is
above each of them.

A survey's lines run either way, and a tributary ends on the middle of the river it joins. Here each river is cut where another joins it, ends that are nearly at one place are
at one place, and what hangs together is a system, which runs toward its mouth: a loose end on the coast, or where it has none its lowest loose end.
A line is in whole thousandths of a degree, `(n, 2)`, and a place in degrees.
"""

import heapq
import logging
from collections import defaultdict
from collections.abc import Collection, Sequence
from dataclasses import dataclass
from itertools import pairwise
from pathlib import Path

import h5py  # ty: ignore[import-not-found]
import numpy as np

logger = logging.getLogger(__name__)

#: Whole numbers to a degree, and kilometres to one.
WHOLE, KM = 1000, 111.2
#: Within how many degrees an end is on another river, and two ends are one place.
JOINS, TOUCHES = 0.05, 0.003
#: A mouth on the coast is no further from it than this, in kilometres, and no higher, in metres; a loose end nearer to it than `SHORE_KM` is one.
COAST_KM, LOW_M, SHORE_KM = 12.0, 25.0, 5.0
#: How much lower than a mouth its neighbour may be, in metres, for the relief is rough.
ROUGH_M = 10.0
#: How far short of another a river may stop and be carried on to it, in kilometres, how far across a lake, and how far from the coast it must be; a lake is
#: near when some of its shore is no further than `NEAR_KM`.
REACH_KM, LAKE_KM, INLAND_KM, NEAR_KM = 35.0, 60.0, 25.0, 40.0
#: How often rivers are carried on, for one may stop short of another that did.
ROUNDS = 5
#: Where a river parts, how much of what is above it goes with the arm that keeps its name.
KEEPS = 0.8


@dataclass
class Reach:
    """A river from one meeting to the next: its line, which line of the survey it is of, the places at its ends, and how long it is."""

    line: np.ndarray
    of: int
    start: int
    end: int
    km: float


@dataclass
class Drains:
    """How far each place is from the mouth of its system, the system each is in, and the mouths of every system."""

    far: dict[int, float]
    system: dict[int, int]
    mouths: list[tuple[int, list[int]]]


class Ground:
    """How high the ground is, and how far off the coast.

    Args:
        relief: ETOPO 2022's surface, in minutes of a degree.
        coast: Points of the coast, in degrees.
    """

    def __init__(self, relief: Path, coast: np.ndarray) -> None:
        """Read the relief."""
        with h5py.File(relief, "r") as book:
            self._height = book["z"][:].astype(np.float32)
            self._rises = bool(book["lat"][0] < book["lat"][-1])
        self._coast = coast
        self._known: dict[tuple[int, ...], float] = {}

    def height(self, place: np.ndarray) -> float:
        """The lowest that is within a minute of a place, in metres: a river is at the foot of its valley."""
        lng, lat = place
        tall, wide = self._height.shape
        row = int(((lat + 90) if self._rises else (90 - lat)) / 180 * tall)
        column = int((lng + 180) / 360 * wide)
        near = self._height[max(row - 1, 0) : row + 2, max(column - 1, 0) : column + 2]
        return float(near.min())

    def off_coast(self, place: np.ndarray) -> float:
        """How far a place is from the coast, in kilometres."""
        key = tuple(np.rint(place * WHOLE).astype(int).tolist())
        if key not in self._known:
            self._known[key] = float(km_off(self._coast, place).min())
        return self._known[key]


@dataclass
class Survey:
    """What the survey has: its rivers, which of them are canals, the shores of its lakes in degrees, and the ground they are on.

    A river that stops short of another is made longer in `lines`.
    """

    lines: list[np.ndarray]
    canals: Collection[int]
    lakes: Sequence[np.ndarray]
    ground: Ground


def _long(line: np.ndarray) -> float:
    """How long a line is, in kilometres."""
    step = np.diff(line, axis=0) / WHOLE * KM
    step[:, 0] *= np.cos(np.radians(line[:-1, 1] / WHOLE))
    return float(np.hypot(*step.T).sum())


def km_off(points: np.ndarray, place: np.ndarray) -> np.ndarray:
    """How far some points are from a place not far off, in kilometres."""
    across = (points[:, 0] - place[0]) * np.cos(np.radians(place[1]))
    return KM * np.hypot(across, points[:, 1] - place[1])


def _off(points: np.ndarray, end: np.ndarray) -> np.ndarray:
    """How far some points are from an end, in thousandths of a degree of latitude."""
    return np.hypot(*((points - end) * (np.cos(np.radians(end[1] / WHOLE)), 1)).T)


class _Places:
    """The places that lines end at: two ends that touch are one, and so are two that are said to be."""

    def __init__(self) -> None:
        self.at: list[np.ndarray] = []
        self._same: dict[int, int] = {}

    def number(self, end: np.ndarray) -> int:
        """The number of the place that an end is at."""
        if self.at:
            off = _off(np.array(self.at), end)
            nearest = int(off.argmin())
            if off[nearest] < TOUCHES * WHOLE:
                return nearest
        self.at.append(end)
        return len(self.at) - 1

    def first(self, place: int) -> int:
        """The number that a place and all that are the same go by."""
        while place in self._same:
            place = self._same[place]
        return place

    def join(self, one: np.ndarray, other: np.ndarray) -> None:
        """Say that two ends are at one place."""
        ours, theirs = self.first(self.number(one)), self.first(self.number(other))
        if ours != theirs:
            self._same[ours] = theirs


def _cut(survey: Survey) -> tuple[list[Reach], np.ndarray]:
    """The rivers cut where another ends on them, and the places of their ends."""
    lines, canals = survey.lines, survey.canals
    low = np.array([line.min(axis=0) for line in lines]) - 60
    high = np.array([line.max(axis=0) for line in lines]) + 60
    tips = np.array([line[[0, -1]] for line in lines])
    pieces: list[tuple[np.ndarray, int]] = []
    joined: list[tuple[np.ndarray, np.ndarray]] = []
    for n, line in enumerate(lines):
        cuts = set()
        near = ((tips >= low[n]) & (tips <= high[n])).all(axis=2)
        for other, tip in np.argwhere(near).tolist():
            if other == n or other in canals or n in canals:
                continue
            end = tips[other, tip]
            off = _off(line, end)
            k = int(off.argmin())
            from_ends = min(np.hypot(*(line[k] - line[e])) for e in (0, -1))
            if off[k] < JOINS * WHOLE < from_ends:
                cuts.add(k)
                joined.append((end, line[k]))
        at = [0, *sorted(cuts), len(line) - 1]
        pieces += [(line[a : b + 1], n) for a, b in pairwise(at) if b > a]
    places = _Places()
    ends = [(places.number(line[0]), places.number(line[-1])) for line, _ in pieces]
    for one, other in joined:
        places.join(one, other)
    reaches = [
        Reach(line, n, places.first(a), places.first(b), _long(line))
        for (line, n), (a, b) in zip(pieces, ends, strict=True)
    ]
    return reaches, np.array(places.at, float) / WHOLE


def _join_loose_ends(reaches: list[Reach], places: np.ndarray, ground: Ground) -> None:
    """Join a loose end to the end of another river that is near it, unless it is at the coast."""
    ends = [(reach.start, reach.end) for reach in reaches]
    held_by: dict[int, int] = defaultdict(int)
    for place in (place for pair in ends for place in pair):
        held_by[place] += 1
    known = np.array(sorted(place for place in held_by if place >= 0))
    into: dict[int, int] = {}
    for a, b in ends:
        for place, own in ((a, b), (b, a)):
            if place < 0 or held_by[place] != 1 or ground.off_coast(places[place]) < SHORE_KM:
                continue
            off = km_off(places[known], places[place]) / KM
            for k in np.argsort(off)[1:6]:
                other = int(known[k])
                if off[k] < JOINS and other not in {place, own} and into.get(other) != place:
                    into[place] = other
                    break
    for reach in reaches:
        reach.start, reach.end = (into.get(p, p) for p in (reach.start, reach.end))


def _mouths(
    system: set[int], beside: dict[int, set[int]], height: dict[int, float], coast: dict[int, float]
) -> list[int]:
    """Where a system runs out: its low loose ends on the coast, or else its lowest place."""
    tips = [p for p in system if len(beside[p] - {p}) == 1] or list(system)
    low = [
        p
        for p in tips
        if coast[p] < COAST_KM
        and height[p] < LOW_M
        and all(height[q] > height[p] - ROUGH_M for q in beside[p])
    ]
    pits = [p for p in system if all(height[q] >= height[p] for q in beside[p])]
    return low or [min(tips + pits, key=lambda p: height[p])]


def _from_mouths(mouths: list[int], roads: dict[int, list[tuple[int, float]]]) -> dict[int, float]:
    """How far each place of a system is from the nearest mouth, by the rivers."""
    far: dict[int, float] = {}
    queue = [(0.0, place) for place in mouths]
    heapq.heapify(queue)
    while queue:
        so_far, place = heapq.heappop(queue)
        if place in far:
            continue
        far[place] = so_far
        for other, km in roads[place]:
            heapq.heappush(queue, (so_far + km, other))
    return far


def _drained(survey: Survey, reaches: list[Reach], places: np.ndarray) -> Drains:
    """Every system with its mouths, after its loose ends are joined."""
    ground = survey.ground
    for n, reach in enumerate(reaches):
        # A canal takes no river's water to another: it is a system of its own, and its ends have numbers below nought.
        if reach.of in survey.canals:
            reach.start, reach.end = -2 * n - 1, -2 * n - 2
    _join_loose_ends(reaches, places, ground)
    roads: dict[int, list[tuple[int, float]]] = defaultdict(list)
    for reach in reaches:
        roads[reach.start].append((reach.end, reach.km))
        roads[reach.end].append((reach.start, reach.km))
    beside = {p: {other for other, _ in out} for p, out in roads.items()}
    height = {p: ground.height(places[p]) for p in roads if p >= 0}
    coast = {p: ground.off_coast(places[p]) for p in roads if p >= 0}
    drains = Drains({}, {}, [])
    for start in roads:
        if start in drains.far:
            continue
        if start < 0:
            drains.system[start], drains.far[start] = start, float(start % 2 == 0)
            continue
        system, todo = {start}, [start]
        while todo:
            place = todo.pop(0)
            new = [other for other, _ in roads[place] if other not in system]
            system.update(new)
            todo += new
        drains.system |= dict.fromkeys(system, start)
        low = _mouths(system, beside, height, coast)
        drains.mouths.append((start, low))
        drains.far |= _from_mouths(low, roads)
    return drains


def _carry_on(survey: Survey, reaches: list[Reach], places: np.ndarray, drains: Drains) -> int:
    """Carry each river that ends a little short of another on to it, by a straight stretch, and say how many there were.

    The survey stops it at the bank of a wide river or at the shore of a lake, where the other's line is in midstream.
    """
    lines = survey.lines
    rivers = [reach for reach in reaches if reach.of not in survey.canals]
    points = np.concatenate([reach.line for reach in rivers]) / WHOLE
    owner = np.repeat(
        [drains.system[reach.start] for reach in rivers], [len(reach.line) for reach in rivers]
    )
    count = 0
    for start, low in drains.mouths:
        mouth, place = low[0], places[low[0]]
        if len(low) > 1 or survey.ground.off_coast(place) < INLAND_KM:
            continue
        off = np.where(owner == start, np.inf, km_off(points, place))
        nearest = int(off.argmin())
        if off[nearest] > (LAKE_KM if _on_lake(place, survey.lakes) else REACH_KM):
            continue
        to = np.rint(points[nearest] * WHOLE).astype(int)[None]
        reach = next((each for each in reaches if mouth in {each.start, each.end}), None)
        if reach is None:
            continue
        end = reach.line[0 if reach.start == mouth else -1]
        line = lines[reach.of]
        if (line[0] == end).all():
            lines[reach.of] = np.concatenate([to, line])
        elif (line[-1] == end).all():
            lines[reach.of] = np.concatenate([line, to])
        else:
            continue
        count += 1
    return count


def _on_lake(place: np.ndarray, lakes: Sequence[np.ndarray]) -> bool:
    """Whether a place is by a lake."""
    return any(
        (lake.min(axis=0) - 0.1 <= place).all()
        and (lake.max(axis=0) + 0.1 >= place).all()
        and km_off(lake, place).min() < NEAR_KM
        for lake in lakes
    )


def run_downhill(survey: Survey) -> tuple[list[Reach], Drains]:
    """The rivers cut where they meet, each turned to run down its stream, and how they drain."""
    for _ in range(ROUNDS):
        reaches, places = _cut(survey)
        drains = _drained(survey, reaches, places)
        count = _carry_on(survey, reaches, places, drains)
        logger.info("%d rivers carried on to the one they join", count)
        if not count:
            break
    for reach in reaches:
        if drains.far[reach.start] < drains.far[reach.end]:
            reach.line, reach.start, reach.end = reach.line[::-1], reach.end, reach.start
    ground = survey.ground
    climbs = sum(
        ground.height(places[reach.end]) - ground.height(places[reach.start]) > 60  # noqa: PLR2004 - more than the relief is rough by
        for reach in reaches
        if reach.start >= 0
    )
    logger.info("%d reaches, %d of which climb", len(reaches), climbs)
    return reaches, drains


def river_above(reaches: Sequence[Reach], drains: Drains, names: Sequence[str]) -> np.ndarray:
    """How many kilometres of river are above each reach.

    Where a river parts, the arm that keeps its name has most of what is above it, and arms of other names share alike.

    Args:
        reaches: The rivers, running down.
        drains: How they drain.
        names: The name of each.
    """
    out_of: dict[int, list[int]] = defaultdict(list)
    into: dict[int, list[int]] = defaultdict(list)
    rounds: dict[int, list[int]] = defaultdict(list)
    for n, reach in enumerate(reaches):
        if reach.start == reach.end:
            rounds[reach.start].append(n)
        else:
            out_of[reach.start].append(n)
            into[reach.end].append(n)
    above, km = np.zeros(len(reaches)), np.array([reach.km for reach in reaches])
    for place in sorted(drains.far, key=lambda p: -drains.far[p]):
        brought = {n: above[n] + km[n] for n in into[place]}
        total = sum(brought.values())
        name = names[max(brought, key=lambda n: brought[n])] if brought else ""
        same = [n for n in out_of[place] if name and names[n] == name]
        others = len(out_of[place]) - 1
        for n in out_of[place]:
            if len(same) == 1 and others:
                above[n] = total * (KEEPS if n in same else (1 - KEEPS) / others)
            else:
                above[n] = total / (others + 1)
        for n in rounds[place]:
            above[n] = total
    return above
