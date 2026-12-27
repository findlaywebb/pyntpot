"""Lines ruled by a hand, and lines broken into dashes and dots."""

import itertools
import math

import numpy as np
import pytest

from pyntpot.ink.drawn_lines import dashes, ruled

LEVEL = [(10.0, 50.0), (310.0, 50.0)]


class TestRuled:
    """Against a straightedge: nearly straight, and never quite meeting."""

    def test_each_straight_run_is_a_stroke(self) -> None:
        """A box given as one line is four strokes, in its order, and a run of no length is none."""
        box = [(0, 0), (100, 0), (100, 60), (100, 60), (0, 60), (0, 0)]
        strokes = ruled([box])
        assert len(strokes) == 4
        for stroke, corner in zip(strokes, [(0, 0), (100, 0), (100, 60), (0, 60)], strict=True):
            assert math.dist(stroke[0], corner) < 8

    def test_a_tick_stays_a_tick(self) -> None:
        """No end of a run of 4.4 pixels is out by more than 0.15 of it, so ticks keep their lengths."""
        ticks = [[(6.0 * k, 0.0), (6.0 * k, 4.4)] for k in range(200)]
        lengths = [math.dist(tick[0], tick[-1]) for tick in ruled(ticks)]
        assert 4.4 * 0.69 < min(lengths) < 4.3
        assert 4.5 < max(lengths) < 4.4 * 1.35

    def test_it_strays_by_a_fraction_of_a_pixel(self) -> None:
        """Set down true, a line bends, by no more than the depth of its two strays together."""
        strokes = [ruled([LEVEL], over_px=0, slack_px=0, seed=seed)[0] for seed in range(40)]
        most = [float(np.abs(stroke[:, 1] - 50).max()) for stroke in strokes]
        assert max(most) <= 0.35
        assert min(most) > 0.05

    def test_ends_run_over_and_fall_short(self) -> None:
        """Some ends pass their corner and some stop before it, by a few pixels at the most."""
        starts = np.array([ruled([LEVEL], over_px=2.0, seed=seed)[0][0, 0] for seed in range(80)])
        assert (starts < 9.7).sum() > 10
        assert (starts > 10.3).sum() > 10
        assert np.abs(starts - 10).max() < 6

    def test_a_line_is_the_same_whichever_others_are_ruled(self) -> None:
        """Each draws from its own generator; the same line again is ruled afresh; the seed repeats."""
        other = [(0.0, 9.0), (40.0, 90.0)]
        alone = ruled([LEVEL])[0]
        beside = ruled([other, LEVEL, LEVEL])
        assert np.array_equal(alone, beside[1])
        assert not np.array_equal(beside[1], beside[2])
        assert not np.array_equal(alone, ruled([LEVEL], seed=1)[0])


class TestDashes:
    """A line cut to a pattern."""

    def test_a_pattern_is_cut_exactly_when_nothing_varies(self) -> None:
        """Dashes of 9 with gaps of 4 along 30 pixels, the last one cut at the line's end."""
        cut = dashes([[(0, 0), (30, 0)]], pattern_px=(9, 4), vary=0)
        assert [line.tolist() for line in cut] == [
            [[0, 0], [9, 0]],
            [[13, 0], [22, 0]],
            [[26, 0], [30, 0]],
        ]

    def test_it_starts_where_an_svg_would(self) -> None:
        """A start is how far into the pattern the line begins, as `stroke-dashoffset` is."""
        cut = dashes([[(0, 0), (20, 0)]], pattern_px=(6, 4), start_px=8, vary=0)
        assert [line[:, 0].tolist() for line in cut] == [[2, 8], [12, 18]]

    def test_an_odd_pattern_is_taken_twice(self) -> None:
        """One length is a dash and a gap; three are three dashes and three gaps, in turn."""
        one = dashes([[(0, 0), (20, 0)]], pattern_px=(5,), vary=0)
        assert [line[:, 0].tolist() for line in one] == [[0, 5], [10, 15]]
        three = dashes([[(0, 0), (12, 0)]], pattern_px=(1, 2, 3), vary=0)
        assert [line[:, 0].tolist() for line in three] == [[0, 1], [3, 6], [7, 9]]

    def test_a_start_goes_round_an_odd_pattern(self) -> None:
        """Twenty pixels are two whole turns of a dash and a gap of 5, so 22 starts where 2 does."""
        far, near = (
            dashes([[(0, 0), (20, 0)]], pattern_px=(5,), start_px=start, vary=0)
            for start in (22, 2)
        )
        assert [line.tolist() for line in far] == [line.tolist() for line in near]

    def test_each_line_is_cut_by_another_draw(self) -> None:
        """Two lines, one line three times and one line by two seeds are all cut in places of their own."""
        beside = [(10.0, 80.0), (310.0, 80.0)]
        lines = [LEVEL, beside, LEVEL, LEVEL]
        cut = dashes(lines, pattern_px=(6, 6))
        cuts = [[dash[0, 0] for dash in cut if dash[0, 1] == 80.0]]
        level = [dash[0, 0] for dash in cut if dash[0, 1] == 50.0]
        starts = [k for k, x in enumerate(level) if x == 10.0] + [len(level)]
        assert len(starts) == 4
        cuts += [level[a:b] for a, b in itertools.pairwise(starts)]
        cuts.append([dash[0, 0] for dash in dashes([LEVEL], pattern_px=(6, 6), seed=1)])
        assert len({tuple(one[:20]) for one in cuts}) == 5

    def test_a_dash_of_nothing_is_a_dot(self) -> None:
        """The usual pattern is dots, each a line of one point, about 6 pixels apart."""
        dots = dashes([LEVEL])
        assert {dot.shape for dot in dots} == {(1, 2)}
        assert len(dots) == pytest.approx(300 / 6, abs=3)
        gaps = np.diff([dot[0, 0] for dot in dots])
        assert 5.3 < gaps.min() < 5.8
        assert 6.2 < gaps.max() < 6.7

    @pytest.mark.parametrize("k", [1.0, 0.1, 0.3, 0.7])
    def test_a_dash_that_only_touches_an_end_is_not_drawn(self, k: float) -> None:
        """A line that ends as a gap does, or begins as one does, has no blob there, at any scale."""
        long, dash, gap, dot = (k * length for length in (60, 6, 6, 0))
        ends = dashes([[(0, 0), (long, 0)]], pattern_px=(dash, gap), vary=0)
        begins = dashes([[(0, 0), (long, 0)]], pattern_px=(dash, gap), start_px=dash, vary=0)
        assert [len(cut) for cut in (ends, begins)] == [5, 5]
        assert min(math.dist(*line) for line in ends + begins) == pytest.approx(dash)
        dots = dashes([[(0, 0), (long, 0)]], pattern_px=(dot, gap), vary=0)
        assert [line.shape for line in dots] == [(1, 2)] * 11
        assert [dots[0][0, 0], dots[-1][0, 0]] == [0, long]

    def test_a_short_dash_and_a_line_of_no_length_are_drawn(self) -> None:
        """A dash of next to nothing is a dash wherever it lies, and a dot is drawn if it is in one."""
        tiny = dashes([[(0, 0), (9, 0)]], pattern_px=(1e-9, 3), vary=0)
        assert [round(line[0, 0]) for line in tiny] == [0, 3, 6, 9]
        dot = [(4.0, 4.0), (4.0, 4.0)]
        shown = [len(dashes([dot], pattern_px=(6, 6), start_px=at, vary=0)) for at in (0, 3, 6, 9)]
        assert shown == [1, 1, 0, 0]

    def test_a_dash_keeps_the_lines_bends(self) -> None:
        """A dash that passes a corner has a point there."""
        cut = dashes([[(0, 0), (5, 0), (5, 9)]], pattern_px=(8, 100), vary=0)
        assert [line.tolist() for line in cut] == [[[0, 0], [5, 0], [5, 3]]]

    def test_a_line_is_cut_to_its_end(self) -> None:
        """Past its bends, with dots closer than a pixel, and however far the lengths stray."""
        bent = dashes([[(0, 0), (5, 0), (5, 30)]], pattern_px=(4, 4), vary=0)
        assert [line[0].tolist() for line in bent] == [[0, 0], [5, 3], [5, 11], [5, 19], [5, 27]]
        assert len(dashes([[(0, 0), (30, 0)]], pattern_px=(0, 0.5), vary=0)) == 61
        for seed in range(20):
            strayed = dashes([LEVEL], pattern_px=(3, 3), vary=0.9, seed=seed)
            assert LEVEL[-1][0] - strayed[-1][-1, 0] < 12

    def test_a_length_strays_no_further_than_asked(self) -> None:
        """At a half, dashes of 6 are from 3 to 9 long, some of them near either."""
        cut = dashes([LEVEL], pattern_px=(6, 2), vary=0.5)[1:-1]
        long = [math.dist(line[0], line[-1]) for line in cut]
        assert 3 <= min(long) < 4
        assert 8 < max(long) <= 9

    def test_a_line_is_the_same_whichever_others_are_cut(self) -> None:
        """Each line draws from its own generator, and a line with no points gives no dashes."""
        alone = dashes([LEVEL], pattern_px=(5, 3))
        beside = dashes([np.zeros((0, 2)), LEVEL], pattern_px=(5, 3))
        assert len(alone) == len(beside)
        assert all(np.array_equal(a, b) for a, b in zip(alone, beside, strict=True))

    @pytest.mark.parametrize(
        ("pattern", "vary", "says"),
        [
            ((0, 0), 0.1, "pattern_px"),
            ((), 0.1, "pattern_px"),
            ((-1, 4), 0.1, "pattern_px"),
            ((math.inf, 4), 0.1, "pattern_px"),
            ((4, 4), 1.0, "vary"),
            ((4, 4), -0.1, "vary"),
        ],
    )
    def test_a_pattern_that_is_none_is_refused(
        self, pattern: tuple[float, ...], vary: float, says: str
    ) -> None:
        """The message names what is wrong."""
        with pytest.raises(ValueError, match=says):
            dashes([LEVEL], pattern_px=pattern, vary=vary)
