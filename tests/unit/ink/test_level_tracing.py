"""A field's level lines: where they run, which way, where they start and what they keep clear of."""

import numpy as np
import pytest

from pyntpot.ink.level_tracing import level_lines


def _middles(h: int, w: int, per: int = 1) -> tuple[np.ndarray, np.ndarray]:
    """How far down and across the middle of each pixel is, with `per` pixels to a unit."""
    down, across = (np.mgrid[0 : h * per, 0 : w * per] + 0.5) / per
    return down, across


def _hill(per: int = 1) -> np.ndarray:
    """A round hill 20 high about (40, 30), falling 1 in 1."""
    down, across = _middles(60, 80, per)
    return (20 - np.hypot(across - 40, down - 30)).astype(np.float32)


def _turning(ring: np.ndarray) -> float:
    """The area inside a ring, over 0 where it runs clockwise on the paper."""
    x, y = ring.T
    return float((x[:-1] * y[1:] - x[1:] * y[:-1]).sum() / 2)


class TestRings:
    """The line round a hill or a pit."""

    def test_a_ring_lies_at_its_level(self) -> None:
        """Every point of the ring 5 up a hill of 20 is 15 from its middle, and it closes."""
        (ring,) = level_lines(_hill(), 5.0)
        assert np.hypot(*(ring - (40, 30)).T) == pytest.approx(15, abs=0.05)
        assert np.array_equal(ring[0], ring[-1])
        assert np.hypot(*np.diff(ring, axis=0).T).sum() == pytest.approx(2 * np.pi * 15, rel=0.01)

    def test_the_higher_ground_is_on_its_right(self) -> None:
        """Round a hill it runs clockwise as seen on the paper, and round a pit the other way."""
        (hill,), (pit,) = level_lines(_hill(), 5.0), level_lines(-_hill(), -5.0)
        assert _turning(hill) == pytest.approx(np.pi * 15**2, rel=0.01)
        assert _turning(pit) == pytest.approx(-np.pi * 15**2, rel=0.01)

    @pytest.mark.parametrize("per", [1, 2, 3])
    def test_it_starts_level_with_its_middle_on_the_right(self, per: int) -> None:
        """However finely the hill is sampled, the ring starts at one place, and no point is lost or repeated."""
        (ring,) = level_lines(_hill(per), 5.0)
        assert ring[0] / per == pytest.approx((55, 30), abs=0.03)
        legs = np.hypot(*np.diff(ring, axis=0).T)
        assert legs.max() < 1.5
        assert len(np.unique(ring[1:], axis=0)) == len(ring) - 1

    def test_a_ring_with_a_notch_starts_on_its_outside(self) -> None:
        """Level with the middle of a horseshoe the ring is crossed four times, and it starts at the rightmost."""
        down, across = _middles(60, 80)
        disc = 20 - np.hypot(across - 30, down - 30)
        notch = 17 - np.hypot(across - 30, down - 20)
        (ring,) = level_lines(np.minimum(disc, -notch), 0.0)
        level = ring[0, 1]
        crossings = np.count_nonzero(np.diff(np.sign(ring[:, 1] - level + 1e-9)))
        assert crossings >= 3
        assert ring[0, 0] == pytest.approx(30 + np.sqrt(20**2 - (level - 30) ** 2), abs=0.1)


class TestOpenLines:
    """A line that meets the edge, or ground that is not known."""

    def test_a_line_cuts_off_the_first_pixel(self) -> None:
        """High ground on the plate's first pixel alone has one leg across the corner, with it on the right."""
        field = np.zeros((4, 5))
        field[0, 0] = 1.0
        (line,) = level_lines(field, 0.5)
        assert line.tolist() == [[1.0, 0.5], [0.5, 1.0]]

    def test_a_line_runs_from_edge_to_edge(self) -> None:
        """On a slope that rises to the right the line goes up the paper, from the last row's middle to the first's."""
        _, across = _middles(10, 20)
        (line,) = level_lines(across, 7.25)
        assert line[:, 0] == pytest.approx(7.25)
        assert (line[0, 1], line[-1, 1]) == (9.5, 0.5)
        assert (np.diff(line[:, 1]) < 0).all()

    def test_a_hole_parts_a_line(self) -> None:
        """Where the heights are not known there is no line: two pieces are left, and no point that is not a number."""
        field = _middles(30, 20)[1].astype(np.float32)
        field[10:15, 5:9] = np.nan
        lines = level_lines(field, 7.25)
        rows = sorted((line[:, 1].min(), line[:, 1].max()) for line in lines)
        assert rows == [(0.5, 9.5), (15.5, 29.5)]

    def test_infinite_ground_is_not_known(self) -> None:
        """An infinite height parts a line as a missing one does."""
        field = _middles(30, 20)[1]
        field[12, 7] = np.inf
        assert len(level_lines(field, 7.25)) == 2


def test_lines_do_not_cross_at_a_saddle() -> None:
    """Between two high pixels that touch at a corner, each has a line of its own."""
    field = np.zeros((4, 4))
    field[1, 1] = field[2, 2] = 1.0
    rings = level_lines(field, 0.5)
    assert len(rings) == 2
    assert [_turning(ring) for ring in rings] == pytest.approx([0.5, 0.5])


def test_ground_at_the_level_is_over_it() -> None:
    """A flat top at the level itself has a line round its outer pixels' middles."""
    field = np.zeros((6, 6))
    field[1:4, 2:5] = 2.0
    (ring,) = level_lines(field, 2.0)
    assert (ring.min(0).tolist(), ring.max(0).tolist()) == ([2.5, 1.5], [4.5, 3.5])


def test_a_level_nothing_reaches_has_no_line() -> None:
    """Over the top and under the foot there is nothing to trace, and a level field is all on one side."""
    assert level_lines(_hill(), 25.0) == []
    assert level_lines(_hill(), -90.0) == []
    assert level_lines(np.full((5, 5), 3.0), 3.0) == []
