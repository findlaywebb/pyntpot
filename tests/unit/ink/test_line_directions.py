"""The way a drawing's lines run, read at every pixel of a part."""

import numpy as np

from pyntpot.ink.line_directions import directions_along

EVERYWHERE = np.ones((90, 120), np.float32)


def degrees_at(way: np.ndarray | None, x: int, y: int) -> float:
    """A direction in degrees, 0 to 180."""
    assert way is not None
    return float(np.degrees(way[y, x]) % 180)


def test_between_two_lines_the_nearer_counts_most() -> None:
    """Beside a level line hatching is level, beside a slope it slopes, and between it is between."""
    level = np.array([[0.0, 10.0], [120.0, 10.0]])
    slope = np.array([[0.0, 40.0], [120.0, 100.0]])
    way = directions_along([level, slope], EVERYWHERE)
    assert way is not None
    assert way.shape == EVERYWHERE.shape
    slant = np.degrees(np.arctan2(60, 120))
    assert degrees_at(way, 60, 12) < 2.0 or degrees_at(way, 60, 12) > 178.0
    assert abs(degrees_at(way, 60, 70) - slant) < 2.0
    assert 3.0 < degrees_at(way, 60, 40) < slant - 3.0


def test_a_line_drawn_backwards_says_the_same() -> None:
    """A direction has no sense: turning lines end for end changes no angle by more than a turn."""
    lines = [
        np.array([[10.0, 80.0], [50.0, 20.0], [110.0, 5.0]]),
        np.array([[0.0, 0.0], [30.0, 89.0]]),
    ]
    one = directions_along(lines, EVERYWHERE)
    two = directions_along([lines[0][::-1], lines[1]], EVERYWHERE)
    assert one is not None
    assert two is not None
    assert np.abs(np.sin(one - two)).max() < 1e-3


def test_only_lines_on_the_part_are_read() -> None:
    """A line beside the part says nothing about it, and with no line on it there is no answer."""
    part = np.zeros((90, 120), np.float32)
    part[30:60, 30:60] = 1.0
    across, down = np.array([[25.0, 45.0], [65.0, 45.0]]), np.array([[90.0, 0.0], [90.0, 90.0]])
    alone, both = directions_along([across], part), directions_along([across, down], part)
    assert alone is not None
    assert both is not None
    assert np.array_equal(alone, both)
    assert directions_along([down], part) is None
    assert directions_along([], part) is None
    assert directions_along([np.array([[40.0, 40.0], [40.0, 40.0]])], part) is None
