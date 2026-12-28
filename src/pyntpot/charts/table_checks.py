"""What a part asks of the table it is given, and how it says what is wrong with it.

Key functions: `numbers`, a column as an array with NaN for a gap; `as_long_as`, columns of one length; `not_empty`, a
column with a row in it; `all_there`, a column of numbers with no gap; `none_missing`, the same of places on a measure, which may be dates; `among`, what is picked
out of a column is in it; `on_the_side`, no value past an end of its measure.

Every message names the part, the row, the value and what the value should have been.
"""

from collections.abc import Collection, Sequence, Sized

import numpy as np
import numpy.typing as npt

from pyntpot.charts.columns import read_column
from pyntpot.charts.measures import Measure

#: How far past its end a value may be, as a share of the side: a rounding error's worth.
_SLACK = 1e-9


def numbers(values: npt.ArrayLike | Sequence[float | None]) -> np.ndarray:
    """A column of numbers, with NaN where there is None."""
    return np.atleast_1d(read_column(values, np.float64))


def as_long_as(part: str, **columns: Sized) -> None:
    """Refuse columns that are not all as long as the first.

    Raises:
        ValueError: When one is not; the message gives each one's length.
    """
    lengths = {name: len(column) for name, column in columns.items()}
    if len(set(lengths.values())) > 1:
        told = ", ".join(f"{name} has {length}" for name, length in lengths.items())
        raise ValueError(f"{part}: every row needs one of each, and {told}")


def not_empty(part: str, column: str, values: Sized) -> None:
    """Refuse a column with no rows, which would leave an empty chart and no word of why.

    Raises:
        ValueError: When there are none.
    """
    if not len(values):
        raise ValueError(
            f"{part}: {column} is empty, and there is a row or more: leave the part out"
        )


def all_there(part: str, column: str, values: npt.ArrayLike) -> None:
    """Refuse a column with a gap in it, for a part that can leave none.

    Raises:
        ValueError: When a value, or one of a row's values, is missing or not finite; the message names the row.
    """
    given = np.atleast_1d(read_column(values, np.float64))
    gaps = np.flatnonzero(~np.isfinite(given).reshape(len(given), -1).all(axis=1))
    if len(gaps):
        row = int(gaps[0])
        raise ValueError(
            f"{part}: row {row} of {column} is {given[row].tolist()}, and none may be missing"
        )


def none_missing(part: str, column: str, values: npt.ArrayLike, measure: Measure) -> None:
    """Refuse a gap in a column of places, since what stands nowhere would be left out.

    Raises:
        ValueError: When there is one; the message names the row.
    """
    share = np.atleast_1d(measure.share(np.atleast_1d(read_column(values))))
    missing = np.flatnonzero(np.isnan(share))
    if len(missing):
        raise ValueError(
            f"{part}: row {missing[0]} of {column} is missing, and it says where the row stands: "
            "give it, or leave the row out"
        )


def among(part: str, how: str, picked: Collection[object], values: Collection[object]) -> None:
    """Refuse a value picked out of some that they do not have, which would be left out.

    Args:
        part: The part's name.
        how: What the picked ones are, such as `"large"`.
        picked: Those picked out.
        values: All there are.

    Raises:
        ValueError: When one is not there; the message names it.
    """
    strange = [value for value in picked if value not in values]
    if strange:
        raise ValueError(
            f"{part}: {strange[0]} is {how}, and is not one of the values given: add it to them, written alike"
        )


def on_the_side(part: str, column: str, values: npt.ArrayLike, measure: Measure) -> None:
    """Refuse a value past an end of its measure. A gap is let by.

    Raises:
        ValueError: When one is; the message names the row, the value and the two ends.
    """
    given = np.atleast_1d(read_column(values))
    share = np.atleast_1d(measure.share(given))
    past = np.flatnonzero((share < -_SLACK) | (share > 1 + _SLACK))
    if len(past):
        row, (first, last) = int(past[0]), measure.value([0.0, 1.0])
        raise ValueError(
            f"{part}: row {row} of {column} is {given[row]}, and the panel runs from {first} to {last}"
        )
