"""Lines that stop at what stands in their way, and the slow noise a part of a page is uneven by."""

import numpy as np
import pytest

from pyntpot.charts.giving_way import giving_way
from pyntpot.charts.unevenness import Window, slow_noise
from pyntpot.letters import Setting


@pytest.mark.parametrize(
    ("level", "pieces"),
    [(100 - 60, 1), (100 - 34, 2), (100 - 15, 2), (100 + 6, 2), (100 + 40, 1)],
    ids=["well-over", "over-the-capitals", "through", "at-the-tails", "well-under"],
)
def test_a_line_stops_at_a_name_set_along_another(level, pieces) -> None:
    """A name 40 pixels high on a level path clears the paper from just over its capitals to under its tails."""
    name = Setting("Severn", 40, path=np.array([[100, 100], [300, 100]]), align="start")
    line = np.array([[20, level], [500, level]])
    assert len(giving_way([line], [], [name], (520, 200))) == pieces


def test_slow_noise_has_no_steps() -> None:
    """From one pixel to the next it changes by less than a thirteenth, the steepest a lump of 20 pixels can be."""
    lumps = slow_noise(Window(0, 0, 90, 90, 1.0), (20.0, 20.0), 0, "lumps")
    assert 0 <= lumps.min() < 0.2
    assert 0.8 < lumps.max() <= 1
    assert max(np.abs(np.diff(lumps, axis=axis)).max() for axis in (0, 1)) < 1.5 / 20 + 0.002
