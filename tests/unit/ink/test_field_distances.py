"""Tests for the distance to an edge, the distances by a line, and the way a field rises."""

import numpy as np
import pytest

from pyntpot.ink import edge_distance, filled, hatch, line_distances, rise_angle


def _middles(w: int, h: int) -> tuple[np.ndarray, np.ndarray]:
    """The x and y of each pixel's middle."""
    y, x = np.mgrid[:h, :w] + 0.5
    return x, y


def _circle(x: float, y: float, r: float) -> np.ndarray:
    """A circle's points, clockwise as the plate is looked at."""
    t = np.linspace(0, 2 * np.pi, 720, endpoint=False)
    return np.stack([x + r * np.cos(t), y + r * np.sin(t)], axis=1)


class TestEdgeDistance:
    """`edge_distance` measures from a mask's edge, inside it and outside."""

    @pytest.mark.parametrize("soft_px", [1, 20, 60], ids=["crisp", "soft", "blurred"])
    def test_a_disc_is_measured_from_its_true_edge(self, soft_px: int):
        """However soft the mask, the distance is the disc's own, over 0 inside."""
        x, y = _middles(240, 200)
        true = 70 - np.hypot(x - 120, y - 100)
        off = np.abs(edge_distance(np.clip(true / soft_px + 0.5, 0, 1)) - true)
        assert off.max() < 0.7
        assert np.percentile(off, 99) < 0.4

    def test_a_filled_outline_is_measured_from_the_outline(self):
        """The mask `filled` gives has its edge where the points are."""
        x, y = _middles(240, 200)
        off = edge_distance(filled([_circle(120, 100, 70)], w=240, h=200))
        assert np.abs(off - (70 - np.hypot(x - 120, y - 100))).max() < 0.7

    def test_a_hard_mask_has_its_edge_between_two_pixels(self):
        """The last pixel inside is a half in and the first outside a half out."""
        mask = np.zeros((30, 40))
        mask[:, 10:] = 1
        assert edge_distance(mask)[15, [0, 9, 10, 39]] == pytest.approx([-9.5, -0.5, 0.5, 29.5])

    def test_the_plates_border_is_not_an_edge(self):
        """A shape that runs off the plate is deepest at the border it runs off."""
        mask = np.zeros((30, 40))
        mask[:, 10:] = 1
        assert edge_distance(mask).argmax(axis=1) == pytest.approx(39)

    @pytest.mark.parametrize("level", [0.0, 0.4, 1.0], ids=["bare", "thin", "full"])
    def test_a_mask_with_no_edge_is_refused(self, level: float):
        """A plate all on one side of a half has nothing to measure from."""
        with pytest.raises(ValueError, match="no edge"):
            edge_distance(np.full((9, 9), level))


class TestLineDistances:
    """`line_distances` measures along a line and to each side."""

    def test_a_corner_is_measured_from_the_nearer_leg(self):
        """Down one leg and along the next, `along` counts on, and `off` is the true distance."""
        x, y = _middles(200, 160)
        by = line_distances(np.array([[30.0, 40.0], [120.0, 40.0], [120.0, 130.0]]), w=200, h=160)
        first = np.hypot(x - np.clip(x, 30, 120), y - 40)
        second = np.hypot(x - 120, y - np.clip(y, 40, 130))
        want = np.where(first < second, np.clip(x, 30, 120) - 30, 90 + np.clip(y, 40, 130) - 40)
        clear = np.abs(first - second) > 1
        assert np.abs(np.abs(by.off) - np.minimum(first, second))[clear].max() < 0.25
        assert np.abs(by.along - want)[clear].max() < 0.25

    def test_the_right_of_the_way_it_runs_is_over_0(self):
        """Along to the right and then down, the inner side is right and the outer one left."""
        by = line_distances(np.array([[30.0, 40.0], [120.0, 40.0], [120.0, 130.0]]), w=200, h=160)
        assert by.off[80, 60] > 0
        assert by.off[10, 60] < 0
        assert by.off[60, 170] < 0
        # Beyond the outer corner the nearest point is the corner, which has a side as well.
        assert (by.off[:38, 124:] < 0).all()

    def test_beyond_an_end_along_stays_there(self):
        """Behind the start it is 0, past the end the whole length, and `off` is how far."""
        by = line_distances(np.array([[30.0, 20.5], [70.0, 20.5]]), w=100, h=41)
        assert by.along[20, [5, 90]] == pytest.approx([0, 40])
        assert np.abs(by.off[20, [5, 90]]) == pytest.approx([24.5, 20.5])

    def test_a_closed_line_has_no_end(self):
        """Round a circle `along` comes to its whole length, and `off` to its radius within."""
        x, y = _middles(200, 200)
        by = line_distances(_circle(100, 100, 60), w=200, h=200, closed=True)
        away = np.hypot(x - 100, y - 100)
        assert np.abs(by.off - (60 - away)).max() < 0.25
        turn = np.mod(np.arctan2(y - 100, x - 100), 2 * np.pi) * 60
        near = np.abs(away - 60) < 30
        apart = np.mod(by.along - turn + 60 * np.pi, 120 * np.pi) - 60 * np.pi
        assert np.abs(apart[near]).max() < 0.25

    def test_an_open_circle_leaves_its_gap(self):
        """Without `closed` the last point does not join the first."""
        three = np.array([[20.0, 20.0], [80.0, 20.0], [80.0, 80.0]])
        opened, joined = (line_distances(three, w=100, h=100, closed=c) for c in (False, True))
        assert abs(opened.off[50, 50]) == pytest.approx(29.5, abs=1)
        assert abs(joined.off[50, 50]) < 1

    def test_a_point_given_twice_changes_nothing(self):
        """A repeated point has no direction of its own and is dropped."""
        once = line_distances(np.array([[10.0, 10.0], [40.0, 30.0]]), w=50, h=40)
        twice = line_distances(np.array([[10.0, 10.0], [10.0, 10.0], [40.0, 30.0]]), w=50, h=40)
        assert np.array_equal(once.off, twice.off)

    def test_a_line_that_turns_straight_back_is_finite(self):
        """At a point where the way out is the way back there is still a side."""
        by = line_distances(np.array([[10.0, 20.0], [40.0, 20.0], [15.0, 20.0]]), w=50, h=40)
        assert np.isfinite(by.off).all()
        assert np.isfinite(by.along).all()

    def test_the_part_off_the_plate_counts_toward_along(self):
        """A line that comes on 30 pixels after it starts is 30 long at the border."""
        by = line_distances(np.array([[-30.0, 10.0], [50.0, 10.0]]), w=60, h=20)
        assert by.along[9, 0] == pytest.approx(30.5, abs=0.5)

    @pytest.mark.parametrize(
        ("line", "message"),
        [
            ([[5.0, 5.0], [5.0, 5.0]], "no length"),
            ([[5.0, 5.0]], "no length"),
            ([[5.0, np.inf], [6.0, 6.0]], "not finite"),
            ([[5.0, 5.0, 5.0], [6.0, 6.0, 6.0]], "points of x and y"),
            ([[-9.0, 5.0], [-2.0, 6.0]], "off the plate"),
        ],
        ids=["one-place", "one-point", "infinite", "three-columns", "off-the-plate"],
    )
    def test_a_line_with_nothing_to_measure_is_refused(self, line: list[list[float]], message: str):
        """Each refusal says what is wrong with the line."""
        with pytest.raises(ValueError, match=message):
            line_distances(np.array(line), w=20, h=20)


class TestRiseAngle:
    """`rise_angle` points up a field."""

    def test_a_tilted_plane_rises_one_way(self):
        """On a plane it is the plane's own angle everywhere, y down."""
        x, y = _middles(60, 50)
        assert rise_angle(3 * x + 4 * y)[8:-8, 8:-8] == pytest.approx(np.arctan2(4, 3), abs=1e-3)

    def test_grain_is_smoothed_away_first(self):
        """A wider radius holds to the slope through more noise."""
        x, _ = _middles(120, 120)
        noisy = x / 20 + np.random.default_rng(1).normal(0, 0.3, (120, 120))
        fine, broad = (np.abs(rise_angle(noisy, radius_px=r)).mean() for r in (1.0, 8.0))
        assert broad < 0.2
        assert fine > 2 * broad

    def test_a_flat_field_has_no_way_and_no_strokes(self):
        """It is NaN where nothing rises, which `hatch` leaves bare."""
        angle = rise_angle(np.ones((60, 60)))
        assert np.isnan(angle).all()
        assert hatch(np.ones((60, 60), np.float32), angle=angle) == []

    @pytest.mark.parametrize("wide", [True, False], ids=["one-tall", "one-wide"])
    def test_a_strip_a_pixel_across_rises_along_itself(self, wide: bool):
        """It has no slope the other way, and one of a single pixel is flat."""
        strip = np.arange(20.0)[None, :]
        angle = rise_angle(strip if wide else strip.T)
        assert angle.ravel()[4:-4] == pytest.approx(0 if wide else np.pi / 2, abs=1e-6)
        assert np.isnan(rise_angle(np.ones((1, 1)))).all()
