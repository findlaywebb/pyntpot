"""What is lost to a thing in front: how much of each pixel, and whether a line goes under it at all."""

import numpy as np
import pytest

from pyntpot.ink.overlapping import near_line, runs_under, taken

FRONT = np.zeros((30, 60), np.float32)
FRONT[:, 20:40] = 1.0


class TestTaken:
    """The share of each pixel that is not left for what is behind."""

    @pytest.mark.parametrize(
        ("gap", "first", "last"),
        [(0, 20, 40), (3, 17, 43), (-3, 23, 37)],
        ids=["none", "gap", "under"],
    )
    def test_it_grows_by_a_gap_and_shrinks_by_an_overlap(
        self, gap: float, first: int, last: int
    ) -> None:
        """Half taken where the edge comes to be, and all or nothing a pixel to either side."""
        row = taken(FRONT, gap)[15]
        assert row.sum() == pytest.approx(last - first)
        assert row[first + 1 : last - 1].min() == 1.0
        assert max(row[: first - 1].max(), row[last + 1 :].max()) == 0.0

    def test_a_gap_may_be_part_of_a_pixel(self) -> None:
        """Half a pixel of paper is half of each pixel along the edge."""
        row = taken(FRONT, 0.5)[15]
        np.testing.assert_allclose(row[[18, 19, 20, 39, 40, 41]], [0, 0.5, 1, 1, 0.5, 0])

    def test_nothing_in_front_takes_nothing(self) -> None:
        """Whatever the gap."""
        bare = np.zeros((4, 5), np.float32)
        assert [taken(bare, gap).any() for gap in (-2, 0, 2)] == [False] * 3


class TestRunsUnder:
    """A line along an edge is told from one that goes in beneath it."""

    @pytest.mark.parametrize(
        ("line", "under"),
        [
            ([[5, 15], [55, 15]], True),
            ([[5, 15], [18, 15]], False),
            ([[21.5, 2], [21.5, 28]], False),
            ([[24.5, 2], [24.5, 28]], True),
            ([[-30, 15], [15, 15]], False),
            ([[80, 90], [90, 90]], False),
        ],
        ids=["across", "short of it", "along its edge", "inside it", "partly off", "all off"],
    )
    def test_by_how_deep_it_goes(self, line: list[list[float]], under: bool) -> None:
        """Three pixels in is still the edge, for a line six wide."""
        assert runs_under(np.array(line, float), FRONT, 3.0) == under

    def test_a_line_may_run_off_the_plate(self) -> None:
        """What is beyond it is not looked at, and what is on it still counts."""
        assert runs_under(np.array([[-8.0, -4.0], [30.0, 15.0], [75.0, 38.0]]), FRONT, 2.0)
        assert not runs_under(np.array([[45.0, -5.0], [45.0, 40.0]]), FRONT, 2.0)
        assert not runs_under(np.array([[-9.0, 5.0], [-3.0, 45.0]]), FRONT, 2.0)


class TestNearLine:
    """The pixels a stroke may lay ink on."""

    def test_a_window_holds_all_that_is_within_reach(self) -> None:
        """A dot's pixels are a disc and a line's a band with round ends, cut off where the plate is."""
        for line in ([[30.5, 15.5]], [[10.0, 15.5], [70.0, 15.5]]):
            (rows, columns), near = near_line(np.array(line), 5.0, (30, 60))
            whole = np.zeros((30, 60), bool)
            whole[rows, columns] = near
            y, x = np.mgrid[:30, :60] + 0.5
            along = np.clip(x, line[0][0], line[-1][0])
            away = np.hypot(x - along, y - 15.5)
            assert whole[away < 4].all()
            assert not whole[away > 7].any()
