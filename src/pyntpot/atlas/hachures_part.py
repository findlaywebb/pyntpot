"""Hills in hachures: strokes down the fall of the land, in rows, as an engraver cut them.

Key type: `Hachures`.

It works in full-size pixels and draws nothing. `pyntpot.ink.hatch_rows` places the strokes; this gives it the ground.

Invariants: no stroke is in the sea or in a lake; level land is bare; the steeper the land the shorter and the blacker the strokes.
"""

from dataclasses import dataclass
from functools import cached_property

import numpy as np

from pyntpot.atlas.ground import Ground, ground_on, ground_shapes
from pyntpot.atlas.laid_surface import cell_px
from pyntpot.atlas.map_panel import Area, MapPanel
from pyntpot.atlas.surface import Surface
from pyntpot.charts import Drawn, Inked, Manner
from pyntpot.charts.unevenness import Window, slow_noise
from pyntpot.ink import HatchedRows, Light, Pen, blurred, hatch_rows, resized

#: How large the squares are that heights are taken on, in pixels, and how many go into one of them each way for the strokes: one a pixel.
_STEP_PX, _FINER = 2.0, 2
#: What is added to a height before its root is taken, as a share of the highest, so that the first metres over the sea are no cliff.
_ROOTED = 0.006
#: The share of the land that is gentler than a hillside, whose slope the others are measured by.
_HILLSIDE = 0.90
#: How far the heights are smoothed, in their own cells or in spacings, whichever is more.
_CELLS, _SPACINGS = 0.85, 1.4
#: A slope is taken with what is this near, and is steep beside what is about it this far, in pixels.
_NEAR_PX, _ABOUT_PX = 7.0, 60.0
#: How steep land is that has strokes, as so many times `level`, in a plain and in the steepest country: a small massif in a desert is seen,
#: and a shelf high in a range is left bare.
_PLAIN, _RISES, _HIGHEST = 0.62, 0.63, 1.5
#: How ragged the edge of a range is, as a share of that, and over how many pixels.
_RAGGED, _RAGS_PX = 0.5, 14.0
#: How far about a place there is to be a range, in pixels, and how much of it: less is a hillock, and is left out.
_MASSED_PX, _MASSED = 13.0, 0.30
#: The dark side of a hill is thick with ink, and the other is fine.
_LIGHT = Light(lit=0.27, shaded=0.80)


@dataclass(frozen=True, eq=False)
class Hachures:
    """Hachures over the land of a map.

    Between two rows the land rises by more where it is high than where it is low, so that hills beside the sea and a range on a plateau are both drawn. The rows measure nothing:
    `Isolines` do.

    Attributes:
        on: The map.
        heights: How high each place is.
        colour: A `#rrggbb`, or empty for the manner's black.
        spacing_px: How far apart the strokes are on the steepest land, in full-size pixels.
        row_px: How wide a row is on a hillside, which is a slope that nine tenths of the land is gentler than; about how long a stroke
            is there. On gentler land it is wider.
        level: How steep land has to be to have strokes, as a share of a hillside. The rest is left bare, and so is a rise too small to
            be a range. It is a little less in a plain and more among mountains, as an engraver judges by what is about.
        light: Where the light comes from, and how dark the two sides of the steepest hill are. None is a light from the upper
            left, as engravers have it; give `lit` and `shaded` alike for a light from overhead.
        of: Which land: a country, a continent, or several. None is all of it.
        lakes: Whether lakes that `Land` leaves bare are left bare here.
        smooth_px: How far the heights are smoothed, in pixels. None is about a cell of their own, or a spacing and a half where that is
            more.

    Raises:
        ValueError: When a name finds nothing, a length is not over 0, `level` is under 0, or the map has none of the heights or of the land.
    """

    on: MapPanel
    heights: Surface
    colour: str = ""
    spacing_px: float = 3.3
    row_px: float = 4.5
    level: float = 0.5
    light: Light | None = None
    of: Area | None = None
    lakes: bool = True
    smooth_px: float | None = None

    def __post_init__(self) -> None:
        """Refuse lengths that no stroke has, and heights that are not on the map."""
        if not (self.spacing_px > 0 and self.row_px > 0):
            raise ValueError("Hachures: spacing_px and row_px are over 0")
        if not self.level >= 0:
            raise ValueError("Hachures: level is 0, for strokes wherever land slopes, or more")
        self._ground  # noqa: B018 - refuses land that has no heights here

    @cached_property
    def _ground(self) -> Ground:
        """The heights on the page."""
        shapes = ground_shapes(self.on, self.of, sea=False, lakes=self.lakes)
        smooth = self.smooth_px
        if smooth is None:
            smooth = max(_CELLS * cell_px(self.on, self.heights), _SPACINGS * self.spacing_px)
        return ground_on(
            self.on, self.heights, shapes, sea=False, step_px=_STEP_PX, smooth_px=smooth
        )

    @cached_property
    def strokes(self) -> HatchedRows:
        """The strokes, each from its top to its foot, in full-size pixels, and how wide each is along it."""
        ground = self._ground.finer(_FINER)
        heights = ground.heights
        lowest, highest = float(np.nanmin(heights)), float(np.nanmax(heights))
        rooted = np.sqrt(heights - lowest + _ROOTED * (highest - lowest))
        row = float(np.nanquantile(np.hypot(*np.gradient(rooted)), _HILLSIDE)) * self.row_px
        if not row > 0:
            return HatchedRows([], [])
        rows = hatch_rows(
            rooted,
            row=row,
            spacing_px=self.spacing_px,
            light=self.light or _LIGHT,
            bare=resized(self._level_land(), w=heights.shape[1], h=heights.shape[0]),
        )
        return HatchedRows([ground.laid.on_page(line) for line in rows.lines], rows.widths)

    def _level_land(self) -> np.ndarray:
        """Where there are no strokes, as a mask over the squares: level land, and a rise too small to be a range."""
        heights, step = self._ground.heights, self._ground.laid.step_px
        slope = np.hypot(*np.gradient(heights))
        known = np.isfinite(slope)
        slope = np.where(known, slope, 0).astype(np.float32)
        steep = blurred(slope, _NEAR_PX / step)
        level = self.level * float(np.quantile(steep[known], _HILLSIDE)) if known.any() else 0.0
        if not level > 0:
            return np.zeros_like(slope)
        about = blurred(slope, _ABOUT_PX / step) / level
        rows, columns = slope.shape
        ragged = slow_noise(
            Window(0, 0, rows, columns, 1 / step), (_RAGS_PX, _RAGS_PX), 0, "ragged"
        )
        over = level * np.clip(_PLAIN + _RISES * about, _PLAIN, _HIGHEST)
        ranges = (steep > over * (1 + _RAGGED * (ragged - 0.5))) & known
        massed = blurred(ranges.astype(np.float32), _MASSED_PX / step) > _MASSED
        return (~(ranges & massed)).astype(np.float32)

    def drawn(self, manner: Manner) -> Drawn:
        """The strokes, which stop where a word or a key stands."""
        del manner  # With no colour of its own a stroke is the manner's black.
        rows = self.strokes
        inked = Inked(
            rows.lines,
            Pen(width_px=1.0),
            "exact",
            gives_way=True,
            colour=self.colour,
            widths=rows.widths,
        )
        return Drawn(lines=[inked] if rows.lines else [])
