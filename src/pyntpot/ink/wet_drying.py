"""A dried wash brought back from the solver's grid to the plate, with the paper's detail in it.

Key function: `dried`, the density of each pigment at full size.

The grid says how much of a pigment each cell holds. The paper says where in the cell it lies:
what settled lies in the hollows, what was stranded lies nearly even, and what was carried to an
edge lies in a line along it. Each is spread by a weight and divided by the weight's mean over the
cell, so a cell keeps what it holds.

It moves no water.

Source: `granulation` in docs/explanation/references.md.
Source: `edge-pinning` in docs/explanation/references.md.

Invariants: a density is in 0 to 1; what the grid holds of a pigment and what the plate shows agree
over any area many cells wide, but where a density reaches 1.
"""

from dataclasses import dataclass

import numpy as np

from pyntpot.ink.field_shaping import slopes
from pyntpot.ink.noise import F32, blur, chamfer_distance
from pyntpot.ink.wet_film import Film, Load, cell_means
from pyntpot.ink.wet_fronts import fronts
from pyntpot.ink.wet_touch import CREEPS, SEAM_PX, Touched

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
#: The least that `blur` spreads a field, whatever it is asked for.
_NEAR = 1.4
#: How strongly ink follows the fibres of raw paper.
_FIBRED = 0.2
#: What of a cell's neighbourhood it may strand before the rest counts as carried to an edge, the
#: most an edge keeps beside that neighbourhood, and how far the rest is spread, in cells.
_EVEN, _EDGE_MOST, _BACK = 1.15, 1.1, 3.0
#: The most a cell shows evenly before the rest goes to the cells round it, as a density.
_FULL = 0.85
#: The line along a dried edge: its width, and its shoulder's width and weight, in teeth.
_LINE, _SHOULDER, _SHOULDER_SHARE = 0.13, 0.5, 0.35
#: How far the relief pushes aside what is read from the grid, in teeth.
_FRAY, _FRAY_RAW = 0.22, 0.10
#: How far from an edge laid over dry paint a pixel reads the grid, in cells: on the side that was
#: laid, and on the other, where a trace of it would show.
_LAID_SIDE, _OLD_SIDE = 0.9, 2.0
#: How near a jump in the time of drying a pixel is for it to be beside a front.
_HALF_NEAR = 0.5
#: The least mean weight a cell is divided by, and that under which it takes its neighbours' share.
_LEAST, _HALF_BARE = 0.03, 0.15
#: The water beyond what was laid in a cell that only crept there and leaves the edge where the
#: brush put it, and how quickly more than that counts as having run.
_CREPT, _RAN = 0.18, 7.0
#: How much further out a front lies on a paper that does not hold it.
_LOOSE = 0.25
#: The least that a paper with no dark edge lets a front out, however well it is sized.
_LETS = 0.4
#: The share of a cell a brush touches for all of it to count as wet.
_COVERED = 0.98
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
        hollows += F32(0.5) * blur(hollows, _NEAR)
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
    back = _Back(film, face, touched.seam)
    wet = back.wetted(touched)
    near = np.minimum(touched.edges(wet), back.front())
    return [back.density(load, wet, near) for load in film.loads.values()]


class _Back:
    """The way back from the grid to the plate."""

    def __init__(self, film: Film, face: PaperFace, seam: np.ndarray) -> None:
        """Where each pixel reads the grid."""
        self._film, self._face = film, face
        self._ground = film.ground
        self._cell = film.ground.cell
        self._raw = 1 - film.ground.kind.sizing
        self._tooth = film.ground.kind.tooth_px
        fray = _FRAY + (_FRAY_RAW - _FRAY) * min(self._raw * 1.5, 1)
        self._clumps = np.clip(film.ground.cluster, *_CLUMPS) * F32(0.7) + F32(0.3)
        self._push = F32(fray * self._tooth / self._cell)
        self._seam: np.ndarray | None = None
        ran = self._ran_back()
        seam = seam if ran is None else np.where(np.abs(ran) < np.abs(seam), ran, seam)
        self._ran = ran
        self._seam = seam if (seam < SEAM_PX).any() else None

    def front(self) -> np.ndarray:
        """How far each pixel that water ran back over lies inside the line where it stopped."""
        if self._ran is None:
            return F32(SEAM_PX) * np.ones((1, 1), F32)
        return np.where(self._ran > 0, self._ran, F32(SEAM_PX))

    def _ran_back(self) -> np.ndarray | None:
        """How far each pixel lies from where a backrun stopped, over 0 on the side that ran."""
        film = self._film
        sized = film.ground.kind.sizing > CREEPS
        found = fronts(film.last, film.wetted > 0) if sized else None
        if found is None:
            return None
        side, near = found
        inside, close = (
            np.empty(self._face.height.shape, bool),
            np.empty(self._face.height.shape, bool),
        )
        for rows in self._strips():
            places = self._places(rows)
            inside[rows] = places.read(side) > 0
            close[rows] = places.read(near.astype(F32)) > _HALF_NEAR
        far = np.where(inside, chamfer_distance(~inside), -chamfer_distance(inside))
        return np.where(close, np.clip(far, -SEAM_PX, SEAM_PX), F32(SEAM_PX)).astype(F32)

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
        down = down + self._push * fray[rows]
        across = across + self._push * fray[::-1][rows]
        if self._seam is not None:
            clear = _clear_of(self._seam, rows, cell)
            down += clear[0] / cell
            across += clear[1] / cell
        return _Places.at(down, across, self._ground.shape)

    def wetted(self, touched: Touched) -> np.ndarray:
        """How much of each pixel was wet: where a brush touched, or the water ran."""
        film, height = self._film, self._face.height
        if self._raw > _SOAKS:
            ran = sum((load.settled + load.stranded for load in film.loads.values()), start=0.0)
            past, hold = (
                blur(np.clip(np.asarray(ran, F32) / F32(0.02), 0, 1), _NEAR),
                (0.35, 0.45, 5),
            )
        else:
            loose = (1 - min(self._ground.kind.rim, 1.0)) * max(self._raw, _LETS)
            ran = np.clip((film.wetted - film.laid - F32(_CREPT * (1 - loose))) * F32(_RAN), 0, 1)
            ran[cell_means(touched.share, self._cell) > _COVERED] = 1
            past, hold = _softened(ran), (0.42 - _LOOSE * loose, 0.22, 5 - 2 * loose)
        out = np.empty_like(height)
        for rows in self._strips():
            here = self._places(rows).read(past)
            ran_to = np.clip((here - hold[0] - hold[1] * (1 - height[rows])) * hold[2], 0, 1)
            ran_to *= np.clip(here * 2.5, 0, 1)
            out[rows] = np.maximum(touched.share[rows], ran_to)
        return touched.freed(out, np.s_[:, :])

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
        rim = min(self._ground.kind.rim, 1.0)
        most_even = F32(1 + (_EVEN - 1) * rim)
        piled = np.maximum(stranded - most_even * round_it, 0) * F32(1 - self._raw)
        stranded = stranded - piled
        held = np.minimum(piled, F32(_EDGE_MOST * rim) * (round_it + load.settled))
        over = piled - held
        # A bead can hold more than the paper can show: what is over goes to the cells round it.
        for far in (_BACK, 2 * _BACK, 4 * _BACK):
            if over.any():
                stranded += _spread(over, cover, far)
            over = np.clip(stranded + held + load.settled - F32(_FULL) * cover, 0, stranded)
            stranded -= over
        return load.settled, stranded + over, held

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


def _clear_of(seam: np.ndarray, rows: slice, cell: int) -> tuple[np.ndarray, np.ndarray]:
    """How far down and across to move some rows of pixels so that each is well clear of a seam.

    The grid is coarser than the paper, and holds in one cell what lies on both sides of an edge
    laid over dry paint. A pixel beside such an edge reads the cells of its own side.
    """
    top = max(rows.start - 1, 0)
    part = seam[top : rows.stop + 1]
    kept = slice(rows.start - top, rows.stop - top)
    down, across = (way[kept] for way in slopes(part))
    here = part[kept]
    short = np.where(
        here > 0,
        np.maximum(F32(_LAID_SIDE * cell) - here, 0),
        np.minimum(F32(-_OLD_SIDE * cell) - here, 0),
    )
    short /= np.maximum(np.hypot(down, across), F32(0.5))
    return down * short, across * short


def _spread(over: np.ndarray, cover: np.ndarray, far: float) -> np.ndarray:
    """What is over, gone to the wet cells round it: from the grid's edge, no more of it than there was.

    `blur` repeats the row at the edge, so a bead that lies along it is counted again for every row
    it is repeated.
    """
    went = blur(over, far) / np.maximum(blur(cover, far), F32(0.05)) * cover
    if not any(end.any() for end in (over[0], over[-1], over[:, 0], over[:, -1])):
        return went
    most, total = float(over.sum(dtype=float)), float(went.sum(dtype=float))
    return went * F32(most / total) if total > most else went


def _shared(mass: np.ndarray, means: np.ndarray) -> np.ndarray:
    """What a cell holds over its mean weight; a cell with no weight takes its neighbours'."""
    mass, means = _softened(mass), _softened(means)
    round_it = blur(mass, _NEAR) / np.maximum(blur(means, _NEAR), F32(_LEAST))
    return np.where(means > _HALF_BARE, mass / np.maximum(means, F32(_LEAST)), round_it).astype(F32)


def _softened(field: np.ndarray) -> np.ndarray:
    """A field with a quarter of each cell shared with the cells beside it, down and across."""
    wide = np.pad(field, 1, mode="edge")
    wide = wide[:-2] + 2 * wide[1:-1] + wide[2:]
    return (wide[:, :-2] + 2 * wide[:, 1:-1] + wide[:, 2:]) * F32(1 / 16)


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
