"""One line drawn again: each fault on its own, and what a line keeps through all of them."""

import dataclasses
import itertools
from collections.abc import Callable

import numpy as np
import pytest

from pyntpot.ink.line_geometry import corners, run_along
from pyntpot.ink.line_redrawing import Looseness, redraw_line

STRAIGHT = np.array([[20.0, 40.0], [420.0, 40.0]])
SQUARE = np.array([[50.0, 50.0], [250.0, 50.0], [250.0, 250.0], [50.0, 250.0], [50.0, 50.0]])
TURN = np.linspace(0.0, 2 * np.pi, 121)
CIRCLE = 150 + 80 * np.stack([np.cos(TURN), np.sin(TURN)], axis=1)
CIRCLE[-1] = CIRCLE[0]


def length(line: np.ndarray) -> float:
    """How long a line is."""
    return float(run_along(line)[-1])


def off(line: np.ndarray, how: Looseness, seed: int) -> np.ndarray:
    """How far to the side a redrawn level line strays, between its ends."""
    drawn = redraw_line(line, how, seed=seed)[0]
    return (drawn[:, 1] - line[0, 1])[(drawn[:, 0] > 70) & (drawn[:, 0] < 370)]


class TestNothingAsked:
    """A line nobody loosened."""

    @pytest.mark.parametrize(
        "line", [STRAIGHT, SQUARE, CIRCLE], ids=["straight", "square", "circle"]
    )
    def test_a_line_comes_back_as_it_was(self, line: np.ndarray) -> None:
        """With every amount at 0 there is one stroke, and it is the line to the last bit."""
        (drawn,) = redraw_line(line, Looseness(), seed=5)
        assert np.array_equal(drawn, line)
        assert drawn is not line

    def test_what_is_not_a_line_is_refused(self) -> None:
        """Points of the wrong shape and a point at infinity are named as the fault."""
        with pytest.raises(ValueError, match=r"\(n, 2\) points, got an array of shape \(3,\)"):
            redraw_line([1.0, 2.0, 3.0], Looseness())
        with pytest.raises(ValueError, match="not finite"):
            redraw_line([[0.0, 0.0], [np.inf, 1.0]], Looseness())

    @pytest.mark.parametrize(
        ("how", "fault"),
        [
            ({"sway_px": -1.0}, "sway_px is a number of 0 or more, got -1.0"),
            ({"ends_px": float("nan")}, "ends_px is a number of 0 or more"),
            ({"tremor_cell_px": 0.0}, "tremor_cell_px is over 0"),
            ({"sway_cell_px": 0.0}, "sway_cell_px is over 0"),
            ({"again": 1.5}, "again is a share of the strokes, 0 to 1, got 1.5"),
        ],
        ids=["negative", "not-a-number", "tremor-cell", "sway-cell", "share"],
    )
    def test_an_amount_that_means_nothing_is_refused(
        self, how: dict[str, float], fault: str
    ) -> None:
        """A setting out of its range is refused by name when it is made."""
        with pytest.raises(ValueError, match=fault):
            Looseness(**how)


class TestSwayAndTremor:
    """How far a line strays, and how quickly it comes back."""

    @pytest.mark.parametrize("field", ["sway", "tremor"], ids=["sway", "tremor"])
    def test_the_amount_is_the_root_mean_square(self, field: str) -> None:
        """Over many lines the stray is the pixels asked for, within a tenth, and centred."""
        how = Looseness(**{f"{field}_px": 2.0, f"{field}_cell_px": 40.0})
        every = np.concatenate([off(STRAIGHT, how, seed) for seed in range(80)])
        assert np.sqrt((every**2).mean()) == pytest.approx(2.0, rel=0.1)
        assert abs(every.mean()) < 0.2
        assert np.abs(every).max() < 2.0 * 3.7

    def test_tremor_turns_back_sooner_than_sway(self) -> None:
        """At the cells they start with, a tremor crosses the line many times as often as a sway."""
        crossed = [
            sum(int((np.diff(np.sign(off(STRAIGHT, how, seed))) != 0).sum()) for seed in range(20))
            for how in (Looseness(sway_px=1.0), Looseness(tremor_px=1.0))
        ]
        assert crossed[1] > 5 * crossed[0] > 0

    def test_an_open_line_keeps_its_ends(self) -> None:
        """However far it strays between them, it starts and stops where it did."""
        (drawn,) = redraw_line(STRAIGHT, Looseness(sway_px=6.0), seed=2)
        assert np.array_equal(drawn[[0, -1]], STRAIGHT)
        assert np.abs(drawn[1:3, 1] - 40.0).max() < 0.2

    def test_a_closed_line_stays_closed_and_strays_where_it_closes(self) -> None:
        """A ring ends on the point it began at, and that point has moved like any other."""
        moved = []
        for seed in range(12):
            (drawn,) = redraw_line(SQUARE, Looseness(sway_px=3.0), seed=seed)
            assert np.array_equal(drawn[0], drawn[-1])
            moved.append(np.hypot(*(drawn[0] - SQUARE[0])))
        assert np.mean(moved) > 1.5


class TestShape:
    """What is left out of a line and what is rounded off."""

    def test_corners_are_rounded_only_as_far_as_asked(self) -> None:
        """A square's corners are cut by about a sixth of the length, and its sides stay."""
        (drawn,) = redraw_line(SQUARE, Looseness(corner_px=12.0))
        near = np.hypot(*(drawn - SQUARE[1]).T).min()
        assert near == pytest.approx(1.66, abs=0.25)
        middle = drawn[np.abs(drawn[:, 0] - 150) < 80]
        assert np.abs(np.abs(middle[:, 1] - 150) - 100).max() < 1e-9

    def test_small_details_go_and_corners_stay(self) -> None:
        """Ripples under the tolerance are gone, and the square still turns at its four corners."""
        side = np.linspace(50.0, 250.0, 101)
        ripple = 0.8 * np.sin(side * 1.1)
        ripple[[0, -1]] = 0.0
        sides = [
            np.stack([side, 50 + ripple], 1),
            np.stack([250 + ripple, side], 1),
            np.stack([side[::-1], 250 + ripple], 1),
            np.stack([50 + ripple, side[::-1]], 1),
        ]
        line = np.concatenate([sides[0], *(one[1:] for one in sides[1:])])
        (drawn,) = redraw_line(line, Looseness(simplify_px=2.0))
        assert length(line) > 820
        assert length(drawn) == pytest.approx(800.0, abs=1.0)
        assert len(corners(drawn, closed=True)) == 4

    def test_a_curve_drawn_through_fewer_points_is_still_a_curve(self) -> None:
        """A circle simplified by 3 pixels stays within 3 of its radius and turns nowhere sharply."""
        (drawn,) = redraw_line(CIRCLE, Looseness(simplify_px=3.0))
        radius = np.hypot(*(drawn - 150).T)
        assert np.abs(radius - 80).max() < 3.0
        assert not np.array_equal(drawn, CIRCLE)
        assert corners(drawn, closed=True) == []

    def test_a_line_set_down_off_its_place_keeps_its_shape(self) -> None:
        """`shift_px` moves the whole line by one step, which over many lines is the amount asked."""
        steps = []
        for seed in range(200):
            (drawn,) = redraw_line(SQUARE, Looseness(shift_px=4.0), seed=seed)
            step = drawn - SQUARE
            assert np.allclose(step, step[0])
            steps.append(step[0])
        assert np.std(steps, axis=0) == pytest.approx([4.0, 4.0], rel=0.2)


class TestStrokes:
    """Where the hand lifts."""

    def test_an_end_stops_short_or_runs_on_along_the_line(self) -> None:
        """Both happen at both ends, never past the amount, and the line stays straight."""
        drawn = [redraw_line(STRAIGHT, Looseness(ends_px=5.0), seed=seed)[0] for seed in range(60)]
        first, last = np.array([[line[0, 0] - 20, line[-1, 0] - 420] for line in drawn]).T
        for ends in (first, last):
            assert ends.min() < -3.0
            assert ends.max() > 3.0
            assert np.abs(ends).max() <= 5.0
        assert all(np.allclose(line[:, 1], 40.0) for line in drawn)

    def test_an_end_takes_no_more_than_a_quarter_of_a_short_stroke(self) -> None:
        """A tick of 8 pixels asked to miss by 50 is still between 4 and 12 long."""
        tick = np.array([[10.0, 10.0], [18.0, 10.0]])
        lengths = [length(redraw_line(tick, Looseness(ends_px=50.0), seed=s)[0]) for s in range(80)]
        assert min(lengths) >= 4.0
        assert max(lengths) <= 12.0
        assert max(lengths) - min(lengths) > 4.0

    def test_a_long_line_is_made_in_pulls_that_cover_it(self) -> None:
        """Each pull is within its range, and no gap between two is wider than asked."""
        for seed in range(30):
            pulls = redraw_line(STRAIGHT, Looseness(pull_px=90.0, pull_gap_px=3.0), seed=seed)
            lengths = [length(pull) for pull in pulls]
            assert len(pulls) >= 3
            assert min(lengths) > 0.35 * 90 - 3.0
            assert max(lengths) < 1.85 * 90
            assert pulls[0][0, 0] == 20.0
            assert pulls[-1][-1, 0] == 420.0
            gaps = [b[0, 0] - a[-1, 0] for a, b in itertools.pairwise(pulls)]
            assert np.abs(gaps).max() < 3.0

    def test_a_closed_line_in_pulls_starts_at_a_corner(self) -> None:
        """A square's first pull begins on one of its corners, and not always the same one."""
        starts = set()
        for seed in range(20):
            first = redraw_line(SQUARE, Looseness(pull_px=150.0), seed=seed)[0][0]
            starts.add((float(first[0]), float(first[1])))
        assert starts == {(50.0, 50.0), (250.0, 50.0), (250.0, 250.0), (50.0, 250.0)}

    def test_some_strokes_are_gone_over_twice(self) -> None:
        """At a share of 0.3 about that many lines get a second pass over a part of them."""
        drawn = [redraw_line(STRAIGHT, Looseness(again=0.3), seed=seed) for seed in range(200)]
        twice = [strokes[1] for strokes in drawn if len(strokes) > 1]
        assert len(twice) / 200 == pytest.approx(0.3, abs=0.08)
        assert all(0.3 * 400 < length(second) < 1.05 * 240 for second in twice)

    def test_a_second_pass_lies_on_the_first_at_one_end_and_leaves_it_by_the_other(self) -> None:
        """Which end that is is a matter of chance; it is off by `again_px` once it has left."""
        ends = []
        for seed in range(200):
            _, second = redraw_line(STRAIGHT, Looseness(again=1.0, again_px=2.0), seed=seed)
            ends.append(np.abs(second[[0, -1], 1] - 40))
        on = np.array(ends) < 1e-9
        assert (on.any(axis=1) & ~on.all(axis=1)).all()
        assert 70 < on[:, 0].sum() < 130
        assert np.sqrt((np.max(ends, axis=1) ** 2).mean()) == pytest.approx(2.0, rel=0.2)

    def test_each_pull_may_be_gone_over(self) -> None:
        """A long line made in pulls has some of them gone over, not a second pass of its own."""
        how = Looseness(pull_px=60.0, pull_gap_px=0.0, again=0.5)
        once = [
            len(redraw_line(STRAIGHT, Looseness(pull_px=60.0, pull_gap_px=0.0), seed=seed))
            for seed in range(60)
        ]
        twice = [redraw_line(STRAIGHT, how, seed=seed) for seed in range(60)]
        extra = [stroke for strokes, n in zip(twice, once, strict=True) for stroke in strokes[n:]]
        assert len(extra) / sum(once) == pytest.approx(0.5, abs=0.1)
        assert max(length(stroke) for stroke in extra) < 0.75 * 1.85 * 60


class TestDraws:
    """What a line's chances depend on."""

    def test_the_same_seed_is_the_same_drawing_and_another_is_another(self) -> None:
        """A line redrawn twice is one drawing; with another seed it is a second."""
        how = Looseness(sway_px=2.0, ends_px=3.0, again=0.5, pull_px=120.0)
        one, two = redraw_line(SQUARE, how, seed=3), redraw_line(SQUARE, how, seed=3)
        assert all(np.array_equal(a, b) for a, b in zip(one, two, strict=True))
        assert not np.array_equal(one[0], redraw_line(SQUARE, how, seed=4)[0])

    def test_setting_one_fault_redraws_no_other(self) -> None:
        """A line that sways sways the same way once it is also gone over twice."""
        sways = Looseness(sway_px=2.0)
        (alone,) = redraw_line(STRAIGHT, sways, seed=8)
        with_more = redraw_line(STRAIGHT, dataclasses.replace(sways, again=1.0), seed=8)
        assert np.array_equal(with_more[0], alone)

    @pytest.mark.parametrize(
        "dot",
        [lambda: np.array([[5.0, 6.0]]), lambda: np.array([[5.0, 6.0], [5.0, 6.0]])],
        ids=["one-point", "two-the-same"],
    )
    def test_a_dot_stays_a_dot(self, dot: Callable[[], np.ndarray]) -> None:
        """A line with no length is only ever moved."""
        how = Looseness(
            sway_px=3.0, tremor_px=1.0, corner_px=5.0, ends_px=4.0, pull_px=9.0, again=1.0
        )
        (drawn,) = redraw_line(dot(), how, seed=1)
        assert np.array_equal(drawn, dot())
