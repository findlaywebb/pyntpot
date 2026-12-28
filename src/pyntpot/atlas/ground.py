"""The heights of the land as they lie on a map, or the depths of the sea: the ground that relief is drawn on.

Key functions: `ground_shapes`, what of a map is land or sea; `ground_on`, its heights in squares. Key type: `Ground`.

It draws nothing. `Hachures`, `ReliefWash` and `Tints` begin from it.

Invariants: the land's heights are smoothed with one another and never with the sea's depths, so that no hill falls away because the sea beside it is deep; and a colour laid
on the ground stops at the coast itself, and not at the squares.
"""

from collections.abc import Sequence
from dataclasses import dataclass, replace
from typing import Self

import numpy as np

from pyntpot.atlas.laid_surface import LaidSurface, cell_px, gone_on, laid, smoothed
from pyntpot.atlas.lakes_on_page import LakesOnPage, lakes_on
from pyntpot.atlas.land_part import filled_with
from pyntpot.atlas.map_panel import Area, MapPanel
from pyntpot.atlas.sea_part import sea_shapes
from pyntpot.atlas.surface import Surface
from pyntpot.charts import Coloured, Tone
from pyntpot.ink import blurred, filled

#: How far heights are smoothed at the least, in pixels: a grain of a pixel or two is no hill.
_SMOOTH_PX = 2.5
#: How many squares the heights go on for past the edge of the Earth, where a colour is cut along the edge itself.
_PAST = 4
#: How much of a square is on the ground for it to have a height.
_ON_IT = 0.5
#: How much of what lies about a square is off the ground for a height on the wrong side of 0 to be the neighbour's.
_BESIDE = 0.02


@dataclass(frozen=True, eq=False)
class Ground:
    """The land of a map and its heights, or its sea and the depths.

    Attributes:
        laid: The heights, gone on with a little past the ground and NaN beyond.
        cover: How much of each square is on the ground, 0 to 1.
        shapes: What of the map it is, as shapes to colour.
    """

    laid: LaidSurface
    cover: np.ndarray
    shapes: list[Coloured]

    def finer(self, times: int) -> Self:
        """The same ground in squares so many times smaller each way, its edge drawn again on them."""
        laid = self.laid.finer(times)
        return replace(self, laid=laid, cover=_cover(self.shapes, laid))

    @property
    def heights(self) -> np.ndarray:
        """The heights, NaN off the ground."""
        return np.where(self.cover > _ON_IT, self.laid.values, np.nan)

    def coloured(self, colour: str, strengths: np.ndarray, *, even: bool = False) -> list[Coloured]:
        """The ground in a colour, as strong at each place as an array over the squares says; NaN is not at all."""
        tone = Tone(np.nan_to_num(np.asarray(strengths, np.float32)), self.laid.box)
        return [replace(each, colour=colour, strength=tone, even=even) for each in self.shapes]


def ground_shapes(on: MapPanel, of: Area | None, *, sea: bool, lakes: bool) -> list[Coloured]:
    """The land of a map as shapes to colour, or its sea.

    Args:
        on: The map.
        of: Which land; None is all of it.
        sea: Whether it is the sea that is meant, round the land `of` says.
        lakes: Whether lakes are left out of the land.

    Raises:
        ValueError: When a name finds nothing, or the map has none of this land.
    """
    regions = on.land(of)
    if sea:
        return sea_shapes(on, regions)
    water = lakes_on(on) if lakes else LakesOnPage()
    shapes = filled_with(on, regions.rings(), "#000000", lakes=water)
    if not shapes:
        raise ValueError("none of this land is on this map")
    return shapes


def ground_on(
    on: MapPanel,
    heights: Surface,
    shapes: list[Coloured],
    *,
    sea: bool,
    step_px: float,
    smooth_px: float | None = None,
) -> Ground:
    """The ground of a map in squares.

    Args:
        on: The map.
        heights: How high each place is over the sea; under 0 is a depth.
        shapes: What of the map it is: `ground_shapes` gives them.
        sea: Whether it is the sea, whose heights are under 0.
        step_px: How large a square is, in full-size pixels.
        smooth_px: How far the heights are smoothed; None is one of their own cells, or a pixel or two where that is less.

    Raises:
        ValueError: When the map has none of the heights.
    """
    raw = laid(on, heights, step_px, 0.0)
    cover = _cover(shapes, raw)
    radius = (max(cell_px(on, heights), _SMOOTH_PX) if smooth_px is None else smooth_px) / step_px
    known = np.isfinite(raw.values)
    ours = known & (cover > _ON_IT)
    # A cell of the heights that is partly in the sea has some of its depth.
    beyond = blurred((cover <= _ON_IT).astype(np.float32), max(cell_px(on, heights) / step_px, 1))
    wrong = raw.values >= 0 if sea else raw.values < 0
    ours &= ~(wrong & (beyond > _BESIDE))
    kept = np.minimum(raw.values, 0) if sea else np.maximum(raw.values, 0)
    values = smoothed(raw.values, ours, radius) if ours.any() else np.full_like(kept, np.nan)
    values = np.where(np.isfinite(values), values, kept)
    values[raw.there & ~known] = np.nan
    return Ground(replace(raw, values=gone_on(values, ~raw.there, _PAST)), cover, shapes)


def _cover(shapes: Sequence[Coloured], squares: LaidSurface) -> np.ndarray:
    """How much of each square any of some shapes covers."""
    return np.max([_covered(each, squares) for each in shapes], axis=0)


def _covered(part: Coloured, squares: LaidSurface) -> np.ndarray:
    """How much of each square one set of shapes covers."""
    rows, columns = squares.values.shape

    def placed(rings: Sequence[np.ndarray]) -> list[np.ndarray]:
        return [(ring - squares.corner) / squares.step_px for ring in rings]

    return filled(placed(part.shapes), w=columns, h=rows, holes=placed(part.holes))
