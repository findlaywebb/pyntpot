"""`paint_word` writes a text on paper cut to fit it."""

from typing import Any

import numpy as np
import pytest

from pyntpot.ink import Canvas, PaperStyle, Sheet, paper_plate
from pyntpot.letters import FaceStyle, Setting, paint_word, write_over


def _ink(picture: np.ndarray) -> np.ndarray:
    """Where a picture is darker than its paper ever is."""
    return picture.sum(axis=-1) < 1.5


class TestPaintWord:
    """The word is whole, in the ink, face and hand asked for."""

    @pytest.mark.parametrize(
        ("text", "size"),
        [("Rydal", 40.0), ("Ŵjgqy(|", 80.0), ("Under Loughrigg Road to Clappersgate", 40.0)],
        ids=["word", "tall-and-deep", "line"],
    )
    def test_the_paper_holds_the_whole_word(self, text, size):
        """For six hands, ink is laid and none comes within two pixels of the paper's edge."""
        for seed in range(6):
            ink = _ink(paint_word(text, size=size, seed=seed))
            assert ink.any()
            inner = ink[2:-2, 2:-2]
            assert inner.sum() == ink.sum(), seed

    def test_the_picture_is_cut_to_the_word(self):
        """The default word's picture is the size its length and the face's height ask for."""
        assert paint_word("Rydal").shape == (212, 325, 3)

    def test_the_word_sits_in_the_middle(self):
        """The ink's middle is within a tenth of the picture's width and height of its middle."""
        ink = _ink(paint_word("noon", size=60.0))
        rows, columns = np.nonzero(ink)
        h, w = ink.shape
        assert abs((columns.min() + columns.max()) / 2 - w / 2) < w / 10
        assert abs((rows.min() + rows.max()) / 2 - h / 2) < h / 10

    def test_it_is_the_text_on_its_own_paper(self):
        """The picture is the text set in the middle of the seed's paper, in the nib's ink."""
        out = paint_word("Rydal", seed=3)
        sheet = Sheet(w=325, h=212, gran_px=5.0, seed=3)
        paper = paper_plate(sheet, Canvas.pixels(w=325, h=212), PaperStyle())
        assert np.allclose(out[:, :20], paper[:, :20])
        setting = Setting("Rydal", 104.0, anchor=(162.5, 143.572), align="middle")
        expected = write_over(paper, [setting], gran_px=5.0, seed=3)
        assert (_ink(out) ^ _ink(expected)).sum() < 0.01 * _ink(expected).sum()

    def test_one_seed_is_one_picture_and_another_is_another(self):
        """The default seed is 0, and the hand differs under another."""
        first = paint_word("Rydal", size=40.0)
        assert (first == paint_word("Rydal", size=40.0, seed=0)).all()
        assert (_ink(first) != _ink(paint_word("Rydal", size=40.0, seed=1))).any()

    def test_the_ink_is_the_colour_given_in_either_case(self):
        """A blue ink lays blue, and upper-case hex is the same picture."""
        blue = paint_word("Rydal", size=60.0, ink="#0000ff")
        darkest = blue[tuple(np.argwhere(blue[..., 0] == blue[..., 0].min())[0])]
        assert darkest[2] > darkest[0] + 0.4
        assert (blue == paint_word("Rydal", size=60.0, ink="#0000FF")).all()

    def test_the_face_is_the_one_given(self):
        """An outline trace draws another word than the centreline one."""
        outline = paint_word("Rydal", size=60.0, face=FaceStyle(label_trace="outline"))
        assert (_ink(outline) != _ink(paint_word("Rydal", size=60.0))).any()

    @pytest.mark.parametrize(
        ("options", "message"),
        [
            ({"text": ""}, "the face draws nothing for ''"),
            ({"text": " 漢"}, "the face draws nothing for ' 漢'"),
            ({"size": 0.0}, "a type size is a finite number above zero, got 0"),
            ({"size": float("inf")}, "a type size is a finite number above zero, got inf"),
            ({"seed": -1}, "a seed is 0 or more, got -1"),
            ({"ink": "red"}, "'red' is not a # and six hexadecimal digits"),
        ],
        ids=["empty", "no-glyph", "no-size", "endless", "seed", "ink"],
    )
    def test_refusals(self, options, message):
        """What cannot be written is refused in words."""
        asked: dict[str, Any] = {"text": "Rydal", **options}
        with pytest.raises(ValueError) as raised:
            paint_word(**asked)
        assert str(raised.value) == message
