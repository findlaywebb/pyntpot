"""Dates along a side of a chart: a `Measure` that counts days.

Key type: `Dates`. A date is written `"1854-04-01"`; a list of them, of `datetime.date` or a `datetime64` array is
taken wherever values are.

It reads no clock and knows no time of day.

Invariants: a day is as long as the next, so a month is as wide as its days are many.
"""

from dataclasses import dataclass
from typing import Literal

import numpy as np
import numpy.typing as npt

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


@dataclass(frozen=True)
class Dates:
    """The days from one date to another.

    Attributes:
        first: The date at the left or the foot of a panel, such as `"1854-04-01"`.
        last: The date at the right or the head.

    Raises:
        ValueError: When either is not a date, or they are the same.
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
        return np.datetime64(self.first, "D"), np.datetime64(self.last, "D")

    def share(self, values: npt.ArrayLike) -> np.ndarray:
        """How far along the side each date is."""
        first, last = self._ends()
        return (np.asarray(values, _DAY) - first) / (last - first)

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
        year, month, day = str(np.datetime64(str(value), "D")).rsplit("-", 2)
        if day != "01":
            return f"{int(day)} {_MONTHS[int(month) - 1]}"
        first, last = self._ends()
        one_year = abs(int((last - first).astype(int))) <= _ONE_YEAR
        return year if month == "01" and not one_year else _MONTHS[int(month) - 1]
