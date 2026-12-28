"""Points set along a line at a spacing: the same ones for a line that is a last bit longer."""

from collections.abc import Callable

import numpy as np
import pytest

from pyntpot.ink.line_geometry import dense, even

LEVEL = np.array([(0.0, 0.0), (150.0, 0.0)])


@pytest.mark.parametrize("set_along", [dense, even], ids=["dense", "even"])
def test_a_last_bit_more_of_a_line_sets_no_more_points_along_it(
    set_along: Callable[[np.ndarray, float], np.ndarray],
) -> None:
    """A line of a whole number of steps has as many points when rounding makes it a hair longer."""
    longer = LEVEL * (1 + 1e-15)
    assert longer[-1, 0] > LEVEL[-1, 0]
    assert set_along(longer, 1.5) == pytest.approx(set_along(LEVEL, 1.5))


@pytest.mark.parametrize("off", [-1e-12, 1e-12], ids=["just before", "just past"])
def test_a_point_of_the_line_is_not_set_down_twice(off: float) -> None:
    """A corner that is where a point would be set along the line, but for a last bit, is one point."""
    bent = np.array([(0.0, 0.0), (75.0 + off, 0.0), (75.0 + off, 75.0 - off)])
    points = dense(bent, 1.5)
    assert np.hypot(*np.diff(points, axis=0).T).min() > 1.0
    assert (points == bent[1]).all(axis=1).any()


@pytest.mark.parametrize("size", [0.0, 1e-9, 1e-7], ids=str)
def test_a_line_shorter_than_can_be_seen_is_still_set_out(size: float) -> None:
    """What is one place is a share of the step and not a length, so a tiny line has as many steps as a long one."""
    tiny = np.array([(0.0, 0.0), (size, 0.0)])
    assert len(dense(tiny, 1e-9)) == round(size / 1e-9) + 1


def test_a_dot_keeps_both_its_ends() -> None:
    """A line of no length is still a line of two points when it is set out evenly."""
    assert even(np.array([(3.0, 4.0), (3.0, 4.0)]), 1.5).tolist() == [[3.0, 4.0], [3.0, 4.0]]


@pytest.mark.parametrize("step", [0.7, 1.5, 400.0], ids=str)
def test_a_line_s_own_points_and_ends_are_kept(step: float) -> None:
    """Whatever the spacing, its corners stay and no two points are further apart than a step."""
    bent = np.array([(0.0, 0.0), (10.0, 0.0), (10.0, 7.3), (0.0, 0.0)])
    points = dense(bent, step)
    assert all((points == corner).all(axis=1).any() for corner in bent)
    assert (points[[0, -1]] == bent[[0, -1]]).all()
    assert np.hypot(*np.diff(points, axis=0).T).max() <= step + 1e-9
