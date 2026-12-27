"""A dried wash brought back from the solver's grid to the plate, with the paper's detail in it.

Key function: `dried`, the density of each pigment at full size.

The grid says how much of a pigment each cell holds. The paper says where in the cell it lies:
what settled lies in the hollows, what was stranded lies nearly even, and what was carried to an
edge lies in a line along it. Each is spread by a weight and divided by the weight's mean over the
cell, so a cell keeps what it holds.

It moves no water.

Source: `granulation` and `edge-pinning` in docs/explanation/references.md.

Invariants: a density is in 0 to 1; what the grid holds of a pigment and what the plate shows agree
over any area many cells wide, but where a density reaches 1.
"""

from dataclasses import dataclass

import numpy as np

from pyntpot.ink.noise import F32, blur
from pyntpot.ink.wet_film import Film, Load, cell_means
from pyntpot.ink.wet_touch import Touched

#: How many rows of cells are worked at a time.
_STRIP = 24
#: How strongly what settled follows the hollows, by granulation, and how strongly any pigment does.
_GRAIN, _GRAIN_LEAST, _GRAIN_POWER = 0.85, 0.05, 1.3
#: The same for what was stranded.
_STAIN, _STAIN_LEAST = 0.25, 0.05
#: The least and the most that grain gathers in patches.
_CLUMPS = (0.5, 1.8)
#: How deep a hollow counts, in spreads of the relief.
_DEEPEST = 2.6
#: How strongly ink follows the fibres of raw paper.
_FIBRED = 0.4
#: What of a cell's neighbourhood it may strand before the rest counts as carried to an edge, the
#: most an edge keeps beside that neighbourhood, and how far the rest is spread, in cells.
_EVEN, _EDGE_MOST, _BACK = 1.15, 1.1, 3.0
#: The line along a dried edge: its width, and its shoulder's width and weight, in teeth.
_LINE, _SHOULDER, _SHOULDER_SHARE = 0.13, 0.5, 0.35
#: How far the relief pushes aside what is read from the grid, in teeth.
_FRAY, _FRAY_RAW = 0.22, 0.10
#: The least mean weight a cell is divided by, and that under which it takes its neighbours' share.
_LEAST, _HALF_BARE = 0.03, 0.15
#: How raw a paper is on which ink shows where water ran, and not where it stood.
_SOAKS = 0.8


@dataclass(frozen=True, kw_only=True)
class PaperFace:
    """A sheet's relief at full size, as a dried wash reads it.

    Attributes:
        height: The paper's height, evenly spread over 0 to 1.
        hollows: How far each pixel lies under the paper just round it, about 0.
        fray: The relief a little smoothed, which pushes a front aside.
    """

    height: np.ndarray
    hollows: np.ndarray
    fray: np.ndarray

    @classmethod
    def of(cls, relief: np.ndarray, height: np.ndarray, tooth_px: float) -> "PaperFace":
        """The face of a relief with a mean of 0 and a spread of 1."""
        hollows = F32(1.3) * blur(relief, 5.0) - relief
        hollows += F32(0.5) * blur(hollows, 1.2)
        hollows /= F32(max(float(hollows.std()), 1e-6))
        np.clip(hollows, -_DEEPEST, _DEEPEST, out=hollows)
        return cls(height=height, hollows=hollows, fray=blur(relief, tooth_px * 0.16))


def dried(film: Film, face: PaperFace, touched: Touched) -> list[np.ndarray]:
    """The density of each pigment a film has put down, at full size.

    Args:
        film: The film, with no water left on it.
        face: The paper.
        touched: Where the wash has been laid.

    Returns:
        A density a pigment, in the order they were first laid.
    """
    back = _Back(film, face)
    wet = back.wetted(touched)
    near = touched.edges(wet)
    return [back.density(load, wet, near) for load in film.loads.values()]


class _Back:
    """The way back from the grid to the plate."""

    def __init__(self, film: Film, face: PaperFace) -> None:
        """Where each pixel reads the grid."""
        self._film, self._face = film, face
        self._ground = film.ground
        self._cell = film.ground.cell
        self._raw = 1 - film.ground.kind.sizing
        self._tooth = film.ground.kind.tooth_px
        fray = _FRAY + (_FRAY_RAW - _FRAY) * min(self._raw * 1.5, 1)
        self._clumps = np.clip(film.ground.cluster, *_CLUMPS) * F32(0.7) + F32(0.3)
        self._push = F32(fray * self._tooth / self._cell)

    def _strips(self) -> list[slice]:
        """The plate's rows, a few rows of cells at a time."""
        h, step = self._face.height.shape[0], _STRIP * self._cell
        return [slice(top, min(top + step, h)) for top in range(0, h, step)]

    def _places(self, rows: slice) -> "_Places":
        """Where some rows of pixels read the grid, pushed aside by the relief."""
        fray, cell = self._face.fray, self._cell
        w = fray.shape[1]
        down = (np.arange(rows.start, rows.stop, dtype=F32)[:, None] + F32(0.5)) / cell - F32(0.5)
        across = (np.arange(w, dtype=F32)[None, :] + F32(0.5)) / cell - F32(0.5)
        aside = fray[::-1][rows]
        return _Places.at(
            down + self._push * fray[rows], across + self._push * aside, self._ground.shape
        )

    def wetted(self, touched: Touched) -> np.ndarray:
        """How much of each pixel was wet: where a brush touched, or the water ran."""
        film, height = self._film, self._face.height
        if self._raw > _SOAKS:
            ran = sum((load.settled + load.stranded for load in film.loads.values()), start=0.0)
            past, hold = blur(np.clip(np.asarray(ran, F32) / F32(0.02), 0, 1), 0.8), (0.35, 0.45, 5)
        else:
            past, hold = blur(np.clip(film.wetted * 7, 0, 1), 0.6), (0.42, 0.22, 5)
        out = np.empty_like(height)
        for rows in self._strips():
            here = self._places(rows).read(past)
            ran_to = np.clip((here - hold[0] - hold[1] * (1 - height[rows])) * hold[2], 0, 1)
            ran_to *= np.clip(here * 2.5, 0, 1)
            out[rows] = np.maximum(touched.share[rows], ran_to)
        return out

    def density(self, load: Load, wet: np.ndarray, near: np.ndarray) -> np.ndarray:
        """One pigment's density."""
        settled, stranded, piled = self._masses(load, cell_means(wet, self._cell))
        lots = [(settled, self._settled_weight), (stranded, self._stranded_weight)]
        if piled.any():
            lots.append((piled, self._piled_weight))
        out = np.zeros_like(wet)
        for mass, weight in lots:
            means = np.empty(self._ground.shape, F32)
            for rows in self._strips():
                part = weight(load, rows, near[rows]) * wet[rows]
                top = rows.start // self._cell
                small = cell_means(part, self._cell)
                means[top : top + small.shape[0]] = small
            share = _shared(mass, means)
            for rows in self._strips():
                part = weight(load, rows, near[rows]) * wet[rows]
                out[rows] += self._places(rows).read(share) * part
        return np.clip(out, 0, 1, out=out)

    def _masses(self, load: Load, cover: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """What a cell holds, as what settled, what was stranded evenly and what is at an edge."""
        cover = np.maximum(cover, F32(0.08))
        stranded = load.stranded + load.afloat
        round_it = blur(stranded, 5.0) / np.maximum(blur(cover, 5.0), F32(0.05)) * cover
        piled = np.maximum(stranded - F32(_EVEN) * round_it, 0) * F32(1 - self._raw)
        stranded = stranded - piled
        held = np.minimum(piled, F32(_EDGE_MOST) * (round_it + load.settled))
        over = piled - held
        if over.any():
            stranded += blur(over, _BACK) / np.maximum(blur(cover, _BACK), F32(0.05)) * cover
        return load.settled, stranded, held

    def _settled_weight(self, load: Load, rows: slice, near: np.ndarray) -> np.ndarray:
        """Where a settled pigment lies: in the hollows, or along the fibres of raw paper."""
        deep = min(self._ground.kind.depth, 1.0) ** 0.5
        strength = (_GRAIN_LEAST + _GRAIN * load.behaviour.granulation**_GRAIN_POWER) * deep
        # Where a pigment settles readily it settles in clumps, and elsewhere it lies flatter.
        return self._along(rows, self._places(rows).read(self._clumps) * F32(strength))

    def _stranded_weight(self, load: Load, rows: slice, near: np.ndarray) -> np.ndarray:
        """Where a stranded pigment lies: nearly evenly."""
        return self._along(rows, _STAIN_LEAST + _STAIN * load.behaviour.granulation)

    def _along(self, rows: slice, strength: float | np.ndarray) -> np.ndarray:
        """A weight that rises into the hollows, and on raw paper along the fibres."""
        lie = self._face.hollows[rows] * (strength * F32(1 - self._raw))
        if self._raw:
            lie = lie + (self._face.height[rows] - F32(0.5)) * F32(_FIBRED * self._raw * 2)
        return np.exp(lie)

    def _piled_weight(self, load: Load, rows: slice, near: np.ndarray) -> np.ndarray:
        """Where a pigment carried to an edge lies: in a line along it."""
        far = np.maximum(near - F32(0.7), 0) / F32(self._tooth)
        line = np.exp(far * F32(-1 / _LINE))
        return line + F32(_SHOULDER_SHARE) * np.exp(far * F32(-1 / _SHOULDER)) + F32(0.05)


def _shared(mass: np.ndarray, means: np.ndarray) -> np.ndarray:
    """What a cell holds over its mean weight; a cell with no weight takes its neighbours'."""
    mass, means = blur(mass, 0.5), blur(means, 0.5)
    round_it = blur(mass, 1.2) / np.maximum(blur(means, 1.2), F32(_LEAST))
    return np.where(means > _HALF_BARE, mass / np.maximum(means, F32(_LEAST)), round_it).astype(F32)


@dataclass(frozen=True)
class _Places:
    """Some pixels' places on the grid: the cell before each, and how far on to the next."""

    index: np.ndarray
    down: np.ndarray
    across: np.ndarray
    columns: int

    @classmethod
    def at(cls, y: np.ndarray, x: np.ndarray, shape: tuple[int, int]) -> "_Places":
        """Places from rows and columns of the grid, held inside it."""
        rows, columns = shape
        y, x = np.clip(y, 0, max(rows - 1.001, 0)), np.clip(x, 0, max(columns - 1.001, 0))
        top, left = y.astype(np.int32), x.astype(np.int32)
        down, across = y - top, x - left
        down, across = down * down * (3 - 2 * down), across * across * (3 - 2 * across)
        return cls(top * columns + left, down.astype(F32), across.astype(F32), columns)

    def read(self, field: np.ndarray) -> np.ndarray:
        """A field of the grid read at the places."""
        flat, last = field.ravel(), field.size - 1
        here = flat.take(self.index)
        here += (flat.take(np.minimum(self.index + 1, last)) - here) * self.across
        below = np.minimum(self.index + self.columns, last)
        under = flat.take(below)
        under += (flat.take(np.minimum(below + 1, last)) - under) * self.across
        under -= here
        under *= self.down
        under += here
        return under
