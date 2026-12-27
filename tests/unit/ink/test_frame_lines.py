"""A chart's grid, box, brace, arrow and engraved border."""

import math

import numpy as np
import pytest

from pyntpot.ink.frame_lines import arrow, box_lines, brace, engraved_border, grid_lines
from pyntpot.ink.sheet import Sheet

BOX = (10.0, 20.0, 110.0, 80.0)


class TestLines:
    """Plain geometry, pinned."""

    def test_a_grid_runs_from_side_to_side(self) -> None:
        """The upright lines come first, drawn down, then the level ones from the left."""
        assert [line.tolist() for line in grid_lines(BOX, [30], [40, 60])] == [
            [[30, 20], [30, 80]],
            [[10, 40], [110, 40]],
            [[10, 60], [110, 60]],
        ]

    def test_a_box_is_four_lines(self) -> None:
        """Top, bottom, left and right, each its own, and an inset draws them inside."""
        assert [line.tolist() for line in box_lines(BOX, 5)] == [
            [[15, 25], [105, 25]],
            [[15, 75], [105, 75]],
            [[15, 25], [15, 75]],
            [[105, 25], [105, 75]],
        ]

    @pytest.mark.parametrize("depth", [12.0, -12.0], ids=["right", "left"])
    def test_a_brace_meets_at_its_point(self, depth: float) -> None:
        """Two strokes run from the ends to one point, off the middle by the depth, never past either."""
        first, second = brace((0, 0), (100, 0), depth)
        assert first[0] == pytest.approx([0, 0])
        assert second[0] == pytest.approx([100, 0])
        assert first[-1] == pytest.approx([50, depth])
        assert second[-1] == pytest.approx([50, depth])
        assert (np.diff(first[:, 0]) >= -1e-9).all()
        assert (np.diff(first[:, 1] * np.sign(depth)) >= -1e-9).all()
        assert first[9, 1] == pytest.approx(depth / 2, abs=1.0)

    def test_a_brace_may_stand_anywhere(self) -> None:
        """Away from the corner of the page it is the same two strokes, moved."""
        for one, other in zip(
            brace((0, 0), (100, 0), 12), brace((40, 70), (140, 70), 12), strict=True
        ):
            assert other == pytest.approx(one + np.array([40, 70]))

    def test_a_brace_too_deep_for_its_length_does_not_double_back(self) -> None:
        """Its turns shrink to fit, a quarter of the length each, and it still reaches its depth."""
        first, _ = brace((0, 0), (0, 20), 30)
        assert first[len(first) // 2 - 1, 1] == pytest.approx(5)
        assert (np.diff(first[:, 1]) >= -1e-9).all()
        assert first[-1] == pytest.approx([-30, 10])

    def test_an_arrows_barbs_end_at_its_tip(self) -> None:
        """Each is as long as asked, comes back either side of the shaft and is drawn to the tip."""
        shaft, *barbs = arrow([(0, 0), (30, 0), (50, 0)], 10)
        assert shaft.tolist() == [[0, 0], [30, 0], [50, 0]]
        for barb, side in zip(barbs, (1, -1), strict=True):
            assert barb[1].tolist() == [50, 0]
            assert math.dist(*barb) == pytest.approx(10)
            assert barb[0] == pytest.approx([40.86, side * 4.07], abs=0.01)

    def test_an_arrow_points_along_its_last_step(self) -> None:
        """A shaft that bends has the head of its last step alone, which is a shaft of two points."""
        straight, bent = arrow([(30, 0), (30, 40)], 10), arrow([(0, 0), (30, 0), (30, 40)], 10)
        assert straight[0].tolist() == [[30, 0], [30, 40]]
        for one, other in zip(straight[1:], bent[1:], strict=True):
            assert one == pytest.approx(other)
            assert one[0, 1] == pytest.approx(30.86, abs=0.01)

    def test_what_points_nowhere_is_refused(self) -> None:
        """A brace between one point and itself, and an arrow with no last step."""
        with pytest.raises(ValueError, match="two ends"):
            brace((3, 3), (3, 3), 5)
        for line in ([(1, 1)], [(0, 0), (1, 1), (1, 1)]):
            with pytest.raises(ValueError, match="apart"):
                arrow(line)


class TestBorder:
    """The heavy line and the fine one round a plate."""

    @pytest.mark.parametrize("scale", [1.0, 2.0])
    def test_it_is_a_heavy_line_paper_and_a_fine_one(self, scale: float) -> None:
        """Down through the top edge: 5.4 pixels of ink, about 4.5 of paper and 1.5 of ink, at any scale."""
        w, h = int(300 * scale), int(200 * scale)
        sheet = Sheet(w=w, h=h, gran_px=4.0, seed=3, scale=scale)
        box = (20 * scale, 20 * scale, 280 * scale, 180 * scale)
        laid = engraved_border(box, sheet)
        run = laid[:, w // 3 : w // 2].mean(1) / scale
        heavy, gap, fine = (
            run[int(a * scale) : int(b * scale)].sum()
            for a, b in ((14, 24), (24, 25.5), (25.5, 31))
        )
        assert heavy == pytest.approx(5.4, rel=0.2)
        assert gap < 0.2
        assert 0.9 < fine < 1.9
        assert laid[h // 2, w // 2] == 0

    def test_its_weight_and_its_place_wander(self) -> None:
        """Over a hand's breadth the heavy line swells by a fifth and the fine one strays by over a pixel."""
        sheet = Sheet(w=1400, h=120, gran_px=4.0, seed=3)
        swells, strays, rows = [], [], np.arange(25, 32)
        for seed in range(4):
            laid = engraved_border((20, 20, 1380, 100), sheet, seed=seed)
            blocks = laid[:, 40:1360].reshape(120, 22, 60).mean(2)
            heavy, fine = blocks[14:24].sum(0), blocks[25:32]
            swells.append(np.ptp(heavy) / heavy.mean())
            strays.append(np.ptp((fine * rows[:, None]).sum(0) / fine.sum(0)))
            assert heavy.min() > 0.75 * heavy.mean()
        # Without the wander these are 0.15 and 0.8: a pen is never quite even.
        assert 0.2 < np.mean(swells) < 0.33
        assert 1.2 < np.mean(strays) < 2.5

    @pytest.mark.parametrize("gap_px", [math.nan, math.inf, -1.0])
    def test_a_gap_that_is_no_length_is_refused(self, gap_px: float) -> None:
        """It would put the fine line nowhere, or on the heavy one."""
        with pytest.raises(ValueError, match=f"gap_px is a length of 0 or more, got {gap_px}"):
            engraved_border((9, 9, 40, 30), Sheet(w=50, h=40, gran_px=4.0), gap_px=gap_px)

    def test_the_fine_line_can_be_left_out(self) -> None:
        """A width of 0 is one line alone."""
        sheet = Sheet(w=200, h=120, gran_px=4.0, seed=3)
        laid = engraved_border((20, 20, 180, 100), sheet, fine_px=0)
        assert not laid[27:93, 27:173].any()
        assert laid[20, 60:140].min() > 0.5
