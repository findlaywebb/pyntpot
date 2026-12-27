"""Colour put on by hand: near its outline, and not on it."""

import math

import numpy as np
import pytest

from pyntpot.ink.hand_colouring import hand_colour, misfit
from pyntpot.ink.sheet import Sheet

H, W = 200, 300


def block() -> np.ndarray:
    """A rectangle of cover in a bare margin."""
    cover = np.zeros((H, W), np.float32)
    cover[50:150, 60:240] = 1
    return cover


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


class TestHandColour:
    """A shape coloured in one wash."""

    def test_it_is_darker_where_it_ran(self) -> None:
        """The end the colour ran to is darker than the end it came from, down unless told otherwise."""
        sheet = Sheet(w=W, h=H, gran_px=4.0, seed=3)
        down = hand_colour(block(), sheet)
        assert down[120:140, 80:220].mean() > 1.15 * down[60:80, 80:220].mean()
        left = hand_colour(block(), sheet, runs=math.pi)
        assert left[60:140, 70:100].mean() > 1.15 * left[60:140, 200:230].mean()

    def test_its_body_is_its_density(self) -> None:
        """Halfway along, the wash is about as dense as asked, and it keeps near its shape."""
        sheet = Sheet(w=W, h=H, gran_px=4.0, seed=3)
        laid = hand_colour(block(), sheet, body=0.4, miss_px=4)
        assert laid[90:110, 90:210].mean() == pytest.approx(0.4, abs=0.08)
        laid[40:160, 50:250] = 0
        assert laid.max() < 0.02
