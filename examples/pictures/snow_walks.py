"""The streets of the Broad Street map, and how far it is to walk along them to a pump.

`Streets` has the middle line of each and how far its kerbs are from it. `walks` gives the yards from any places to the
pump in Broad Street and to the nearest of the others: across to a street, and then along the streets. It
does not know which courts had a way through that the map does not show.

It is a helper, not a picture.
"""

import dataclasses
import heapq
import itertools
from pathlib import Path
from typing import Self

import numpy as np
from snow_plate import BROAD_STREET, INCH, KERBS, PUMPS, YARDS, on_plate

DATA = Path(__file__).parent / "data" / "history" / "snow.npz"
#: How far apart the places are that a walk is reckoned from, in the scan's pixels, and how much slower it is off a street.
STEP, OFF_STREET = 5.0, 2.5
#: Two places nearer than this are one.
_SAME = 1e-6


@dataclasses.dataclass(frozen=True)
class Streets:
    """The middle line of every street on the scan, and how far each of its two kerbs is from it."""

    lines: list[np.ndarray]
    kerbs: np.ndarray

    @classmethod
    def read(cls) -> Self:
        """The file's streets with the kerbs measured on the map, without the ones that are its frame."""
        table = np.load(DATA)
        rows = np.split(table["street"].astype(float), table["street_start"][1:])
        figures = "".join(KERBS)
        kerbs = np.array([int(figures[n : n + 2]) for n in range(0, len(figures), 2)])
        kerbs = kerbs.reshape(-1, 2)
        kept = kerbs.any(axis=1)
        lines = [on_plate(row) for row, keep in zip(rows, kept, strict=True) if keep]
        return cls(lines, kerbs[kept] / 100 * INCH)

    def paved(self) -> list[np.ndarray]:
        """The ground from kerb to kerb: a piece for each straight stretch, and one each side of each bend."""
        pieces = []
        for line, (one, other) in zip(self.lines, self.kerbs, strict=True):
            last = None
            for start, end in itertools.pairwise(line):
                way = (end - start) / max(float(np.hypot(*(end - start))), _SAME)
                # The file's y runs up and the scan's runs down, so the first kerb is on this side.
                left, right = np.array([way[1], -way[0]]) * one, np.array([-way[1], way[0]]) * other
                pieces.append(np.stack([start + left, end + left, end + right, start + right]))
                if last is not None:
                    pieces.append(np.stack([start, start + last[0], start + left]))
                    pieces.append(np.stack([start, start + last[1], start + right]))
                last = left, right
        return pieces


def _network(streets: Streets) -> tuple[np.ndarray, list[list[tuple[int, float]]]]:
    """Places at even steps along every street, and from each the next ones and the yards to them."""
    corners: dict[tuple[int, int], int] = {}
    places: list[np.ndarray] = []
    roads: list[list[tuple[int, float]]] = []

    def stand(at: np.ndarray, *, corner: bool) -> int:
        key = (round(float(at[0]) * 20), round(float(at[1]) * 20))
        if corner and key in corners:
            return corners[key]
        places.append(at)
        roads.append([])
        if corner:
            corners[key] = len(places) - 1
        return len(places) - 1

    for line in streets.lines:
        last = stand(line[0], corner=True)
        for start, end in itertools.pairwise(line):
            parts = max(int(np.hypot(*(end - start)) / STEP), 1)
            for n in range(1, parts + 1):
                here = stand(start + (end - start) * n / parts, corner=n == parts)
                far = float(np.hypot(*(places[here] - places[last]))) / INCH * YARDS
                roads[last].append((here, far))
                roads[here].append((last, far))
                last = here
    return np.array(places), roads


def _yards(
    places: np.ndarray, roads: list[list[tuple[int, float]]], pumps: np.ndarray
) -> np.ndarray:
    """How many yards each place is from the nearest of some pumps, the shortest way first."""
    yards = np.full(len(places), np.inf)
    waiting = []
    for pump in pumps:
        off = np.hypot(*(places - pump).T)
        waiting.append((float(off.min()) / INCH * YARDS, int(off.argmin())))
    heapq.heapify(waiting)
    while waiting:
        far, here = heapq.heappop(waiting)
        if far < yards[here]:
            yards[here] = far
            for there, more in roads[here]:
                heapq.heappush(waiting, (far + more, there))
    return yards


def walks(streets: Streets, at: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """The yards from some places on the scan to the pump in Broad Street, and to the nearest other pump."""
    pumps = np.asarray(PUMPS, float)
    ours = np.arange(len(pumps)) == BROAD_STREET
    places, roads = _network(streets)
    out = np.empty((2, len(at)))
    for row, which in enumerate((ours, ~ours)):
        yards = _yards(places, roads, pumps[which])
        known = np.isfinite(yards)
        for n in range(0, len(at), 4000):
            off = np.hypot(*(at[n : n + 4000, None] - places[known][None]).transpose(2, 0, 1))
            walk = yards[known] + OFF_STREET * off / INCH * YARDS
            out[row, n : n + 4000] = walk.min(axis=1)
    return out[0], out[1]
