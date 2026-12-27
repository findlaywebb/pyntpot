"""What the painting functions ask of a number or a field before they paint with it.

Key function: `checked`, which refuses a strength, a mask or a length that means nothing and
hands back the rest.

It changes no value: a number comes back as it was given and an array as `float32`.
"""

from typing import overload

import numpy as np

from pyntpot.ink.noise import F32


@overload
def checked(name: str, value: float, shape: tuple[int, int] | None = None) -> float: ...
@overload
def checked(name: str, value: np.ndarray, shape: tuple[int, int] | None = None) -> np.ndarray: ...
def checked(
    name: str, value: float | np.ndarray, shape: tuple[int, int] | None = None
) -> float | np.ndarray:
    """A number or a field that is finite and not negative, or a refusal that names it.

    Args:
        name: What the caller calls it, for the message.
        value: A number, or an array.
        shape: The sheet's rows and columns, which an array has to match; no
            shape is asked of it when this is not given.

    Returns:
        The number as it was given, or the array as `float32`.

    Raises:
        ValueError: When the array is not the sheet's shape, or a value is not
            finite or is under 0.
    """
    field = np.asarray(value)
    if shape is not None and field.ndim and field.shape != shape:
        raise ValueError(f"{name} has shape {field.shape}, and the sheet is {shape}")
    if not np.isfinite(field).all():
        raise ValueError(f"{name} has a value that is not finite")
    if (field < 0).any():
        raise ValueError(f"{name} has a value under 0")
    return field.astype(F32, copy=False) if field.ndim else value
