"""Bands that leave a place together and part on the way, each as wide as its number, as Charles Minard drew them.

A `Band` is one number and the places it goes by. Those of one colour that go by the same places first are one broad band, and it
forks where their ways part: the widths are added and shared out, and never drawn over one another. `BandTree` works out where each
lies, and gives the whole shape, a figure for each stretch, and the edges of a band that passes beneath another.

It is a helper, not a picture.
"""

import dataclasses
import functools
import math
from collections.abc import Sequence

import numpy as np
from contour_kit import level_lines
from history_kit import runs_outside

from pyntpot.ink import filled

#: Points along each stretch from one place to the next.
_FINE = 60

type Way = tuple[str, ...]


@dataclasses.dataclass(frozen=True)
class Band:
    """One number and its way: the names of the places it goes by, from the first to the last."""

    way: Way
    amount: float


@dataclasses.dataclass(frozen=True)
class Stretch:
    """Part of a band between two places: its middle line, `(n, 2)` pixels, its width, and its number."""

    way: Way
    middle: np.ndarray
    width: float
    amount: float


@dataclasses.dataclass(frozen=True)
class BandTree:
    """The bands that set out from one place.

    Attributes:
        bands: Each number and its way. All set out from the same place.
        places: Where each place is, in full-size pixels.
        px_each: How wide a band is for each one of the amount.
        bow: How far a band that goes straight to its end is bent aside at each end, in radians.
    """

    bands: Sequence[Band]
    places: dict[str, np.ndarray]
    px_each: float
    bow: float = 0.35

    @functools.cached_property
    def _ways(self) -> dict[Way, list[int]]:
        """Which bands go by each stretch, named by the way so far; those of one stretch from the left to the right."""
        order = self._ordered(self.bands[0].way[:1], range(len(self.bands)))
        ways: dict[Way, list[int]] = {}
        for n in order:
            way = self.bands[n].way
            for end in range(2, len(way) + 1):
                ways.setdefault(way[:end], []).append(n)
        return ways

    def _ordered(self, way: Way, among: Sequence[int]) -> list[int]:
        """The bands that go by a way, in the order in which they part, so that none crosses another."""
        ended = [n for n in among if self.bands[n].way == way]
        onward: dict[Way, list[int]] = {}
        for n in among:
            if n not in ended:
                onward.setdefault(self.bands[n].way[: len(way) + 1], []).append(n)
        here = self.places[way[-1]]
        ahead = here - self.places[way[-2]] if len(way) > 1 else np.array([1.0, 0.0])

        def turn(after: Way) -> float:
            x, y = self.places[after[-1]] - here
            return math.atan2(ahead[0] * y - ahead[1] * x, ahead[0] * x + ahead[1] * y)

        parts = [(turn(after), self._ordered(after, some)) for after, some in onward.items()]
        parts.append((0.0, ended))
        return [n for _, some in sorted(parts, key=lambda part: part[0]) for n in some]

    def _heading(self, way: Way) -> np.ndarray:
        """Which way a band runs as it goes by the last place of a way."""
        here = self.places[way[-1]]
        came = _unit(here - self.places[way[-2]])
        onward = [w for w in self._ways if w[:-1] == way]
        if not onward:
            return came
        weight = [sum(self.bands[n].amount for n in self._ways[w]) for w in onward]
        goes = sum(
            (
                _unit(self.places[w[-1]] - here) * much
                for w, much in zip(onward, weight, strict=True)
            ),
            np.zeros(2),
        )
        return _unit(came + goes / sum(weight))

    def _off(self, way: Way) -> dict[int, float]:
        """How far right of the middle of a stretch each of its bands lies."""
        widths = np.array([self.bands[n].amount * self.px_each for n in self._ways[way]])
        middle = np.cumsum(widths) - widths / 2 - widths.sum() / 2
        return dict(zip(self._ways[way], middle.tolist(), strict=True))

    @functools.cached_property
    def stretches(self) -> list[Stretch]:
        """Every stretch of the bands, those nearest the start first."""
        out = []
        for way, among in self._ways.items():
            start, end = self.places[way[-2]], self.places[way[-1]]
            first, last = len(way) == 2, not any(after[:-1] == way for after in self._ways)  # noqa: PLR2004 - two places
            leaves = _unit(end - start) if first else self._heading(way[:-1])
            arrives = self._heading(way)
            if first and last:
                leaves, arrives = _turned(leaves, -self.bow), _turned(arrives, self.bow)
            line = _swept(start, end, leaves, arrives)
            if not first:  # it moves over from where it lay in the band it leaves
                before, after = self._off(way[:-1]), self._off(way)
                moved = np.mean([before[n] - after[n] for n in among])
                share = np.linspace(0, 1, _FINE)
                line += _right_of(line) * (moved * (1 - share * share * (3 - 2 * share)))[:, None]
            amount = sum(self.bands[n].amount for n in among)
            out.append(Stretch(way, line, amount * self.px_each, amount))
        return out

    def shape(self, thinnest: float = 1.4) -> list[np.ndarray]:
        """The outline of all the bands as one shape: its outer edge and the edges of the gaps in it."""
        ribbons = [ribbon(each.middle, max(each.width, thinnest)) for each in self.stretches]
        every = np.concatenate(ribbons)
        low = np.floor(every.min(axis=0)) - 3
        w, h = (np.ceil(every.max(axis=0)) + 3 - low).astype(int).tolist()
        cover = np.max([filled([each - low], w=w, h=h) for each in ribbons], axis=0)
        return [line + low + 0.5 for line in level_lines(cover, 0.5) if len(line) > 8]  # noqa: PLR2004 - no specks


def ribbon(middle: np.ndarray, width: float) -> np.ndarray:
    """The outline of a band of one width about a line, cut square at its ends."""
    off = _right_of(middle) * width / 2
    return np.concatenate([middle - off, (middle + off)[::-1]])


def parted(
    outline: np.ndarray, over: Sequence[np.ndarray], size: tuple[int, int]
) -> tuple[list[np.ndarray], list[np.ndarray]]:
    """The pieces of an outline in the open, and those beneath other shapes."""
    if not len(over):
        return [outline], []
    hidden = filled(list(over), w=size[0], h=size[1]) > 0.5  # noqa: PLR2004 - half a pixel

    def under(x: np.ndarray, y: np.ndarray) -> np.ndarray:
        return hidden[y.astype(int).clip(0, size[1] - 1), x.astype(int).clip(0, size[0] - 1)]

    return runs_outside(outline, under), runs_outside(outline, lambda x, y: ~under(x, y))


def _swept(
    start: np.ndarray, end: np.ndarray, leaves: np.ndarray, arrives: np.ndarray
) -> np.ndarray:
    """A smooth curve from one place to another that leaves and arrives in given directions."""
    t = np.linspace(0, 1, _FINE)[:, None]
    far = float(np.hypot(*(end - start)))
    return (
        (2 * t**3 - 3 * t**2 + 1) * start
        + (t**3 - 2 * t**2 + t) * leaves * far
        + (3 * t**2 - 2 * t**3) * end
        + (t**3 - t**2) * arrives * far
    )


def _right_of(line: np.ndarray) -> np.ndarray:
    """The direction to the right of a line at each of its points, as it runs down the page."""
    along = np.gradient(line, axis=0)
    along /= np.maximum(np.hypot(*along.T), 1e-9)[:, None]
    return np.stack([-along[:, 1], along[:, 0]], axis=1)


def _turned(way: np.ndarray, angle: float) -> np.ndarray:
    """A direction turned to the right."""
    x, y = way
    return np.array(
        [x * math.cos(angle) - y * math.sin(angle), x * math.sin(angle) + y * math.cos(angle)]
    )


def _unit(way: np.ndarray) -> np.ndarray:
    """A direction, one pixel long."""
    return way / max(float(np.hypot(*way)), 1e-9)
