"""A surface laid on the page: a number for each small square of a map, as fine as the page can show and no finer.

Key functions: `laid`, for the parts of an atlas; `smoothed`, which evens out numbers where only some are known; `sampled`, a number for every pixel of a sheet, for
a wash of the caller's own. Key type: `LaidSurface`.

It draws nothing. What is drawn of it, lines of equal value or the shade of hills, begins from the same squares, so one part lies on another.

Invariants: a number is the mean of what lies about its place, over about as far as it was asked to be smoothed; past the edge of the map it goes on
for a few squares, so that a line can be followed to the edge and cut there; where the surface has no number, neither has the page.
"""

import math
from dataclasses import dataclass, replace
from functools import lru_cache
from typing import TYPE_CHECKING, Self

import numpy as np
from PIL import Image

from pyntpot.atlas.surface import Surface
from pyntpot.ink import Box, Sheet, blurred

if TYPE_CHECKING:
    from pyntpot.atlas.map_panel import MapPanel

#: How far a square may step over the surface's own cells before more places are read in it, and the most there are across one.
_OVER, _MOST_READ = 1.5, 5
#: How much of what lies about a place has to be on the map for it to have a number past the edge.
_ENOUGH = 0.02
#: How much of it has to be, for its mean to be the number of its middle.
_WHOLE = 0.999
#: Under this, in squares, nothing is smoothed.
_NOT_SMOOTHED = 0.5
#: How far a plane is laid, in standard deviations of the smoothing, through how many places each way, and how steady it is held.
_REACH, _ACROSS, _STEADY = 2.5, 11, 0.02
#: How many places are read at a time, and how many planes are laid.
_AT_ONCE, _PLANES_AT_ONCE = 1_000_000, 20_000
#: How many surfaces are kept laid, for the parts of one map that share one.
_KEPT = 4


@dataclass(frozen=True, eq=False)
class LaidSurface:
    """The numbers, and where on the page they are.

    Attributes:
        values: One for each square, `(rows, columns)`, the top row first; NaN is none.
        corner: The left and the top of the first square, in full-size pixels.
        step_px: How large a square is.
        there: Which squares have their middle on the map.
    """

    values: np.ndarray
    corner: tuple[float, float]
    step_px: float
    there: np.ndarray

    def on_page(self, points: np.ndarray) -> np.ndarray:
        """Places counted in squares from the corner, as pixels of the page."""
        return points * self.step_px + np.array(self.corner)

    def finer(self, times: int) -> Self:
        """The same numbers in squares so many times smaller each way, going evenly from one to the next.

        Where the numbers are smooth over several squares it is as good as reading the surface again, and much sooner done.
        """
        rows, columns = self.values.shape
        size = (columns * times, rows * times)
        known = np.isfinite(self.values)
        level = Image.fromarray(np.where(known, self.values, 0).astype(np.float32))
        fine = np.array(level.resize(size, Image.Resampling.BILINEAR))
        known, there = (
            np.asarray(Image.fromarray(mask).resize(size, Image.Resampling.NEAREST))
            for mask in (known & (_unknown_beside(known) == 0), self.there)
        )
        fine[~known] = np.nan
        return replace(self, values=fine, step_px=self.step_px / times, there=there)

    @property
    def box(self) -> Box:
        """What of the page the squares cover."""
        (left, top), (rows, columns) = self.corner, self.values.shape
        right, foot = left + columns * self.step_px, top + rows * self.step_px
        return float(left), float(top), float(right), float(foot)


def _unknown_beside(known: np.ndarray) -> np.ndarray:
    """How many of the squares beside each have no number, of the eight about it."""
    return _about((~known).astype(np.int8))


def _about(field: np.ndarray) -> np.ndarray:
    """The sum of each square and the eight about it."""
    padded = np.pad(field, 1, mode="edge")
    rows, columns = field.shape
    return np.sum(
        [padded[r : r + rows, c : c + columns] for r in range(3) for c in range(3)], axis=0
    )


def gone_on(values: np.ndarray, past: np.ndarray, squares: int) -> np.ndarray:
    """Numbers gone on with for so many squares into those of `past` that have none, each the mean of those about it that have one.

    What is drawn of a surface is cut at the edge of the map itself, and not at the squares, so there has to be a number a little past it.
    """
    out = np.array(values)
    for _ in range(squares):
        known = np.isfinite(out)
        count = _about(known.astype(np.float32))
        new = past & ~known & (count > 0)
        out[new] = (_about(np.where(known, out, 0)) / np.maximum(count, 1))[new]
    return out


def cell_px(on: "MapPanel", surface: Surface) -> float:
    """About how large a cell of a surface is on a map, down it, in pixels."""
    lats = np.asarray(surface.lats, np.float64)
    return math.radians(abs(float(np.diff(lats).mean()))) * on.px_each


@lru_cache(maxsize=_KEPT)
def laid(on: "MapPanel", surface: Surface, step_px: float, smooth_px: float) -> LaidSurface:
    """A surface on a map's box and a little past it.

    Args:
        on: The map.
        surface: The numbers.
        step_px: How large a square is, in full-size pixels.
        smooth_px: How far it is smoothed, as the standard deviation of a Gaussian. Under half a square it is not.

    Raises:
        ValueError: When the map has none of the surface.
    """
    left, top, right, foot = on.box
    past = math.ceil(3 * smooth_px / step_px) + 2
    corner = (left - past * step_px, top - past * step_px)
    columns, rows = (
        math.ceil((far - near) / step_px) + 2 * past for near, far in ((left, right), (top, foot))
    )
    read = _read_across(on, surface, step_px)
    values, there = _read(on, surface, (corner, step_px, read), (rows, columns))
    known = np.isfinite(values)
    if not (known & there).any():
        raise ValueError("no part of the surface is on this map")
    values = smoothed(values, known, smooth_px / step_px)
    # A place on the map where the surface has nothing is a gap in it, and not past its edge.
    values[there & ~known] = np.nan
    return LaidSurface(values, corner, step_px, there)


def sampled(on: "MapPanel", surface: Surface, sheet: Sheet) -> np.ndarray:
    """The number of a surface under every pixel of a sheet, `(h, w)`, for `pyntpot.ink`'s own washes and brushes.

    `MapPanel.mask` says which of them are land. Nothing is smoothed; where many cells of the surface lie under one pixel it is about their mean.

    Args:
        on: The map. The whole sheet is read, and not its box alone.
        surface: The numbers.
        sheet: The paper. Its `scale` is the proof's.

    Returns:
        The numbers, NaN past the edge of the Earth on this map and where the surface has none.
    """
    step = 1 / sheet.scale
    return _read(
        on, surface, ((0.0, 0.0), step, _read_across(on, surface, step)), (sheet.h, sheet.w)
    )[0]


def _read_across(on: "MapPanel", surface: Surface, step_px: float) -> int:
    """How many places are read across a square of the page, so that no cell of a surface is stepped over."""
    return min(max(math.ceil(step_px / (_OVER * cell_px(on, surface))), 1), _MOST_READ)


def _read(
    on: "MapPanel",
    surface: Surface,
    squares: tuple[tuple[float, float], float, int],
    shape: tuple[int, int],
) -> tuple[np.ndarray, np.ndarray]:
    """The mean of a surface over what of each square is on the map, and which squares have their middle on it."""
    (left, top), step, read = squares
    rows, columns = shape
    within = (np.arange(read) + 0.5) / read
    x = left + step * (np.arange(columns)[:, None] + within).ravel()
    values = np.full((rows, columns), np.nan, np.float32)
    there = np.zeros((rows, columns), bool)
    many = max(_AT_ONCE // (len(x) * read), 1)
    for first in range(0, rows, many):
        some = np.arange(first, min(first + many, rows))
        y = top + step * (some[:, None] + within).ravel()
        lng, lat = on.read(np.stack(np.meshgrid(x, y), axis=-1).reshape(-1, 2))
        found = surface.at(np.stack([lng, lat], axis=1)).reshape(len(some), read, columns, read)
        got = np.isfinite(found)
        count = got.sum(axis=(1, 3))
        total = np.where(got, found, 0).sum(axis=(1, 3))
        on_it = np.isfinite(lat).reshape(len(some), read, columns, read)
        # A square at the edge of the Earth has the number of the part of it that is on the Earth.
        enough = (count > 0) & (2 * count >= on_it.sum(axis=(1, 3)))
        values[some] = np.where(enough, total / np.maximum(count, 1), np.nan)
        there[some] = on_it[:, read // 2, :, read // 2]
    return values, there


def smoothed(values: np.ndarray, known: np.ndarray, radius: float) -> np.ndarray:
    """Numbers smoothed over those that are known, and gone on with a little past them."""
    low = float(values[known].min())
    from_low = np.where(known, values - low, 0).astype(np.float32)
    weight = blurred(known.astype(np.float32), radius)
    out = blurred(from_low, radius) / np.maximum(weight, _ENOUGH)
    out[weight <= _ENOUGH] = np.nan
    if radius >= _NOT_SMOOTHED:
        beside = np.nonzero((weight > _ENOUGH) & (weight < _WHOLE))
        out[beside] = _beside_an_edge(from_low, known, radius, beside)
    return out + low


def _beside_an_edge(
    values: np.ndarray, known: np.ndarray, radius: float, at: tuple[np.ndarray, np.ndarray]
) -> np.ndarray:
    """The numbers at some squares that are near ones with none, or are such themselves.

    A mean of what is on one side only is the number of a place further in, and a line of equal value would turn aside at the edge of
    the map. So a sloping plane is laid through what is known, the nearest counting most, and is read at the square.
    """
    reach = _REACH * radius
    steps = np.unique(np.rint(np.linspace(-reach, reach, _ACROSS))).astype(int)
    down, across = (each.ravel() for each in np.meshgrid(steps, steps, indexing="ij"))
    near = np.exp(-(down**2 + across**2) / (2 * radius**2))
    terms = np.stack([np.ones(len(down)), across / radius, down / radius])
    h, w = values.shape
    out = np.empty(len(at[0]), np.float32)
    for first in range(0, len(out), _PLANES_AT_ONCE):
        some = slice(first, first + _PLANES_AT_ONCE)
        row, column = at[0][some, None] + down, at[1][some, None] + across
        inside = (row >= 0) & (row < h) & (column >= 0) & (column < w)
        row, column = np.clip(row, 0, h - 1), np.clip(column, 0, w - 1)
        weight = near * (inside & known[row, column])
        sums = np.einsum("nk,ik,jk->nij", weight, terms, terms)
        # Where what is known lies on one line the plane is kept from tipping about it.
        sums[:, [1, 2], [1, 2]] += _STEADY * sums[:, :1, 0] + 1e-9
        sums[:, 0, 0] += 1e-9
        totals = np.einsum("nk,ik->ni", weight * values[row, column], terms)
        out[some] = np.linalg.solve(sums, totals[..., None])[:, 0, 0]
    return out
