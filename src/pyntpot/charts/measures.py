"""Measures: where a number, a date or a name falls along a side of a chart.

Key types: `Measure`, what every one of them can do; `Linear`, equal steps for equal amounts; `Log`, equal
steps for equal ratios; `Categories`, a place for each name. `Dates` is in its own module.

A measure works in shares of the side: 0 at its first value and 1 at its last. It knows nothing of pixels, which
are a `Panel`'s, and nothing of the sheet's `scale`, which is a proof's size.

Invariants: a measure is frozen; `value` undoes `share`; a value past either end has a share under 0 or over 1 and is
not clipped; ticks lie within the ends.
"""

import math
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Protocol

import numpy as np
import numpy.typing as npt

from pyntpot.charts.columns import read_column

#: The steps a round tick may be, as a share of a power of ten.
_QUARTER = 2.5
_ROUND_STEPS = (1.0, 2.0, _QUARTER, 5.0, 10.0)
#: What a rounding error may put a tick past the end of its measure, as a share of a step.
_SLACK = 1e-6
#: From here a number has commas in it; a year has none.
_LONG = 10_000
#: How many places a figure has after its point at the most, or how many figures, where it is under a thousandth.
_PLACES, _FINE = 6, 1e-3
#: How many places a tick is rounded to, or how many figures where it is so small that those would lose it.
_EXACT, _FIGURES = 12, 6


class Measure(Protocol):
    """What says where along a side a value falls. Anything with these four methods is one."""

    def share(self, values: npt.ArrayLike) -> np.ndarray:
        """How far along the side each value is, 0 at the first and 1 at the last."""
        ...

    def value(self, shares: npt.ArrayLike) -> np.ndarray:
        """The value at each share of the side."""
        ...

    def ticks(self, about: int = 8) -> tuple[float | str, ...]:
        """Round values to rule and figure, about as many as asked for."""
        ...

    def text(self, value: float | str) -> str:
        """A value as it is lettered."""
        ...


@dataclass(frozen=True)
class Linear:
    """Equal steps for equal amounts, from `first` to `last`; a side that counts down has the larger first.

    Attributes:
        first: The value at the left or the foot of a panel.
        last: The value at the right or the head.

    Raises:
        ValueError: When the two are the same, or are not finite.
    """

    first: float
    last: float

    def __post_init__(self) -> None:
        """Refuse a side with no length."""
        _checked_ends(self.first, self.last)

    def share(self, values: npt.ArrayLike) -> np.ndarray:
        """How far along the side each value is."""
        return (read_column(values, np.float64) - self.first) / (self.last - self.first)

    def value(self, shares: npt.ArrayLike) -> np.ndarray:
        """The value at each share of the side."""
        return self.first + np.asarray(shares, np.float64) * (self.last - self.first)

    def ticks(self, about: int = 8) -> tuple[float, ...]:
        """Round values, 1, 2 or 5 times a power of ten apart, or 25 times one from there up."""
        rough = abs(self.last - self.first) / max(about, 1)
        power = 10.0 ** math.floor(math.log10(rough))
        # Halves are awkward to read: 25 is a round step, and 2.5 is not.
        round_ones = [s * power for s in _ROUND_STEPS if (s * power).is_integer() or s != _QUARTER]
        return self.every(min(round_ones, key=lambda step: abs(math.log(step / rough))))

    def every(self, step: float) -> tuple[float, ...]:
        """Every multiple of a step that lies on the side.

        Raises:
            ValueError: When the step is not over 0.
        """
        if not 0 < step < math.inf:
            raise ValueError(f"a step is over 0, got {step}")
        low, high = sorted((self.first, self.last))
        first, last = math.ceil(low / step - _SLACK), math.floor(high / step + _SLACK)
        # Rounded, so that three steps of 0.1 are 0.3.
        places = max(_EXACT, _FIGURES - math.floor(math.log10(step)))
        return tuple(round(n * step, places) for n in range(first, last + 1))

    def text(self, value: float | str) -> str:
        """The figure, with commas in it from ten thousand up, so that a year has none.

        It has six places at the most, or more on a side shorter than a thousandth.
        """
        return figure_text(value, among=abs(self.last - self.first))


@dataclass(frozen=True)
class Log:
    """Equal steps for equal ratios: from 1 to 10 is as far as from 10 to 100.

    Attributes:
        first: The value at the left or the foot of a panel, over 0.
        last: The value at the right or the head, over 0.

    Raises:
        ValueError: When the two are the same, or either is not over 0.
    """

    first: float
    last: float

    def __post_init__(self) -> None:
        """Refuse a side with no length, and one that reaches 0."""
        _checked_ends(self.first, self.last)
        if min(self.first, self.last) <= 0:
            raise ValueError(f"a Log runs between numbers over 0, got {self.first} and {self.last}")

    def share(self, values: npt.ArrayLike) -> np.ndarray:
        """How far along the side each value is.

        Raises:
            ValueError: When a value is 0 or under, which is nowhere on the side.
        """
        given = read_column(values, np.float64)
        if (given <= 0).any():
            raise ValueError("a Log has no place for 0 or for a number under it")
        return np.log(given / self.first) / math.log(self.last / self.first)

    def value(self, shares: npt.ArrayLike) -> np.ndarray:
        """The value at each share of the side."""
        return self.first * (self.last / self.first) ** np.asarray(shares, np.float64)

    def ticks(self, about: int = 8) -> tuple[float, ...]:
        """1, 2 and 5 in every power of ten, or the powers alone where those would be too many."""
        low, high = sorted((self.first, self.last))
        powers = range(math.floor(math.log10(low)), math.ceil(math.log10(high)) + 1)
        finer = (1.0,) if len(powers) > about / 2 else (1.0, 2.0, 5.0)
        found = [round(m * 10.0**p, max(_EXACT, _FIGURES - p)) for p in powers for m in finer]
        near = 1 + _SLACK
        return tuple(v for v in found if low / near <= v <= high * near)

    def text(self, value: float | str) -> str:
        """The figure, as `Linear` letters it."""
        return figure_text(value)


@dataclass(frozen=True)
class Categories:
    """A place for each name, all as wide, in the order given.

    A name's own place is its middle. Bars on a measure of names stand in these places.

    Attributes:
        names: The names, each once.

    Raises:
        ValueError: When there are none, or one comes twice.
    """

    names: Sequence[str]

    def __post_init__(self) -> None:
        """Keep the names as a tuple, and refuse none or one that comes twice."""
        names = tuple(self.names)
        if not names or len(set(names)) < len(names):
            raise ValueError(f"Categories takes names, each once, got {names}")
        object.__setattr__(self, "names", names)

    def share(self, values: npt.ArrayLike) -> np.ndarray:
        """The middle of each name's place.

        Raises:
            ValueError: When a name is not one of these.
        """
        given = np.atleast_1d(read_column(values, str))
        place = {name: n for n, name in enumerate(self.names)}
        strange = [str(name) for name in given if str(name) not in place]
        if strange:
            raise ValueError(f"{strange[0]!r} is not one of the names {tuple(self.names)}")
        return (np.array([place[str(name)] for name in given]) + 0.5) / len(self.names)

    def value(self, shares: npt.ArrayLike) -> np.ndarray:
        """The name whose place each share lies in; past an end, the last one there."""
        count = len(self.names)
        at = np.clip(np.floor(np.asarray(shares, np.float64) * count), 0, count - 1)
        return np.asarray(self.names)[at.astype(int)]

    def ticks(self, about: int = 0) -> tuple[str, ...]:
        """Every name, however many are asked for."""
        return tuple(self.names)

    def text(self, value: float | str) -> str:
        """The name."""
        return str(value)


def figure_text(value: float | str, *, among: float | None = None) -> str:
    """A number as it is lettered: no exponent, no trailing noughts, commas from ten thousand up.

    It has six places at the most. A number under a thousandth has six figures instead, so that none that is over 0
    is lettered 0.

    Args:
        value: The number; a text is lettered as it is.
        among: How large the numbers it is one of are, such as the length of its side: what is as nothing beside
            that is 0. None is the number's own size.
    """
    if isinstance(value, str):
        return value
    size = abs(value) if among is None else among
    places = _FIGURES - 1 - math.floor(math.log10(size)) if 0 < size < _FINE else _PLACES
    comma = "," if abs(value) >= _LONG else ""
    text = f"{value:{comma}.{places}f}".rstrip("0").rstrip(".")
    return "0" if text == "-0" else text


def _checked_ends(first: float, last: float) -> None:
    """Refuse two ends that are the same or not finite."""
    if not (math.isfinite(first) and math.isfinite(last)) or first == last:
        raise ValueError(f"a measure runs between two different numbers, got {first} and {last}")
