"""Curves cut into segments: how many, where they end, and which way an arc turns."""

import math
from itertools import pairwise

import pytest

from pyntpot.ink.flatten import arc, cubic


class TestCubic:
    """A cubic Bezier is cut evenly, into as few pieces as the bound allows."""

    def test_the_points_are_the_curves_own(self):
        """A bend of 600 at a tolerance of 300 / 16 is cut in two, at the curve's middle."""
        points = cubic((0, 0), (0, 100), (100, 100), (100, 0), 600 * math.sqrt(2) / 32)
        assert points == [(50.0, 75.0), (100, 0)]

    def test_a_straight_curve_is_one_piece(self):
        """Control points evenly along the chord have no bend, so only the end comes back."""
        assert cubic((0, 0), (1, 1), (2, 2), (3, 3), 0.1) == [(3, 3)]

    @pytest.mark.parametrize(
        "points",
        [
            ((9, 5), (5, 5), (9, 5), (13, 5)),
            ((5, 9), (5, 5), (5, 9), (5, 13)),
            ((1, 5), (5, 5), (9, 5), (5, 5)),
            ((5, 1), (5, 5), (5, 9), (5, 5)),
        ],
        ids=["x first", "y first", "x last", "y last"],
    )
    def test_the_count_follows_the_larger_bend(self, points):
        """A largest second difference of 8, on either axis at either end, is 25 pieces at 0.01."""
        assert len(cubic(*points, 0.01)) == 25

    def test_a_curve_past_the_limit_is_refused(self):
        """A curve too long for its tolerance is an error, not a million points."""
        with pytest.raises(ValueError, match="more than 1000000 points at this tolerance"):
            cubic((0, 0), (1e15, 0), (0, 1e15), (0, 0), 0.1)

    def test_a_curve_that_is_not_finite_is_refused(self):
        """Points whose differences overflow are an error."""
        with pytest.raises(ValueError, match="a curve needs more than"):
            cubic((0, 0), (1e308, 0), (-1e308, 0), (0, 0), 0.1)


class TestArc:
    """An elliptical arc in SVG's terms: its centre is found from its ends."""

    @pytest.mark.parametrize(
        ("large", "sweep", "middle"),
        [
            (False, True, (7.0710678, -7.0710678)),
            (False, False, (2.9289322, -2.9289322)),
            (True, True, (17.0710678, -17.0710678)),
            (True, False, (-7.0710678, 7.0710678)),
        ],
        ids=["short sweep", "short back", "long sweep", "long back"],
    )
    def test_the_flags_choose_one_of_four_arcs(self, large, sweep, middle):
        """From (0, -10) to (10, 0) at radius 10, each pair of flags passes its own middle point."""
        points = arc(((0, -10), (10, 0)), (10, 10), 0, 1e-4, large=large, sweep=sweep)
        assert min(math.dist(p, middle) for p in points) < 0.05
        assert points[-1] == (10, 0)

    @pytest.mark.parametrize(
        ("large", "sweep", "length"),
        [
            (False, True, 15.708),
            (False, False, 15.708),
            (True, True, 47.124),
            (True, False, 47.124),
        ],
        ids=["short sweep", "short back", "long sweep", "long back"],
    )
    def test_an_arc_goes_round_once(self, large, sweep, length):
        """A quarter of a circle of radius 10 is 15.7 long and the rest of it 47.1, either way."""
        line = [(0, -10), *arc(((0, -10), (10, 0)), (10, 10), 0, 1e-4, large=large, sweep=sweep)]
        assert sum(math.dist(a, b) for a, b in pairwise(line)) == pytest.approx(length, abs=0.01)

    def test_a_turned_ellipse(self):
        """Half an ellipse of radii 20 and 10 turned a quarter reaches 10 along x, not 20."""
        points = arc(((0, -20), (0, 20)), (20, 10), 90, 1e-3, large=False, sweep=True)
        assert max(x for x, _ in points) == pytest.approx(10, abs=1e-2)
        assert min(x for x, _ in points) == pytest.approx(0, abs=1e-9)

    def test_short_radii_are_scaled_to_reach(self):
        """Radii too small to span the ends grow until they do, keeping their proportion."""
        points = arc(((0, 0), (40, 0)), (2, 1), 0, 1e-3, large=False, sweep=True)
        assert min(y for _, y in points) == pytest.approx(-10, abs=1e-2)

    def test_the_signs_of_the_radii_do_not_count(self):
        """Negative radii draw what positive ones do."""
        ends = ((0.0, 0.0), (10.0, 0.0))
        assert arc(ends, (-8, -6), 20, 0.1, large=False, sweep=True) == arc(
            ends, (8, 6), 20, 0.1, large=False, sweep=True
        )

    @pytest.mark.parametrize("radii", [(0, 5), (5, 0)], ids=["rx", "ry"])
    def test_a_zero_radius_is_the_chord(self, radii):
        """An arc with no width is a straight line to its end."""
        assert arc(((0, 0), (4, 0)), radii, 0, 0.1, large=True, sweep=True) == [(4, 0)]

    def test_an_arc_to_its_own_start_is_nothing(self):
        """Two ends at one point draw nothing, whatever the flags."""
        assert arc(((3, 4), (3, 4)), (5, 5), 0, 0.1, large=True, sweep=True) == []

    def test_radii_past_measure_are_the_chord(self):
        """An ellipse so large that its ends meet in its own units is a straight line."""
        assert arc(((0, 0), (1e-30, 0)), (1e300, 1e300), 0, 0.1, large=False, sweep=True) == [
            (1e-30, 0)
        ]

    def test_a_loose_tolerance_keeps_a_piece_a_quarter_turn(self):
        """Half a turn is at least two pieces, so a small circle never folds flat."""
        points = arc(((-1, 0), (1, 0)), (1, 1), 0, 100, large=False, sweep=True)
        assert points == [pytest.approx((0, -1)), (1, 0)]
