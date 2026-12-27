"""A line without the points that say nothing."""

import math

import numpy as np
import pytest

from pyntpot.ink import Looseness, redraw_line
from pyntpot.ink.line_geometry import thinned


class TestThinned:
    """Which points of a line are kept."""

    @pytest.mark.parametrize(
        ("line", "kept"),
        [
            ([[0, 0], [1, 0], [2, 0], [3, 0]], [0, 3]),
            ([[0, 0], [0, 2], [0, 1]], [0, 1, 2]),
            ([[0, 0], [5, 0], [5, 5], [2, 5], [0, 5], [0, 0]], [0, 1, 2, 4, 5]),
            ([[0, 0], [2, 0.05], [4, 0]], [0, 2]),
            ([[0, 0], [2, 0.2], [4, 0]], [0, 1, 2]),
            ([[0, 0], [9, 9]], [0, 1]),
            ([[4, 4]], [0]),
            ([[4, 4], [4, 4], [4, 4]], [0, 2]),
        ],
        ids=["straight", "turned back", "ring", "near", "far", "two", "one", "one place"],
    )
    def test_by_how_far_each_is_from_the_line_without_it(
        self, line: list[list[float]], kept: list[int]
    ) -> None:
        """At a tolerance of a tenth; the first and the last are always there."""
        points = np.array(line, float)
        assert np.array_equal(thinned(points, 0.1), points[kept])

    def test_a_circle_is_as_near_as_was_asked(self) -> None:
        """A looser tolerance keeps fewer, and the pieces bow no further off than it."""
        around = np.linspace(0, 2 * math.pi, 721)
        circle = 100 * np.column_stack([np.cos(around), np.sin(around)])
        near, loose = thinned(circle, 0.1), thinned(circle, 2.0)
        assert len(loose) < len(near) / 3 < len(circle) / 10
        for line, tolerance in ((near, 0.1), (loose, 2.0)):
            middles = (line[1:] + line[:-1]) / 2
            assert 0 < 100 - np.hypot(*middles.T).min() <= tolerance * 1.01


def test_a_hand_that_turns_back_reaches_the_tip() -> None:
    """A line that goes out and comes back over itself is as long when its details are left out."""
    out = np.column_stack([np.linspace(0, 80, 41), np.zeros(41)])
    line = np.concatenate([out, out[-2:19:-1]])
    (drawn,) = redraw_line(line, Looseness(simplify_px=1.0))
    assert drawn[:, 0].max() == pytest.approx(80)
    assert drawn[-1].tolist() == [40, 0]
