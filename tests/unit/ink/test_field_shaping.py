"""Tests for the fields made from outlines and from other fields."""

import numpy as np
import pytest

from pyntpot.ink import blurred, filled, ramp, resized

#: A square of 20 by 20 pixels, its corners on pixel corners.
_SQUARE = np.array([[10.0, 10.0], [30.0, 10.0], [30.0, 30.0], [10.0, 30.0]])


class TestFilled:
    """`filled` turns outlines into a mask."""

    def test_a_shape_covers_what_it_encloses(self):
        """The mask is 1 well inside, 0 well outside, and sums to about the outline's area."""
        mask = filled([_SQUARE], w=40, h=50)
        assert mask.shape == (50, 40)
        assert mask.dtype == np.float32
        assert mask[11:29, 11:29].min() == 1
        assert mask[:9].max() == mask[32:].max() == 0
        assert mask.sum() == pytest.approx(400, abs=20)

    def test_a_slanted_edge_is_smooth(self):
        """A pixel an edge crosses is part covered, in ninths."""
        mask = filled([np.array([[5.0, 5.0], [35.0, 12.0], [9.0, 33.0]])], w=40, h=40)
        part = mask[(mask > 0) & (mask < 1)]
        assert len(part) > 30
        assert np.allclose(part * 9, np.round(part * 9), atol=0.03)

    @pytest.mark.parametrize("way", [1, -1], ids=["same-way", "other-way"])
    def test_two_shapes_that_overlap_are_both_whole(self, way: int):
        """An overlap is covered whichever way round the second outline runs."""
        mask = filled([_SQUARE, (_SQUARE + 8)[::way]], w=50, h=50)
        assert mask[20:28, 20:28].min() == 1
        assert mask[12, 12] == mask[35, 35] == 1

    def test_a_hole_is_cut_out_of_every_shape(self):
        """A hole is bare even where two shapes lie under it."""
        mask = filled([_SQUARE, _SQUARE + 4], w=50, h=50, holes=[_SQUARE * 0.2 + 16])
        assert mask[19:21, 19:21].max() == 0
        assert mask[13, 13] == 1

    def test_no_shapes_leave_the_plate_bare(self):
        """An empty list is a mask of 0."""
        assert not filled([], w=8, h=6).any()

    @pytest.mark.parametrize(
        ("points", "message"),
        [
            ([[0.0, 0.0], [5.0, 5.0]], "shape 1 needs three points"),
            ([[0.0, 0.0, 1.0]] * 4, "shape 1 needs three points"),
            ([[0.0, 0.0], [np.nan, 5.0], [3.0, 3.0]], "shape 1 has a point that is not finite"),
        ],
        ids=["two-points", "three-columns", "nan"],
    )
    def test_an_outline_that_encloses_nothing_is_refused(
        self, points: list[list[float]], message: str
    ):
        """The message says which of the shapes it is."""
        with pytest.raises(ValueError, match=message):
            filled([_SQUARE, np.array(points)], w=40, h=40)

    def test_a_bad_hole_is_called_a_hole(self):
        """The message does not blame a shape for it."""
        with pytest.raises(ValueError, match="hole 0 needs three points"):
            filled([_SQUARE], w=40, h=40, holes=[np.zeros((2, 2))])


class TestBlurred:
    """`blurred` smooths a field."""

    def test_a_point_spreads_as_a_gaussian_would(self):
        """Its spread is the radius's, a little over, and none of it is lost."""
        dot = np.zeros((81, 81), np.float32)
        dot[40, 40] = 1.0
        soft = blurred(dot, 6)
        away = np.arange(81) - 40
        assert soft.sum() == pytest.approx(1.0, abs=1e-5)
        assert np.sqrt((soft.sum(axis=0) * away**2).sum()) == pytest.approx(6.48, abs=0.01)
        assert np.sqrt((soft.sum(axis=1) * away**2).sum()) == pytest.approx(6.48, abs=0.01)

    def test_the_edge_takes_its_own_value(self):
        """A flat field stays flat to its border."""
        assert np.allclose(blurred(np.full((9, 30), 0.7), 5), 0.7)

    def test_a_radius_too_small_to_reach_a_neighbour_copies(self):
        """Under half a pixel the field comes back as it was, and is not the array given."""
        field = np.random.default_rng(1).random((9, 9)).astype(np.float32)
        same = blurred(field, 0.49)
        assert np.array_equal(same, field)
        assert same is not field
        assert not np.array_equal(blurred(field, 0.5), field)


class TestRamp:
    """`ramp` eases between two values."""

    def test_it_rises_from_one_value_to_the_other(self):
        """0 up to the low value, a half midway, 1 from the high one, and level at both ends."""
        got = ramp(np.array([-3.0, 2.0, 2.1, 4.0, 5.9, 6.0, 9.0]), 2, 6)
        assert got == pytest.approx([0, 0, 0.00184, 0.5, 0.99816, 1, 1], abs=1e-4)
        assert got.dtype == np.float32

    def test_it_falls_when_the_low_value_is_the_higher(self):
        """Swapped ends run the other way."""
        assert ramp(np.array([0.0, 5.0, 10.0]), 10, 0) == pytest.approx([1, 0.5, 0])

    @pytest.mark.parametrize("kind", [np.uint8, np.uint16, np.int16, np.int64])
    def test_whole_numbers_are_eased_as_the_same_floats_are(self, kind: type[np.integer]):
        """A byte under the low value is 0, and does not wrap round to the top."""
        field = np.array([0, 50, 99, 150, 255], kind)
        for low, high in ((100, 200), (200, 100)):
            got = ramp(field, low, high)
            assert np.array_equal(got, ramp(field.astype(np.float64), low, high))
        assert ramp(field, 100, 200) == pytest.approx([0, 0, 0, 0.5, 1])
        heights = np.arange(0, 8849, 37)
        assert np.array_equal(ramp(heights, 10, 8000), ramp(heights.astype(float), 10, 8000))

    def test_a_step_is_refused(self):
        """Two values that are the same make no ramp."""
        with pytest.raises(ValueError, match="needs two values"):
            ramp(np.zeros(3), 1, 1)


def test_resized_keeps_a_slope_a_slope():
    """A field brought to twice the width and half the height rises as it did."""
    slope = np.tile(np.linspace(0, 1, 40, dtype=np.float32), (20, 1))
    wide = resized(slope, w=80, h=10)
    assert wide.shape == (10, 80)
    assert wide[:, 8:72] == pytest.approx(
        np.tile(np.interp(np.arange(8, 72) / 2 - 0.25, np.arange(40), slope[0]), (10, 1)), abs=0.01
    )
