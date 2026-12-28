"""A column of a table as other libraries have one: no list and no array, and an array for whoever asks."""

import numpy as np
import numpy.typing as npt


class TableColumn:
    """A column that makes an array when it is asked, as a dataframe's or a data file's does."""

    def __init__(self, values: npt.ArrayLike) -> None:
        """Keep the values, with their mask if they have one."""
        self.values = np.asanyarray(values)

    def __array__(self, dtype: npt.DTypeLike | None = None, copy: bool | None = None) -> np.ndarray:
        """The array."""
        return self.values
