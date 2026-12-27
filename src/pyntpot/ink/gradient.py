"""A fill that runs from one colour to another, as a drawing has it and as paint lays it.

Key name: `Gradient`, its stops and where it lies on the canvas.

Paint does not fade from one colour to the next; two washes do, one thinning as the other thickens.
So a gradient is read as a share for each of its colours at every pixel, and each is a wash.

It lays no pigment and reads no file.

Invariants: a gradient never changes once made; its shares at a pixel come to 1 where every stop is
opaque and none is white.
"""

import math
from collections.abc import Iterator
from dataclasses import dataclass, replace

import numpy as np

from pyntpot.ink.colour import Colour
from pyntpot.ink.noise import F32

MOST_STOPS = 64
"""The most stops a gradient has: each is an array the size of what is painted."""
#: A colour with every channel this light is bare paper.
_PAPER = 0.9
_MATRIX = 6


@dataclass(frozen=True, kw_only=True)
class Gradient:
    """Colours in order, along a line or outward from a point.

    Attributes:
        stops: Each colour's place from 0 to 1, in order, the colour, and how opaque it is there.
        to_unit: `(a, b, c, d, e, f)`, which takes a canvas pixel `(x, y)` to
            `(a x + c y + e, b x + d y + f)`: there the gradient starts at 0 and ends at 1, across
            or, when it is `radial`, outward from the origin.
        radial: Whether it goes outward from a point and not along a line.

    Raises:
        ValueError: When there is no stop or more than 64, when the stops are out of order or past
            0 to 1, or when `to_unit` is not six finite numbers.
    """

    stops: tuple[tuple[float, Colour, float], ...]
    to_unit: tuple[float, float, float, float, float, float]
    radial: bool = False

    def __post_init__(self) -> None:
        """Refuse a gradient that means nothing."""
        if not 1 <= len(self.stops) <= MOST_STOPS:
            raise ValueError(f"a gradient has 1 to {MOST_STOPS} stops, not {len(self.stops)}")
        places = [place for place, _, _ in self.stops]
        if places != sorted(places) or not all(
            0 <= share <= 1 for place, _, opacity in self.stops for share in (place, opacity)
        ):
            raise ValueError("a gradient's stops go up from 0 to 1, each 0 to 1 opaque")
        if len(self.to_unit) != _MATRIX or not all(map(math.isfinite, self.to_unit)):
            raise ValueError(f"to_unit is six finite numbers, got {self.to_unit}")

    @property
    def middle(self) -> Colour:
        """The mean of its colours, each counting as much as it is opaque."""
        weights = np.array([opacity for _, _, opacity in self.stops])
        colours = np.stack([colour.rgb for _, colour, _ in self.stops])
        mean = np.average(colours, axis=0, weights=weights if weights.any() else None)
        red, green, blue = np.rint(mean * 255).astype(int).tolist()
        return Colour(f"#{red:02x}{green:02x}{blue:02x}")

    @property
    def opaque(self) -> bool:
        """Whether nothing behind it shows."""
        return all(opacity == 1 for _, _, opacity in self.stops)

    def shares(self, *, w: int, h: int) -> list[tuple[Colour, np.ndarray]]:
        """How much of each colour there is at every pixel, for a wash of each.

        Args:
            w: The canvas's width in pixels.
            h: The canvas's height in pixels.

        Returns:
            Each stop's colour with its share, `(h, w)` in 0 to 1. A stop that is white, or as good
            as white, is bare paper and is left out, and so is one that is not there at all.
        """
        return list(self._shares(slice(0, h), slice(0, w)))

    def _shares(self, rows: slice, columns: slice) -> Iterator[tuple[Colour, np.ndarray]]:
        """The shares on part of the canvas, one stop at a time."""
        a, b, c, d, e, f = self.to_unit
        x = np.arange(columns.start, columns.stop) + 0.5
        y = (np.arange(rows.start, rows.stop) + 0.5)[:, None]
        along = a * x + c * y + e
        if self.radial:
            along = np.hypot(along, b * x + d * y + f)
        places = [place for place, _, _ in self.stops]
        for stop, (_, colour, opacity) in enumerate(self.stops):
            if opacity and colour.rgb.min() < _PAPER:
                only = [float(stop == other) for other in range(len(places))]
                yield colour, F32(opacity) * np.interp(along, places, only).astype(F32)

    def _following(self, before: np.ndarray, after: np.ndarray) -> "Gradient":
        """The gradient gone with some points that moved: turned, stretched and carried as they were.

        Args:
            before: `(n, 2)` points where they were.
            after: The same points where they are.
        """
        middle = after.mean(axis=0)
        back, *_ = np.linalg.lstsq(after - middle, before - before.mean(axis=0))
        a, b, c, d, e, f = self.to_unit
        turn = back @ np.array([[a, b], [c, d]])
        shift = (before.mean(axis=0) - middle @ back) @ np.array([[a, b], [c, d]]) + (e, f)
        (a, b), (c, d) = turn.tolist()
        e, f = shift.tolist()
        return replace(self, to_unit=(a, b, c, d, e, f))
