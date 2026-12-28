"""Heights in layers of colour, each between two levels, or the depths of the sea: what John Bartholomew printed.

Key type: `Tints`; `StepsKey` is its key.

It works in full-size pixels and draws nothing.

Invariants: a place is in the tint that its height falls in, as the surface is when it is smoothed to what the page can show; the tints leave no gap
between them, and inland they meet along the lines that `Isolines` draws at the same levels.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from functools import cached_property

import numpy as np

from pyntpot.atlas.ground import Ground, ground_on, ground_shapes
from pyntpot.atlas.map_panel import Area, MapPanel
from pyntpot.atlas.step_colours import step_colours, whole_strength, written
from pyntpot.atlas.surface import Surface
from pyntpot.charts import Coloured, Drawn, Manner
from pyntpot.ink import Colour, rgb

#: How large the squares are that heights are taken on, in pixels, and how many go into one of them each way where a tint ends.
_STEP_PX, _FINER = 2.0, 2
#: The colours of an atlas, from the lowest to the highest: green plains, brown hills and pale peaks; and from the deepest sea to the shore.
_LAND = ("#a9bf92", "#cdd3a2", "#e8dba4", "#dcba7f", "#c2946a", "#a27457", "#ece4da")
_SEA = ("#5f93b0", "#7fabc2", "#a0c3d2", "#c0d8df", "#dbe8e6")
#: How fast a height changes from one square to the next where it is level, so that nothing is divided by 0.
_LEVEL = 1e-6
#: How far two heights that are the same may be apart by rounding, as a share of the greatest height there is.
_ROUNDED = 1e-6


@dataclass(frozen=True, eq=False)
class Tints:
    """The land in a colour for each stretch of height, or the sea in one for each of depth.

    Attributes:
        on: The map.
        heights: How high each place is over the sea; under 0 is a depth.
        steps: Where one tint ends and the next begins, rising: `(200, 500)` is under 200, 200 to 500, and 500 and over. For the
            sea they are under 0: `(-4000, -200)`.
        colours: One colour, for a tint of it to a shade of it; or a colour for each step, one more than `steps` has; or None for an atlas's own,
            green plains and brown hills, or a sea that is bluer where it is deeper.
        of: Which land: a country, a continent, or several. None is all of it.
        sea: Whether it is the sea that is coloured, round the land that `of` says.
        lakes: Whether lakes that `Land` leaves bare are left bare here.
        smooth_px: How far the heights are smoothed, in pixels. None is one of their own cells.

    Raises:
        ValueError: When a name finds nothing, the steps do not rise, there is not one colour for each step, or the map has none of the
            heights or of the land.
    """

    on: MapPanel
    heights: Surface
    steps: Sequence[float]
    colours: str | Sequence[str] | None = None
    of: Area | None = None
    sea: bool = False
    lakes: bool = True
    smooth_px: float | None = None

    def __post_init__(self) -> None:
        """Refuse steps that no tints stand for."""
        steps = [float(step) for step in self.steps]
        if not steps or not np.isfinite(steps).all() or not (np.diff(steps) > 0).all():
            raise ValueError(f"Tints: steps rise, each over the one before it, got {steps}")
        if not (self.colours is None or isinstance(self.colours, str)):
            count = len(steps) + 1
            if len(self.colours) != count:
                raise ValueError(
                    f"Tints: {len(steps)} steps make {count} tints, and there are colours for {len(self.colours)}"
                )
        self._ground  # noqa: B018 - refuses land that has no heights here

    @cached_property
    def _ground(self) -> Ground:
        """The heights on the page."""
        shapes = ground_shapes(self.on, self.of, sea=self.sea, lakes=self.lakes)
        smooth = self.smooth_px
        return ground_on(
            self.on, self.heights, shapes, sea=self.sea, step_px=_STEP_PX, smooth_px=smooth
        )

    @property
    def missing(self) -> tuple[str, ...]:
        """Nothing: ground whose height is not known is left bare, and a key has no sample for it."""
        return ()

    def tones(self, manner: Manner) -> list[tuple[str, float]]:
        """The colour of each tint, the lowest first, and how strong it is laid beside the manner's own."""
        count = len(self.steps) + 1
        if isinstance(self.colours, str):
            return step_colours(self.colours, count, manner.colouring)
        ready = _SEA if self.sea else _LAND
        own = _between(ready, count) if self.colours is None else self.colours
        return [(colour, whole_strength(manner.colouring)) for colour in own]

    def shares(self) -> list[np.ndarray]:
        """How much of each square of the ground is in each tint, the lowest first."""
        fine = self._ground.laid.finer(_FINER).values
        there = np.isfinite(fine)
        rounding = _ROUNDED * float(np.abs(fine[there]).max(initial=0))
        level = _is_level(fine, rounding)
        fine = np.where(there, fine, 0)
        # A tint ends within the square that its level crosses, at the share of it that is past the level.
        slope = np.maximum(np.hypot(*np.gradient(fine)), _LEVEL)
        over = [np.ones_like(fine)]
        for step in self.steps:
            past = fine - np.float32(step)
            on_it = level & (np.abs(past) <= rounding)
            over.append(np.where(on_it, 1, np.clip(0.5 + past / slope, 0, 1)))
        over.append(np.zeros_like(fine))
        return [there * (over[n] - over[n + 1]) for n in range(len(over) - 1)]

    def drawn(self, manner: Manner) -> Drawn:
        """The tints, side by side."""
        colours: list[Coloured] = []
        for (colour, strength), share in zip(self.tones(manner), self.shares(), strict=True):
            if share.any():
                colours += self._ground.coloured(colour, strength * share, even=True)
        return Drawn(colours=colours)


def _is_level(heights: np.ndarray, within: float) -> np.ndarray:
    """Which squares are as high as each square beside them that has a height, but for so much."""
    level = np.ones(heights.shape, bool)
    for axis in (0, 1):
        uneven = np.moveaxis(np.abs(np.diff(heights, axis=axis)) > within, axis, 0)
        squares = np.moveaxis(level, axis, 0)
        squares[1:] &= ~uneven
        squares[:-1] &= ~uneven
    return level


def _between(colours: Sequence[str], count: int) -> list[str]:
    """So many colours, from the first of some to the last, by way of those between."""
    given = np.array([rgb(Colour(colour)) for colour in colours])
    at = np.linspace(0, len(given) - 1, count)
    mixed = np.stack([np.interp(at, np.arange(len(given)), part) for part in given.T], axis=1)
    return [written(each) for each in mixed]
