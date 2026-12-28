"""Dates along a side of a chart: a `Measure` that counts days.

Key type: `Dates`. A date is written `"1854-04-01"`, or `"1854"` for the first day of a year; a list of them, of
`datetime.date` or a `datetime64` array is taken wherever values are. Key function: `days`, any of those as days.

It reads no clock and knows no time of day: a moment is its own day, by the clock it was written from. It takes no number.

Invariants: a day is as long as the next, so a month is as wide as its days are many.
"""

from dataclasses import dataclass
from datetime import datetime
from numbers import Number
from typing import Literal

import numpy as np
import numpy.typing as npt

from pyntpot.charts.columns import read_column

type _Step = Literal["day", "week", "month", "year"]

_DAY = "datetime64[D]"
#: The days in each step a tick may take, roughly.
_STEPS: tuple[tuple[_Step, float], ...] = (
    ("day", 1.0),
    ("week", 7.0),
    ("month", 30.4),
    ("year", 365.2),
)
#: The most days that are lettered as one year.
_ONE_YEAR = 370
_MONTHS = (
    "Jan.",
    "Feb.",
    "March",
    "April",
    "May",
    "June",
    "July",
    "Aug.",
    "Sept.",
    "Oct.",
    "Nov.",
    "Dec.",
)


def days(values: npt.ArrayLike) -> np.ndarray:
    """Dates of any kind as `datetime64` days, with not-a-time for None and for an empty text.

    Raises:
        ValueError: When one is a number, which would be read as days since 1970, or is not a date.
    """
    given = read_column(values)
    if given.size and given.dtype.kind in "biufcm":
        _refuse_number(given.flat[0])
    if given.dtype.kind in "OUT":
        read = [_own_day(each) for each in given.flat]
        given = np.array(read, _DAY).reshape(given.shape)
    return given.astype(_DAY)


def _own_day(value: object) -> object:
    """A date as it is, or the day a moment falls on where it was written: numpy would move it to universal time."""
    if value != value:  # noqa: PLR0124 - only a gap is not itself
        return None
    if isinstance(value, str) and ":" in value:
        value = datetime.fromisoformat(value)
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, Number):
        _refuse_number(value)
    return value


def _refuse_number(value: object) -> None:
    """Say what a number would have been taken for."""
    raise ValueError(
        f"Dates: {value} is a number and not a date; write a year as '1910' and a day as '1910-04-01'"
    )


@dataclass(frozen=True)
class Dates:
    """The days from one date to another.

    A year is written `"1910"`, in quotes: a number is refused, since it would be counted in days from 1970. A
    `datetime` is the day it falls on by its own clock, whatever its time zone.

    Attributes:
        first: The date at the left or the foot of a panel, such as `"1854-04-01"`.
        last: The date at the right or the head.

    Raises:
        ValueError: When either is a number or not a date, or they are the same.
    """

    first: str
    last: str

    def __post_init__(self) -> None:
        """Refuse what is not a date, and a side with no length."""
        first, last = self._ends()
        if first == last:
            raise ValueError(f"Dates runs between two different days, got {self.first} twice")

    def _ends(self) -> tuple[np.datetime64, np.datetime64]:
        """The two ends as days."""
        first, last = days([self.first, self.last])
        return first, last

    def share(self, values: npt.ArrayLike) -> np.ndarray:
        """How far along the side each date is.

        Raises:
            ValueError: When a value is a number or not a date.
        """
        first, last = self._ends()
        return (days(values) - first) / (last - first)

    def value(self, shares: npt.ArrayLike) -> np.ndarray:
        """The day at each share of the side, as `datetime64`."""
        first, last = self._ends()
        length = int((last - first).astype(int))
        days = np.round(np.asarray(shares, np.float64) * length).astype(int)
        return first + days.astype("timedelta64[D]")

    def ticks(self, about: int = 8) -> tuple[str, ...]:
        """The first of each month, or of each year, week or day, whichever comes nearest to `about` ticks."""
        first, last = self._ends()
        length = abs(int((last - first).astype(int)))
        step = min(_STEPS, key=lambda held: abs(np.log(length / held[1] / max(about, 1))))
        return self.every(step[0])

    def every(self, step: Literal["day", "week", "month", "year"]) -> tuple[str, ...]:
        """The first day of every month or year, every Monday, or every day, within the ends."""
        low, high = sorted(self._ends())
        found = np.arange(low, high + np.timedelta64(1, "D"))
        if step == "week":
            found = found[(found.astype(int) + 3) % 7 == 0]
        if step in {"month", "year"}:
            unit = "datetime64[M]" if step == "month" else "datetime64[Y]"
            found = np.unique(found.astype(unit)).astype(_DAY)
        return tuple(str(day) for day in found if low <= day <= high)

    def text(self, value: float | str) -> str:
        """The year on its first day, a month on its first, and otherwise the day and the month.

        Where the side is of a year or less the first of January is a month like the others.
        """
        year, month, day = str(days(value)).rsplit("-", 2)
        if day != "01":
            return f"{int(day)} {_MONTHS[int(month) - 1]}"
        first, last = self._ends()
        one_year = abs(int((last - first).astype(int))) <= _ONE_YEAR
        return year if month == "01" and not one_year else _MONTHS[int(month) - 1]
