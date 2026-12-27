"""Lines that stop at what stands in their way, and the slow noise a part of a page is uneven by."""

import numpy as np
import pytest

from pyntpot.charts import Inked
from pyntpot.charts.giving_way import given_way, giving_way
from pyntpot.charts.unevenness import Window, slow_noise
from pyntpot.ink import Pen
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


def test_a_line_that_is_cut_keeps_the_width_it_had_in_each_place() -> None:
    """A line that widens from 1 to 5 and is cut from 40 to 60 of its 100 pixels has 1 to 2.6 on one side and 3.4 to 5 on the other."""
    wall = np.array([(40, 0), (60, 0), (60, 20), (40, 20)], float)
    line = Inked(
        [np.array([(0, 10), (100, 10)])], Pen(width_px=1), "exact", widths=[np.linspace(1, 5, 9)]
    )
    cut = given_way(line, [wall], [], (120, 20))
    assert [piece[:, 0].tolist() for piece in cut.lines] == [[0, 39], [60, 100]]
    assert [(wide[0], wide[-1]) for wide in cut.widths or ()] == [
        pytest.approx((1, 2.56)),
        pytest.approx((3.4, 5)),
    ]


def test_slow_noise_has_no_steps() -> None:
    """From one pixel to the next it changes by less than a thirteenth, the steepest a lump of 20 pixels can be."""
    lumps = slow_noise(Window(0, 0, 90, 90, 1.0), (20.0, 20.0), 0, "lumps")
    assert 0 <= lumps.min() < 0.2
    assert 0.8 < lumps.max() <= 1
    assert max(np.abs(np.diff(lumps, axis=axis)).max() for axis in (0, 1)) < 1.5 / 20 + 0.002
