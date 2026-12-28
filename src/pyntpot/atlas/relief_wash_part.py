"""Hills shaded with a brush: the side of each that is turned from the light is dark.

Key type: `ReliefWash`.

It works in full-size pixels and draws nothing. It has no measure: how dark a slope is says that it is steep beside the others on this map, and not how steep.

Invariants: level ground has no shade; a slope turned from the light is never paler than one as steep turned to it.
"""

import math
from dataclasses import dataclass
from functools import cached_property

import numpy as np

from pyntpot.atlas.ground import Ground, ground_on, ground_shapes
from pyntpot.atlas.map_panel import Area, MapPanel
from pyntpot.atlas.step_colours import whole_strength
from pyntpot.atlas.surface import Surface
from pyntpot.charts import Drawn, Manner
from pyntpot.ink import Light, blurred

#: How large the squares are that slopes are taken on, in pixels.
_STEP_PX = 2.0
#: How far the heights are smoothed over again, in pixels, and how much each counts: the hills themselves, the ranges they stand in, and the lie of the land.
_FORMS = ((0.0, 0.5), (7.5, 0.3), (20.0, 0.2))
#: How far round a place with no height one is taken from, in pixels.
_FILL_PX = 30.0
#: The share of the land that is less steep than what is as dark as it gets, and how soon a slope comes to that.
_STEEP, _SOON = 0.93, 1.3
#: How the shade grows as a slope turns from the light.
_TURNS = 1.3
#: A little ink on the side turned to the light, and much on the other.
_LIGHT = Light(lit=0.05, shaded=0.95)
_NO_SLOPE = 1e-9


@dataclass(frozen=True, eq=False)
class ReliefWash:
    """The shade of hills, laid over the colour of the land with a brush, or with a crayon where that is the manner.

    Put it after the part that colours the land, since a later colour lies on an earlier.

    Attributes:
        on: The map.
        heights: How high each place is.
        colour: The colour of the shade: a `#rrggbb`, or a pigment's name.
        strength: How strong it is. 1 is dark on the steepest slopes and leaves the colour under it to be told.
        light: Where the light comes from, and how dark the two sides of the steepest hill are. None is a light from the upper
            left, as engravers have it.
        of: Which land: a country, a continent, or several. None is all of it.
        sea: Whether it is the floor of the sea that is shaded, round the land that `of` says.
        lakes: Whether lakes that `Land` leaves bare are left bare here.
        smooth_px: How far the heights are smoothed before slopes are taken, in pixels. None is one of their own cells.

    Raises:
        ValueError: When a name finds nothing, or the map has none of the heights or of the land.
    """

    on: MapPanel
    heights: Surface
    colour: str = "#5b5560"
    strength: float = 1.0
    light: Light | None = None
    of: Area | None = None
    sea: bool = False
    lakes: bool = True
    smooth_px: float | None = None

    def __post_init__(self) -> None:
        """Refuse heights that are not on the map."""
        self._ground  # noqa: B018 - refuses land that has no heights here

    @cached_property
    def _ground(self) -> Ground:
        """The heights on the page."""
        shapes = ground_shapes(self.on, self.of, sea=self.sea, lakes=self.lakes)
        smooth = self.smooth_px
        return ground_on(
            self.on, self.heights, shapes, sea=self.sea, step_px=_STEP_PX, smooth_px=smooth
        )

    @cached_property
    def shade(self) -> np.ndarray:
        """How dark each square is, 0 to 1."""
        across, down = self._slopes()
        steep = np.hypot(across, down)
        light = self.light or _LIGHT
        turn = math.radians(light.azimuth_deg)
        # The ground falls against its rise, so what rises toward the light faces away from it.
        away = (across * math.sin(turn) - down * math.cos(turn)) / np.maximum(steep, _NO_SLOPE)
        most = light.lit + (light.shaded - light.lit) * np.clip((1 + away) / 2, 0, 1) ** _TURNS
        return np.nan_to_num(np.tanh(_SOON * steep) * most)

    def _slopes(self) -> tuple[np.ndarray, np.ndarray]:
        """How the ground rises to the right and down, large forms and small together, as a share of the steepest."""
        values = self._ground.laid.values
        ours = np.isfinite(self._ground.heights)
        # Beside a square with no height the ground has no slope, and what is far off counts as the height about there.
        beside = np.isfinite(sum(np.gradient(values)))
        known = np.isfinite(values)
        weight = blurred(known.astype(np.float32), _FILL_PX / _STEP_PX)
        about = blurred(np.where(known, values, 0).astype(np.float32), _FILL_PX / _STEP_PX)
        whole = np.where(known, values, about / np.maximum(weight, _NO_SLOPE))
        across, down = np.zeros_like(whole), np.zeros_like(whole)
        for smooth, share in _FORMS:
            rises = np.gradient(blurred(whole, smooth / _STEP_PX))
            steep = np.hypot(*rises)[ours & beside]
            most = float(np.quantile(steep, _STEEP)) if len(steep) else 0.0
            if most > 0:
                down += share * rises[0] / most
                across += share * rises[1] / most
        return across * beside, down * beside

    def drawn(self, manner: Manner) -> Drawn:
        """The land in the colour of the shade, as strong as it is dark there."""
        strength = self.strength * whole_strength(manner.colouring)
        return Drawn(colours=self._ground.coloured(self.colour, strength * self.shade, even=True))
