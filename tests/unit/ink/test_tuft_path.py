"""Tests for the hand and the brush behind it: the curve, the pressure, the width and the drag."""

import dataclasses
import itertools
import math

import numpy as np
import pytest

from pyntpot.ink import BrushStroke, Dip, Tuft
from pyntpot.ink.keyed import keyed_rng
from pyntpot.ink.tuft_path import HandPath, hand_path, values_at

WIDTH = 40.0


def _path(points, step: float = 0.5, tuft: Tuft | None = None, **stroke) -> HandPath:
    """The hand along some points, with one brush and one seed: each field is that stroke's own row."""
    made = BrushStroke(
        points=points, tuft=tuft or Tuft(width_px=WIDTH), dip=stroke.pop("dip", Dip()), **stroke
    )
    way = np.asarray(points, np.float64)
    steps = math.ceil(np.hypot(*np.diff(way, axis=0).T).sum() / step) + 1
    path = hand_path([made], way[None], steps, [keyed_rng(1, "test")])
    return HandPath(*(getattr(path, field.name)[0] for field in dataclasses.fields(path)))


class TestValues:
    """What a stroke's values are between the places they are given at."""

    def test_a_number_holds_all_the_way(self):
        """One number is that number everywhere."""
        assert values_at(0.3, np.linspace(0, 1, 5)).tolist() == [0.3] * 5

    @pytest.mark.parametrize(
        "given",
        [(0.1, 0.9, 0.2), ((0, 0.1), (0.5, 0.9), (1, 0.2))],
        ids=["row", "pairs"],
    )
    def test_the_given_values_are_met(self, given):
        """A row is spread evenly, and pairs lie at their places."""
        met = values_at(given, np.array([0.0, 0.5, 1.0]))
        assert met == pytest.approx([0.1, 0.9, 0.2], abs=1e-12)

    def test_nothing_goes_past_its_neighbours(self):
        """Between two values the curve stays between them, however sharply they change."""
        knots = [(0, 0.0), (0.1, 0.05), (0.2, 1.0), (0.8, 1.0), (0.85, 0.1), (1, 0.12)]
        for (a, low), (b, high) in itertools.pairwise(knots):
            got = values_at(knots, np.linspace(a, b, 50))
            assert got.min() >= min(low, high) - 1e-12
            assert got.max() <= max(low, high) + 1e-12
            assert (np.diff(got) * np.sign(high - low) >= -1e-12).all()

    def test_a_steady_rise_is_a_straight_line(self):
        """Values on a line are read as that line."""
        at = np.linspace(0, 1, 21)
        assert values_at((0.2, 0.4, 0.6, 0.8), at) == pytest.approx(0.2 + 0.6 * at, abs=1e-9)


class TestLine:
    """Where the hand goes."""

    def test_it_passes_near_every_point_and_ends_at_the_last(self):
        """The curve goes through its points, less a hand's unsteadiness of a pixel or so."""
        points = [(0, 0), (120, 10), (130, 60), (400, 90), (410, 300)]
        at = _path(points).at
        away = [np.hypot(*(at - p).T).min() for p in points]
        assert max(away) < 1.2
        assert np.hypot(*(at[-1] - points[-1])) < 1.2

    def test_points_unevenly_spaced_make_no_loop(self):
        """Two points close together between two far apart leave a line that never turns back."""
        points = [(0, 0), (200, 0), (205, 6), (400, 6)]
        assert (np.diff(_path(points).at[:, 0]) > 0).all()

    def test_it_is_sampled_evenly(self):
        """Steps along the stroke are of one length, about the one its points were spaced for."""
        run = _path([(0, 0), (30, 90), (200, 20)], step=0.7).run
        assert np.diff(run) == pytest.approx(run[1], abs=1e-9)
        assert run[1] == pytest.approx(0.7, rel=0.05)

    def test_strokes_worked_together_are_as_they_are_alone(self):
        """Two hands sampled at once go where each goes by itself, whatever the other does."""
        ways = np.array([[(0, 0), (30, 90), (200, 20)], [(5, 5), (60, 5), (90, 200)]], float)
        made = [
            BrushStroke(points=way, tuft=Tuft(width_px=width), dip=Dip(), press=press, lean=lean)
            for way, width, press, lean in zip(
                ways, (40, 9), ((0.1, 1), 0.7), (0, 0.5), strict=True
            )
        ]
        both = hand_path(made, ways, 300, [keyed_rng(1, "a"), keyed_rng(1, "b")])
        for one, name in enumerate("ab"):
            alone = hand_path([made[one]], ways[one : one + 1], 300, [keyed_rng(1, name)])
            for field in dataclasses.fields(alone):
                got, want = getattr(both, field.name)[one], getattr(alone, field.name)[0]
                assert got == pytest.approx(want, abs=1e-6)


class TestWidth:
    """How wide the brush lies at a pressure."""

    @pytest.mark.parametrize("press", [0.25, 0.5, 1.0])
    def test_a_new_brush_follows_the_pressure(self, press):
        """With no split hairs the width is close to the pressure's own share of the full width."""
        path = _path([(0, 0), (300, 0)], tuft=Tuft(width_px=WIDTH, split=0.0), press=press)
        assert 2 * path.half.mean() == pytest.approx(WIDTH * press**0.9, rel=0.05)

    def test_a_split_brush_keeps_its_width_as_it_lifts(self):
        """At a quarter of the pressure an old, dry brush is over half again as wide as a new one."""
        widths = [
            _path(
                [(0, 0), (300, 0)],
                tuft=Tuft(width_px=WIDTH, split=split),
                dip=Dip(wet=0.2),
                press=0.25,
            ).half.mean()
            for split in (0.0, 0.9)
        ]
        assert widths[1] > 1.5 * widths[0]

    def test_the_lightest_touch_is_a_hairline(self):
        """A brush that barely touches is 1.3 pixels wide, and one off the paper is nothing."""
        press = ((0, 0.0), (0.4, 0.0), (0.6, 0.02), (1, 0.02))
        path = _path([(0, 0), (300, 0)], tuft=Tuft(width_px=WIDTH, split=0.0), press=press)
        assert 2 * path.half[-5:] == pytest.approx(1.3, rel=0.07)
        assert path.half[5] == 0

    def test_a_fine_brush_that_touches_at_all_draws_a_hairline(self):
        """From a pressure of 0.02 a 4-pixel brush is 1.3 pixels wide, and below that it thins to nothing."""
        for press, wide in ((0.05, 1.3), (0.02, 1.3), (0.01, 0.65), (0.0, 0.0)):
            path = _path([(0, 0), (60, 0)], tuft=Tuft(width_px=4, split=0.0), press=press)
            assert 2 * path.half.mean() == pytest.approx(wide, rel=0.06)

    def test_a_lifting_brush_has_nothing_in_front_of_the_hand(self):
        """The root of the hairs goes back with the pressure though the hairs stand apart."""
        path = _path([(0, 0), (300, 0)], tuft=Tuft(width_px=WIDTH, split=1.0), press=(1.0, 0.02))
        assert path.front[-1] < 0.5
        assert path.half[-1] > 3 * path.front[-1]


class TestDrag:
    """The tip dragged behind the hand."""

    def test_a_turn_dies_away_as_a_tractrix(self):
        """After a square turn the tangent of half the angle falls by the distance over the trail."""
        tuft = Tuft(width_px=WIDTH, length=1.5)
        points = [(0, 0), (299.9, 0), (300, 0), (300, 0.1), (300, 300)]
        path = _path(points, step=0.2, tuft=tuft)
        turned = path.run - 300.0
        trail = path.trail.mean()
        after = (turned > 0.1 * trail) & (turned < 1.5 * trail)
        # Down the page the tip should lie straight up; the angle is how far it still is from that.
        off = np.arccos(np.clip(-path.axis[after, 1], -1, 1))
        halved = np.tan(off / 2)
        want = math.tan(math.pi / 4) * np.exp(-turned[after] / trail)
        assert halved == pytest.approx(want, abs=0.06)

    @pytest.mark.parametrize("turn", [0.0, 0.9, -1.5], ids=["level", "down", "up"])
    def test_the_tip_trails_straight_behind_on_a_straight_line(self, turn):
        """From the first step it points back along the stroke, at 0.8 of the brush's length."""
        ahead = np.array([math.cos(turn), math.sin(turn)])
        path = _path([(0, 0), 300 * ahead], tuft=Tuft(width_px=WIDTH, length=1.5))
        assert (path.axis @ ahead).max() < -0.99
        assert path.trail.mean() == pytest.approx(0.8 * 1.5 * WIDTH, rel=0.05)

    @pytest.mark.parametrize(("lean", "side"), [(1.0, -1.0), (-1.0, 1.0)])
    def test_leaning_lays_the_brush_across_the_stroke(self, lean, side):
        """Going right, a lean of 1 lays the tip up the page, on the left, and -1 lays it down."""
        path = _path([(0, 0), (300, 0)], lean=lean)
        assert path.axis[:, 1] * side == pytest.approx(1.0, abs=0.01)

    def test_a_hidden_end_tucks_the_tip_under(self):
        """The trail is a third as long at a hidden start and grows back within a brush's width."""
        shown, tucked = (
            _path([(0, 0), (300, 0)], hidden=(hidden, False)).trail for hidden in (False, True)
        )
        assert tucked[0] == pytest.approx(0.35 * shown[0])
        assert tucked[100:] == pytest.approx(shown[100:])
        ended = _path([(0, 0), (300, 0)], hidden=(False, True)).trail
        assert ended[-1] == pytest.approx(0.35 * shown[-1])
        assert ended[:-100] == pytest.approx(shown[:-100])
