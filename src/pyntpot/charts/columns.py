"""A column of a table as an array, whatever holds it: a list, an array, an array with a mask, or a dataframe's own column.

Key functions: `read_column`; `read_names`, the same for a column of names, as a list.

It draws nothing and refuses nothing: whether a part may have a gap in a column is that part's to say.

Invariants: what a mask covers is a gap, as `None` in a list is, and the number under it is never read.
"""

from collections.abc import KeysView, ValuesView

import numpy as np
import numpy.typing as npt

#: What a gap is, by the kind of an array: no date, no span of days, a thing that is not there, a text with nothing in it.
_GAPS: dict[str, str | bytes | None] = {
    "M": "NaT",
    "m": "NaT",
    "O": None,
    "U": "",
    "S": b"",
    "T": "",
}


def read_column(values: object, dtype: npt.DTypeLike | None = None) -> np.ndarray:
    """Values as an array, with a gap in each place that is masked: NaN among numbers, and no date among dates.

    Args:
        values: The values, in one row or in several, any of which may be masked.
        dtype: What the array is to be of; None is what the values are, or `float` where there is a gap in whole numbers.
    """
    return np.asarray(_unmasked(values), dtype)


def read_names(values: object) -> list[str]:
    """Names as a list, one for each row, and empty for a gap: none where there are no names at all.

    Args:
        values: The names. In a list they are as they were.
    """
    if isinstance(values, list | tuple | str):
        return list(values)
    return ["" if name is None else str(name) for name in np.atleast_1d(read_column(values))]


def _unmasked(values: object) -> object:
    """Values with no mask among them, of one array or of those in a list, or in a mapping's own view of its keys or values."""
    if isinstance(values, KeysView | ValuesView):
        return list(values)
    if isinstance(values, list | tuple):
        masked = any(isinstance(each, np.ma.MaskedArray) for each in values)
        return [_unmasked(each) for each in values] if masked else values
    # Asked in this way a dataframe's column, or a file's, gives its mask with its numbers.
    given = np.asanyarray(values)
    if not isinstance(given, np.ma.MaskedArray):
        return given
    held, mask = np.ma.getdata(given), np.ma.getmaskarray(given)
    if not mask.any():
        return held
    kind = held.dtype.kind
    out = held.astype(np.float64 if kind in "biu" else held.dtype)
    out[mask] = _GAPS.get(kind, np.nan)
    return out
