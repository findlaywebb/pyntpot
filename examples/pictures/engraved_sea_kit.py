"""What an engraver puts in and round the sea on a chart: the edge of the land, the soundings, and the lines of the compass.

Key names: `shore_strokes`, the short strokes into the land that make a coast heavy; `Depths`, how deep a grid says the sea
is; `sounded`, the places where a depth is written, close together inshore and far apart in deep water; `rhumbs`, the
lines that run out of a compass until they come to land; `inland`, a port's name running away from the sea.

Every length is in full-size pixels, and a mask's squares are `GRID` of them. It draws nothing.
"""

import dataclasses
import math
from collections.abc import Sequence
from pathlib import Path

import numpy as np
from engraved_land_kit import GRID
from history_kit import even

from pyntpot import atlas
from pyntpot.ink import blurred, edge_distance
from pyntpot.letters import Setting

_HALF = 0.5
#: Land shorter than this on a compass line is an island, and the line goes on beyond it.
_CROSSED = 46.0


@dataclasses.dataclass(frozen=True, eq=False)
class Depths:
    """How deep the sea is in each cell of a grid, in whole metres; 0 is land."""

    depth: np.ndarray
    box: tuple[float, float, float, float]

    @classmethod
    def read(cls, path: Path) -> "Depths":
        """The depths in a file."""
        with np.load(path) as held:
            west, south, east, north = held["box"].astype(float).tolist()
            return cls(held["depth"].astype(int), (west, south, east, north))

    def at(self, lng: np.ndarray, lat: np.ndarray) -> np.ndarray:
        """The depth of the cell that each place is in, and 0 outside the grid."""
        west, south, east, north = self.box
        tall, wide = self.depth.shape
        row = np.floor((north - lat) / (north - south) * tall).astype(int)
        column = np.floor((lng - west) / (east - west) * wide).astype(int)
        inside = (row >= 0) & (row < tall) & (column >= 0) & (column < wide)
        found = self.depth[np.clip(row, 0, tall - 1), np.clip(column, 0, wide - 1)]
        return np.where(inside, found, 0)


def shore_strokes(
    shores: Sequence[np.ndarray],
    dry: np.ndarray,
    *,
    apart: float = 3.5,
    long: float = 8.5,
    seed: int = 0,
) -> list[np.ndarray]:
    """Short strokes from the shore into the land, square to it and no two alike, shorter where the land is narrow."""
    rng = np.random.default_rng(seed)
    inside = blurred(np.asarray(edge_distance(dry), np.float32) * GRID, 3.0)
    down, right = np.gradient(inside)
    strokes = []
    for shore in shores:
        line = even(shore, apart)
        if len(line) < 3:  # noqa: PLR2004 - no more than a speck
            continue
        line = line + rng.normal(0, 0.12 * apart, line.shape)
        row, column = _squares(line, dry.shape)
        way = np.stack([right[row, column], down[row, column]], 1)
        way /= np.maximum(np.hypot(*way.T), 1e-6)[:, None]
        turned = rng.normal(0, 0.09, len(way))
        way = way + turned[:, None] * np.stack([-way[:, 1], way[:, 0]], 1)
        reach = long * np.clip(rng.normal(1, 0.11, len(way)), 0.7, 1.3)
        row, column = _squares(line + way * long, dry.shape)
        reach *= np.clip(inside[row, column] / long + 0.15, 0.35, 1)
        strokes += list(np.stack([line - 0.6 * way, line + way * reach[:, None]], 1))
    return strokes


def _squares(points: np.ndarray, shape: tuple[int, ...]) -> tuple[np.ndarray, np.ndarray]:
    """The row and the column of the square that each point is in."""
    column, row = np.floor(points / GRID).astype(int).T
    return np.clip(row, 0, shape[0] - 1), np.clip(column, 0, shape[1] - 1)


def sounded(
    on: atlas.MapPanel,
    depths: Depths,
    taken: np.ndarray,
    *,
    apart: tuple[float, float],
    size: float,
    seed: int,
) -> list[tuple[np.ndarray, int]]:
    """Where a depth is written and what it is: `apart[0]` pixels from the next in shoal water, and up to `apart[1]` in deep.

    A figure stands on the place it was read at, and nowhere that its letters would touch what is `taken`.
    """
    rng = np.random.default_rng(seed)
    left, top, right, foot = on.box
    tries = rng.uniform((left, top), (right, foot), (90_000, 2))
    lngs, lats = on.read(tries)
    deep = depths.at(lngs, lats)
    # The sum of all the squares above and to the left: a box is clear if four of them cancel.
    summed = np.pad(np.cumsum(np.cumsum(taken > _HALF, 0), 1), ((1, 0), (1, 0)))
    near, far = apart
    spaced = near + (far - near) * np.clip(np.sqrt(deep / 2500), 0, 1)
    out: list[tuple[np.ndarray, int]] = []
    half = np.empty(0)
    wet = np.flatnonzero(deep > 0)
    for (x, y), metres, gap in zip(
        tries[wet].tolist(), deep[wet].tolist(), spaced[wet].tolist(), strict=True
    ):
        place = np.array([x, y])
        broad = 0.29 * size * len(str(metres)) + 5
        if out:
            across, down = np.abs(np.array([at for at, _ in out]) - place).T
            beside = (across < half + broad + 5) & (down < 1.3 * size)
            if beside.any() or (np.hypot(across, down) < gap).any():
                continue
        if _clear(summed, place, broad, 0.5 * size + 3):
            out.append((place, metres))
            half = np.append(half, broad)
    return out


def _clear(summed: np.ndarray, middle: np.ndarray, broad: float, tall: float) -> bool:
    """Whether a box round a place, given by half its sides, has nothing taken in it."""
    (x0, y0), (x1, y1) = (
        np.floor((middle + s * np.array([broad, tall])) / GRID).astype(int) for s in (-1, 1)
    )
    if x0 < 0 or y0 < 0 or x1 + 1 >= summed.shape[1] or y1 + 1 >= summed.shape[0]:
        return False
    return not (summed[y1 + 1, x1 + 1] - summed[y0, x1 + 1] - summed[y1 + 1, x0] + summed[y0, x0])


def rhumbs(
    middle: np.ndarray, dry: np.ndarray, ways: Sequence[int], *, start: float = 0.0
) -> list[np.ndarray]:
    """The lines of a compass toward each of some of its 32 points, out over the sea to the first coast that is no small island's."""
    lines = []
    for point in ways:
        turn = math.radians(point * 11.25)
        out = np.array([math.sin(turn), -math.cos(turn)])
        run = np.arange(start, 4000.0, GRID)
        line = middle + run[:, None] * out
        column, row = np.floor(line / GRID).astype(int).T
        held = (column >= 0) & (row >= 0) & (column < dry.shape[1]) & (row < dry.shape[0])
        end = len(line) if held.all() else int(np.argmin(held))
        ashore = dry[row[:end], column[:end]] > _HALF
        edges = np.flatnonzero(np.diff(np.pad(ashore.astype(int), 1)))
        for a, b in zip(edges[::2], edges[1::2], strict=True):
            if (b - a) * GRID > _CROSSED:
                end = a
                break
        if end > 1:
            lines.append(line[[0, end - 1]])
    return lines


def inland(word: Setting, shore: np.ndarray, way: float, *, off: float) -> Setting:
    """A name that begins or ends `off` pixels in from a place on the shore and runs inland, `way` degrees round from east, and reads upward."""
    turn = math.radians(way)
    out = np.array([math.cos(turn), -math.sin(turn)])
    near, far = shore + out * off, shore + out * (off + 600)
    # The letters stand on the line, so it lies a third of their height below the place.
    low = np.array([-out[1], out[0]]) * (0.32 * word.size) * (1 if out[0] >= 0 else -1)
    if out[0] >= 0:
        return dataclasses.replace(
            word, anchor=None, path=np.stack([near, far]) + low, align="start"
        )
    return dataclasses.replace(word, anchor=None, path=np.stack([far, near]) + low, align="end")
