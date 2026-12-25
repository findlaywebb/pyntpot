"""`write_over` letters settings over an image, and `label_grid` the names round a grid."""

import dataclasses
from typing import Any

import numpy as np
import pytest

from pyntpot.ink import Colour
from pyntpot.letters import (
    FaceStyle,
    Hand,
    HandStyle,
    LabelStyle,
    NibGroups,
    NibStyle,
    Setting,
    label_grid,
    letter_over,
    write_over,
)

#: Two rows of two cells, `(x, y, w, h)`, with room above and to the left for names.
BOXES = [
    [(90, 40, 140, 60), (244, 40, 140, 60)],
    [(90, 114, 140, 60), (244, 114, 140, 60)],
]


def _white(h: int = 190, w: int = 400) -> np.ndarray:
    """A white image."""
    return np.ones((h, w, 3), np.float32)


class TestWriteOver:
    """One hand writes the settings and they are laid over an image."""

    def test_no_marks_are_refused(self):
        """Settings that draw nothing raise, rather than returning the image unlettered."""
        with pytest.raises(ValueError, match=r"^the hand wrote no marks$"):
            write_over(_white(), [], gran_px=6.0, seed=7)

    def test_it_is_the_hand_and_letter_over_in_order(self):
        """The settings share one generator in the order given, in the groups' face, hand and nib."""
        settings = [
            Setting("Rydal", 24.0, anchor=(20, 60)),
            Setting("Ambleside", 24.0, anchor=(20, 120)),
        ]
        groups = NibGroups(
            nib=NibStyle(label_pen_width_px=2.0),
            face=FaceStyle(label_trace="outline"),
            hand=HandStyle(label_seed=3),
        )
        dark = np.full((190, 400), 0.8, np.float32)
        hand = Hand(groups.face, groups.hand)
        rng = hand.generator(7)
        marks = [mark for setting in settings for mark in hand.write(setting, rng)]
        expected = letter_over(_white(), marks, groups, gran_px=6.0, dark=dark)
        image = _white()
        out = write_over(image, settings, groups, gran_px=6.0, seed=7, dark=dark)
        assert (out == expected).all()
        assert (image == 1).all()
        assert (out < 0.5).any()


class TestLabelGrid:
    """The columns' names go above the boxes and the rows' beside them."""

    def test_labels_land_above_and_left_of_the_grid(self):
        """Each name falls in its own column's or row's band and no ink falls inside a cell."""
        out = label_grid(_white(), BOXES, ["a", "b"], ["x", "y"], LabelStyle(px=20.0))
        ink = (out != 1).any(axis=-1)
        assert ink[:40, 90:230].any() and ink[:40, 244:384].any()
        assert ink[40:100, :90].any() and ink[114:174, :90].any()
        for x, y, w, h in (box for row in BOXES for box in row):
            assert not ink[y : y + h, x : x + w].any()

    def test_the_settings_are_columns_then_extra_then_rows(self):
        """The names are the settings a caller would write by hand, in that order and those places."""
        style = LabelStyle(px=20.0, ink=Colour("#0000ff"), pen_px=2.0, gran_px=5.0, seed=9)
        foot = Setting("foot", 20.0, anchor=(200, 184), align="middle", backing_wash=False)
        settings = [
            Setting("0.5", 20.0, anchor=(160, 26), align="middle", backing_wash=False),
            Setting("2", 20.0, anchor=(314, 26), align="middle", backing_wash=False),
            foot,
            Setting("x", 20.0, anchor=(78, 77), align="end", backing_wash=False),
            Setting("y", 20.0, anchor=(78, 151), align="end", backing_wash=False),
        ]
        groups = NibGroups(nib=NibStyle(label_ink=style.ink, label_pen_width_px=2.0))
        expected = write_over(_white(), settings, groups, gran_px=5.0, seed=9)
        out = label_grid(_white(), BOXES, [0.5, 2.0], ["x", "y"], style, extra=[foot])
        assert (out == expected).all()

    @pytest.mark.parametrize(
        ("columns", "rows"), [(["a"], ["x", "y"]), (["a", "b"], ["x"])], ids=["columns", "rows"]
    )
    def test_a_missing_name_is_refused(self, columns, rows):
        """There is one name for each column and each row."""
        with pytest.raises(ValueError, match="zip"):
            label_grid(_white(), BOXES, columns, rows, LabelStyle())


class TestLabelStyle:
    """A style scales whole, its seed and ink aside."""

    def test_a_plain_string_is_an_ink(self):
        """An ink given as text, in either case, is held as a `Colour`."""
        asked: dict[str, Any] = {"ink": "#0000FF"}
        ink = LabelStyle(**asked).ink
        assert isinstance(ink, Colour)
        assert ink == "#0000ff"

    def test_scaled_multiplies_every_size_and_offset(self):
        """Each number but the seed is doubled, and a type size given replaces the style's own."""
        style = LabelStyle(px=20.0, pen_px=1.5, gran_px=6.0, seed=7, col_dy=12, row_dx=10, row_dy=5)
        doubled = LabelStyle(
            px=40.0, pen_px=3.0, gran_px=12.0, seed=7, col_dy=24, row_dx=20, row_dy=10
        )
        assert style.scaled(2) == doubled
        assert style.scaled(2, px=14.0) == dataclasses.replace(doubled, px=28.0)
