"""A soft round brush and one stroke of it: the records a mark is made from.

Key types: `Tuft`, the brush; `Dip`, the ink and water it was last dipped in; `BrushStroke`, where
the hand goes and how it presses; `BrushMark`, what is left on the paper.

A `Brush` holds its bristles in a row of one width. A `Tuft` changes shape as it goes: it comes to
a point, splays when it is pressed, trails behind the hand, and lies on its side when it is leaned.
It is the brush of Chinese and Japanese ink painting and writing.

It paints nothing: `pyntpot.ink.brush_mark` makes the mark, and `pyntpot.ink.lay_strokes` a density.

Invariants: every record is frozen and refuses a value it cannot use when it is made, naming the
field; a length is in full-size pixels whatever the sheet's scale.
"""

import math
from collections.abc import Sequence
from dataclasses import dataclass, replace
from typing import Self

import numpy as np

from pyntpot.ink.polyline import Point

#: One value for the whole stroke, values spread evenly along it, or `(place, value)` pairs.
type AlongStroke = float | Sequence[float] | Sequence[tuple[float, float]] | np.ndarray

#: The hardest a brush can be pressed. At 1 it is its full width.
MOST_PRESS = 1.3
#: The rank and the columns of a row of `(place, value)` pairs, or of points.
_PAIRS = 2
#: The fewest points, or values in a row, a stroke is given.
_FEWEST = 2


@dataclass(frozen=True, kw_only=True)
class Tuft:
    """A soft round brush.

    Attributes:
        width_px: The mark's width when the brush is pressed right down, at a pressure of 1.
        length: How far the tip trails behind the hand at that pressure, in widths. A long brush
            is slow to follow a turn, and leaves a longer mark where it is set down.
        split: 0 is a new brush that closes to a point whatever it does; 1 is an old one whose
            hairs part as it dries and leave the paper a few at a time.
        grain: What a dry stroke breaks on: at 0 its own hairs, in long streaks; at 1 the
            paper's tooth, in specks.

    Raises:
        ValueError: When the width or the length is not over 0, or `split` or `grain` is not in
            0 to 1.
    """

    width_px: float
    length: float = 1.1
    split: float = 0.35
    grain: float = 0.35

    def __post_init__(self) -> None:
        """Refuse a brush of no size."""
        _over_nothing("width_px", self.width_px)
        _over_nothing("length", self.length)
        _within("split", self.split, 0.0, 1.0)
        _within("grain", self.grain, 0.0, 1.0)


@dataclass(frozen=True, kw_only=True)
class Dip:
    """The ink and the water in a brush as a stroke begins.

    Attributes:
        ink: The density at the brush's tip, which marks the middle of a stroke. `INK_TONES`
            names five.
        belly: The density at the root of its hairs, which marks a stroke's edges; None is the
            same as the tip. A brush soaked in water and touched to ink at its tip is `belly=0.1`.
        edge: Ink on one side of the brush. Over 0 the stroke is darker on the right of travel
            and paler on the left; under 0 the other way.
        wet: The water in it: 1 is brimming, and 0 is wiped nearly dry.
        carry: How many widths it goes before it runs dry.
        ends: The density where it lands and where it leaves, against the rest: over 0 pooled,
            under 0 paler.

    Raises:
        ValueError: When a density or `wet` is not in 0 to 1, `edge` or `ends` is not in -1 to 1,
            or `carry` is not over 0.
    """

    ink: float = 0.93
    belly: float | None = None
    edge: float = 0.0
    wet: float = 1.0
    carry: float = 26.0
    ends: float = 0.0

    def __post_init__(self) -> None:
        """Refuse what no brush can hold."""
        _within("ink", self.ink, 0.0, 1.0)
        if self.belly is not None:
            _within("belly", self.belly, 0.0, 1.0)
        _within("edge", self.edge, -1.0, 1.0)
        _within("wet", self.wet, 0.0, 1.0)
        _over_nothing("carry", self.carry)
        _within("ends", self.ends, -1.0, 1.0)


@dataclass(frozen=True, kw_only=True, eq=False)
class BrushStroke:
    """Where the hand goes with a brush, and what it does on the way.

    `press`, `lean` and `speed` each take one number for the whole stroke, a row of numbers spread
    evenly along it, or `(place, value)` pairs whose places rise from 0 at the start to 1 at the
    end. Between them a value moves smoothly and never past its neighbours.

    Attributes:
        points: The way the hand goes, `(n, 2)`, joined by a smooth curve. Render pixels when the
            stroke is handed to a sheet, as every position is: draw at full size, then `scaled`.
        tuft: The brush.
        dip: What it holds.
        press: How hard it is pressed: 0 is off the paper, 1 is right down, 1.3 is crushed.
        lean: How far the brush lies over on its side. At 0 its tip runs down the middle of the
            stroke. At 1 the brush lies across the stroke with its tip on the left of travel and
            its belly on the right, and at -1 the other way.
        speed: How fast it goes, 0 to 1. A fast stroke skips over the paper and breaks sooner.
        hidden: Whether the tip is tucked under the brush at the start and at the end, which rounds
            that end. An end left open shows the point the brush was set down with.
        seed: The seed the hairs and the hand's unsteadiness are drawn from. Two equal strokes in
            different places are drawn differently all the same.

    Raises:
        ValueError: When there are fewer than two points, or they are all one place; when a
            pressure is not in 0 to 1.3, a lean in -1 to 1 or a speed in 0 to 1; when places do
            not rise from 0 to 1; or when a number is not finite.
    """

    points: np.ndarray | Sequence[Point]
    tuft: Tuft
    dip: Dip
    press: AlongStroke = 1.0
    lean: AlongStroke = 0.0
    speed: AlongStroke = 0.4
    hidden: tuple[bool, bool] = (False, False)
    seed: int = 0

    def __post_init__(self) -> None:
        """Refuse a stroke that cannot be made."""
        points = np.asarray(self.points, np.float64)
        if points.ndim != _PAIRS or points.shape[1] != _PAIRS or len(points) < _FEWEST:
            raise ValueError(f"points is two or more (x, y), got an array of {points.shape}")
        if not np.isfinite(points).all():
            raise ValueError("points has a value that is not finite")
        if not np.ptp(points, axis=0).any():
            raise ValueError("points are all one place: move the last of them, a pixel is enough")
        _values("press", self.press, 0.0, MOST_PRESS)
        _values("lean", self.lean, -1.0, 1.0)
        _values("speed", self.speed, 0.0, 1.0)

    def scaled(self, scale: float) -> Self:
        """The same stroke at a sheet's scale: its points multiplied, its lengths as they were.

        Args:
            scale: The sheet's `Sheet.scale`.

        Returns:
            A new stroke, which paints a proof of what this one paints at full size.
        """
        return replace(self, points=np.asarray(self.points, np.float64) * scale)


@dataclass(frozen=True, kw_only=True, eq=False)
class BrushMark:
    """What one stroke leaves on the paper, over the part of the sheet it touches.

    Attributes:
        box: That part, `(x0, y0, x1, y1)` in render pixels, inside the sheet. A stroke that
            misses the sheet has an empty one.
        ink: How much ink is there: an amount, where 1 is full strength. `float32`, `(y1 - y0,
            x1 - x0)`.
        water: How deep the water stands: about 1 where a loaded brush went, and 0 where no hair
            touched. The same shape.
    """

    box: tuple[int, int, int, int]
    ink: np.ndarray
    water: np.ndarray


def _over_nothing(name: str, value: float) -> None:
    """Refuse a size that is not over 0."""
    if not 0 < value < math.inf:
        raise ValueError(f"{name} is over 0, got {value}")


def _within(name: str, value: float, low: float, high: float) -> None:
    """Refuse a number outside its range."""
    if not low <= value <= high:
        raise ValueError(f"{name} is in {low:g} to {high:g}, got {value}")


def _values(name: str, given: AlongStroke, low: float, high: float) -> None:
    """Refuse values along a stroke that are out of range, too few, or out of order."""
    values = np.asarray(given, np.float64)
    if values.ndim == _PAIRS and values.shape[1] == _PAIRS:
        places, values = values[:, 0], values[:, 1]
        ends = len(places) >= _FEWEST and places[0] == 0 and places[-1] == 1
        if not ends or not (np.diff(places) > 0).all():
            raise ValueError(f"{name} has places that do not rise from 0 to 1: {places.tolist()}")
    elif values.ndim > 1 or (values.ndim == 1 and len(values) < _FEWEST):
        raise ValueError(f"{name} is a number, a row of them or (place, value) pairs, got {given}")
    if not ((values >= low) & (values <= high)).all():
        raise ValueError(f"{name} is in {low:g} to {high:g}, got {given}")
