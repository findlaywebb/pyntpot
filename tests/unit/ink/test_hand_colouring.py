"""Colour put on by hand: near its outline, and not on it."""

import math

import numpy as np
import pytest

from pyntpot.ink.hand_colouring import hand_colour, misfit
from pyntpot.ink.sheet import Sheet
from pyntpot.ink.washing import wash

H, W = 200, 300


def block() -> np.ndarray:
    """A rectangle of cover in a bare margin."""
    cover = np.zeros((H, W), np.float32)
    cover[50:150, 60:240] = 1
    return cover


def _left_edge(laid: np.ndarray) -> np.ndarray:
    """Where the colour begins on each row through the middle of the shape."""
    rows = laid[len(laid) * 3 // 10 : len(laid) * 7 // 10]
    return (rows > 0.15).argmax(axis=1)


def _grain(laid: np.ndarray) -> float:
    """How far a pixel in the middle of the shape is from the one beside it."""
    return float(np.abs(np.diff(laid[80:120, 80:220])).mean())


class TestMisfit:
    """A mask filled by a colourist."""

    def test_no_edge_strays_further_than_asked(self) -> None:
        """Everything further than the miss from the outline is as it was, for any seed."""
        for seed in range(6):
            filled = misfit(block(), miss_px=5.0, seed=seed)
            assert filled[56:144, 66:234].min() == pytest.approx(1, abs=1e-5)
            filled[44:156, 54:246] = 0
            assert not filled.any()

    def test_it_runs_over_here_and_falls_short_there(self) -> None:
        """Both happen along one outline, by a pixel or more, and the area is about kept."""
        filled = misfit(block(), miss_px=5.0, seed=2)
        over = (filled - block()).max()
        short = (block() - filled).max()
        assert over > 0.9
        assert short > 0.9
        assert filled.sum() == pytest.approx(block().sum(), rel=0.05)

    def test_with_no_miss_and_no_shift_it_is_the_mask(self) -> None:
        """Nothing moves, and what is given is not written into."""
        cover = block()
        assert np.array_equal(misfit(cover, miss_px=0), cover)
        misfit(cover, miss_px=6)
        assert np.array_equal(cover, block())

    def test_a_shift_moves_the_whole(self) -> None:
        """A second stone three to the right and two up puts the shape there, whole."""
        moved = misfit(block(), miss_px=0, shift_px=(3, -2))
        assert np.array_equal(moved[48:148, 63:243], np.ones((100, 180), np.float32))
        assert moved.sum() == block().sum()

    @pytest.mark.parametrize("shift", [(3.0, -2.0), (-3.0, 2.0)], ids=["right-up", "left-down"])
    def test_a_mask_to_the_edges_of_the_page_leaves_bare_what_it_moves_off(
        self, shift: tuple[float, float]
    ) -> None:
        """A full page moved over is full up to its far edges, and bare for its shift times the scale at the others."""
        page = np.ones((H, W), np.float32)
        assert np.array_equal(misfit(page, miss_px=0), page)
        moved = misfit(page, miss_px=0, shift_px=shift, scale=2.0)
        across, down = (int(2 * by) for by in shift)
        page[:, slice(0, across) if across > 0 else slice(across, None)] = 0
        page[slice(0, down) if down > 0 else slice(down, None)] = 0
        assert np.array_equal(moved, page)

    def test_a_scale_is_the_same_misses_larger(self) -> None:
        """At twice the scale the edge lies where it did, doubled, to a pixel."""
        small = misfit(block(), miss_px=6, seed=4)
        large = misfit(block().repeat(2, 0).repeat(2, 1), miss_px=6, scale=2.0, seed=4)
        edges = [filled[: len(filled) // 2].sum(0) for filled in (small, large)]
        inside = slice(70, 230)
        assert np.abs(edges[1][::2][inside] / 2 - edges[0][inside]).max() < 1.5

    @pytest.mark.parametrize(
        ("cover", "miss", "says"),
        [
            (np.zeros(4), (1.0, 1.0), "shape"),
            (np.full((4, 4), np.nan), (1.0, 1.0), "cover"),
            (np.zeros((4, 4)), (-1.0, 1.0), "miss_px"),
            (np.zeros((4, 4)), (1.0, 0.0), "scale"),
        ],
        ids=["flat", "nan", "miss", "scale"],
    )
    def test_what_is_no_mask_is_refused(
        self, cover: np.ndarray, miss: tuple[float, float], says: str
    ) -> None:
        """The message says what is wrong."""
        with pytest.raises(ValueError, match=says):
            misfit(cover, miss_px=miss[0], scale=miss[1])

    @pytest.mark.parametrize("shift", [(math.inf, 0.0), (0.0, math.nan)], ids=["endless", "nan"])
    def test_a_shift_that_is_no_length_is_refused(self, shift: tuple[float, float]) -> None:
        """It would leave the page blank without a word."""
        with pytest.raises(ValueError, match="shift_px is finite"):
            misfit(np.ones((4, 4)), shift_px=shift)


class TestHandColour:
    """A shape coloured in one wash."""

    def test_it_is_darker_where_it_ran(self) -> None:
        """The end the colour ran to is darker than the end it came from, down unless told otherwise."""
        sheet = Sheet(w=W, h=H, gran_px=4.0, seed=3)
        down = hand_colour(block(), sheet)
        assert down[120:140, 80:220].mean() > 1.15 * down[60:80, 80:220].mean()
        left = hand_colour(block(), sheet, runs=math.pi)
        assert left[60:140, 70:100].mean() > 1.15 * left[60:140, 200:230].mean()

    def test_it_misses_as_far_as_asked_on_a_sheet_of_any_scale(self) -> None:
        """With no miss its edge is the shape's; a miss of 8 strays, by the seed and twice as far at twice the scale."""
        cover = block()
        sheet = Sheet(w=W, h=H, gran_px=4.0, seed=3, damp=0)
        near, far, other = (
            _left_edge(hand_colour(cover, sheet, miss_px=miss, seed=seed))
            for miss, seed in ((0, 1), (8, 1), (8, 2))
        )
        assert np.abs(near - 60).max() < 2
        assert 3 < np.abs(far - near).max() < 10
        assert np.abs(far - other).max() > 2
        large = Sheet(w=2 * W, h=2 * H, gran_px=4.0, seed=3, damp=0, scale=2.0)
        twice = hand_colour(cover.repeat(2, 0).repeat(2, 1), large, miss_px=8, seed=1)
        assert np.abs(_left_edge(twice)[::2] / 2 - far).max() < 2.5

    def test_it_is_flatter_than_a_wash_on_bare_paper(self) -> None:
        """Colour put on quickly over a print granulates less than half as much as a painter's wash does."""
        sheet = Sheet(w=W, h=H, gran_px=4.0, seed=3)
        flat = hand_colour(block(), sheet, body=0.4, miss_px=0)
        painted = wash(block(), sheet, body=0.4, pool=0.14)
        assert _grain(flat) < 0.5 * _grain(painted)

    def test_its_body_is_its_density(self) -> None:
        """Halfway along, the wash is about as dense as asked, and it keeps near its shape."""
        sheet = Sheet(w=W, h=H, gran_px=4.0, seed=3)
        laid = hand_colour(block(), sheet, body=0.4, miss_px=4)
        assert laid[90:110, 90:210].mean() == pytest.approx(0.4, abs=0.08)
        laid[40:160, 50:250] = 0
        assert laid.max() < 0.02
