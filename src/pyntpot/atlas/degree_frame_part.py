"""The frame of a map with its degrees: two lines, bars between them that are dark by turns, and a figure at each meridian and parallel.

Key type: `DegreeFrame`.

It draws nothing and works in full-size pixels. It stands outside the map's box, and takes the room that `reach_px` says.

Invariants: a figure stands where its meridian or parallel leaves the map, so on a map whose meridians lean the bars are of many lengths and
the figures along the top are not over those along the foot. Longitudes are along the top and the foot, latitudes up the sides.
"""

import logging
import math
from dataclasses import dataclass
from itertools import pairwise

import numpy as np

from pyntpot.atlas.lettering_room import told
from pyntpot.atlas.map_panel import MapPanel
from pyntpot.charts import Drawn, Inked, Manner
from pyntpot.ink import Pen
from pyntpot.letters import Setting, measure_setting

logger = logging.getLogger(__name__)

#: How large the figures are, in a figure's own type size, and how far from the frame, in their own.
_FIGURE, _AWAY = 1.0, 0.45
#: How much of the frame's width a dark bar fills.
_BAR = 0.42
#: The least room between two figures, in type sizes.
_BETWEEN = 0.5
#: How far inside the box the degrees along a side are read, in pixels.
_INSIDE = 0.01


@dataclass(frozen=True)
class DegreeFrame:
    """A map's frame, marked in degrees.

    It rules the edge of the map, so a `Graticule` with it takes `rim=None`.

    Attributes:
        on: The map, one that fills its box: a globe or a map of the world has no sides to mark.
        every: How many degrees apart the figures are: one number, or one for the longitudes and one for the latitudes.
        wide_px: How far apart the two lines are.

    Raises:
        ValueError: When the map is round, when a spacing is not over 0 and up to 90, or when the frame has no width.
    """

    on: MapPanel
    every: float | tuple[float, float] = 10.0
    wide_px: float = 14.0

    def __post_init__(self) -> None:
        """Refuse a map with no sides, and marks that are none."""
        if len(self.on.rim) != len(self.on.box):
            raise ValueError(
                "DegreeFrame: this map does not fill its box, so it has no sides to mark: "
                "Graticule draws its lines and its edge"
            )
        if not all(0 < step <= 90 for step in self._steps):  # noqa: PLR2004 - a quarter of the way round
            raise ValueError(f"DegreeFrame: every is over 0 and up to 90 degrees, got {self.every}")
        if not self.wide_px > 0:
            raise ValueError(f"DegreeFrame: wide_px is over 0, got {self.wide_px:g}")

    @property
    def _steps(self) -> tuple[float, float]:
        """How far apart the longitudes are, and the latitudes."""
        return self.every if isinstance(self.every, tuple) else (self.every, self.every)

    def reach_px(self, manner: Manner) -> float:
        """How far out of the map's box the frame and its figures go, for a box that leaves them room on the sheet."""
        size = _FIGURE * manner.type_size()
        widest = measure_setting(Setting("180° W", size, anchor=(0, 0), face=manner.faces.figures))
        return self.wide_px + 2 * _AWAY * size + widest[0]

    def drawn(self, manner: Manner) -> Drawn:
        """The two lines, the bars between them and the figures outside."""
        left, top, right, foot = self.on.box
        out = self.wide_px
        bars: list[np.ndarray] = []
        words: list[Setting] = []
        crowded: list[str] = []
        # Each side: where it starts and ends, the way out from it, and whether it is marked in longitudes.
        sides = (
            ((left, top), (right, top), (0, -1), 0),
            ((left, foot), (right, foot), (0, 1), 0),
            ((left, top), (left, foot), (-1, 0), 1),
            ((right, top), (right, foot), (1, 0), 1),
        )
        for begin, end, way, axis in sides:
            line = np.array([begin, end], np.float64)
            marks = self._marks(line, np.array(way, np.float64), axis)
            bars += self._bars(line, np.array(way, np.float64), axis, [at for at, _ in marks])
            free = -math.inf
            for at, degree in marks:
                word, half = _figure(line, way, at, _said(degree, axis), out, manner)
                if at - half < free:
                    crowded.append(word.text)
                    continue
                words.append(word)
                free = at + half + _BETWEEN * word.size
        if crowded:
            logger.warning(
                "DegreeFrame: %d figures are too close to the one before and are left out: %s; a larger every has room for all",
                len(crowded),
                told(crowded),
            )
        # How large the sheet is is not known here, but what is left of nought or over it is off any.
        over = np.array([_corner(word) for word in words]).reshape(-1, 2).min(axis=0, initial=0.0)
        if (over < 0).any():
            msg = "DegreeFrame: figures run off the sheet: the map's box begins at (%.0f, %.0f), and (%.0f, %.0f) leaves them room"
            logger.warning(msg, left, top, *np.ceil((left, top) - over))
        outer = _box(left - out, top - out, right + out, foot + out)
        bar = Pen(width_px=_BAR * out, vary=0.02)
        return Drawn(
            lines=[
                Inked([_box(*self.on.box)], "outline", "ruled", gives_way=False),
                Inked([outer], "outline", "ruled", gives_way=False),
                Inked(bars, bar, "exact", gives_way=False),
            ],
            words=words,
        )

    def _read(self, line: np.ndarray, way: np.ndarray, axis: int) -> tuple[np.ndarray, np.ndarray]:
        """How far along a side of the map each of its pixels is, and the degree there."""
        long = float(np.hypot(*(line[1] - line[0])))
        at = np.linspace(0, long, math.ceil(long) + 1)
        # A hair inside the box, or a corner may be off the map.
        points = line[0] + (line[1] - line[0]) * (at / long)[:, None] - _INSIDE * way
        degrees = self.on.read(points)[axis]
        kept = np.isfinite(degrees)
        return at[kept], np.unwrap(degrees[kept], period=360) if axis == 0 else degrees[kept]

    def _marks(self, line: np.ndarray, way: np.ndarray, axis: int) -> list[tuple[float, float]]:
        """Where a side crosses each marked degree, how far along it, and which that is."""
        at, degrees = self._read(line, way, axis)
        step = self._steps[axis]
        marks: list[tuple[float, float]] = []
        for (a, one), (b, other) in pairwise(zip(at.tolist(), degrees.tolist(), strict=True)):
            low, high = sorted((one, other))
            for n in range(math.ceil(low / step), math.floor(high / step) + 1):
                # One that is on a pixel is the mark of the piece before it.
                if n * step != one or a == at[0]:
                    share = (n * step - one) / (other - one) if other != one else 0.0
                    marks.append((a + share * (b - a), n * step))
        return marks

    def _bars(
        self, line: np.ndarray, way: np.ndarray, axis: int, marks: list[float]
    ) -> list[np.ndarray]:
        """The dark bars along a side: from each even mark to the next, whichever way the degrees run."""
        at, degrees = self._read(line, way, axis)
        long = float(np.hypot(*(line[1] - line[0])))
        along = (line[1] - line[0]) / long
        off = self.wide_px / 2 * way
        bars = []
        for a, b in pairwise([0.0, *marks, long]):
            middle = float(np.interp((a + b) / 2, at, degrees))
            if b - a > 1 and math.floor(middle / self._steps[axis]) % 2 == 0:
                bars.append(np.stack([line[0] + along * a + off, line[0] + along * b + off]))
        return bars


def _box(left: float, top: float, right: float, foot: float) -> np.ndarray:
    """A box as a closed line."""
    return np.array([(left, top), (right, top), (right, foot), (left, foot), (left, top)], float)


def _corner(word: Setting) -> tuple[float, float]:
    """The left of a figure and its top."""
    x, y = word.anchor or (0.0, 0.0)
    wide, tall = measure_setting(word)
    return x - {"start": 0.0, "middle": 0.5, "end": 1.0}[word.align] * wide, y - tall


def _said(degree: float, axis: int) -> str:
    """A degree as a map has it: "10° W"."""
    turned = (degree + 180) % 360 - 180 if axis == 0 else degree
    if turned in (0, -180):  # The equator, Greenwich and the line opposite are on neither side.
        return f"{abs(turned):g}°"
    letters = ("E", "W") if axis == 0 else ("N", "S")
    return f"{abs(turned):g}° {letters[turned < 0]}"


def _figure(
    line: np.ndarray, way: tuple[int, int], at: float, text: str, out: float, manner: Manner
) -> tuple[Setting, float]:
    """The figure of a mark, outside the frame, and half the room it takes along it."""
    size = _FIGURE * manner.type_size()
    face = manner.faces.figures
    wide, tall = measure_setting(Setting(text, size, anchor=(0, 0), face=face))
    x, y = line[0] + (line[1] - line[0]) / np.hypot(*(line[1] - line[0])) * at
    away = out + _AWAY * size
    if way[0]:
        anchor = (float(x + way[0] * away), float(y + tall / 2))
        align = "start" if way[0] > 0 else "end"
        return Setting(text, size, anchor=anchor, align=align, face=face), tall / 2
    base = y - away if way[1] < 0 else y + away + tall
    return Setting(text, size, anchor=(float(x), float(base)), align="middle", face=face), wide / 2
