"""A word on paper: a text written by the hand on a piece of paper cut to fit it.

Key function: `paint_word`.

It does not letter over a picture (`letter_over` does), wrap a text to more than one line, set
it along a path or paint anything behind it.

Invariants: one text, size, ink, face and seed paint one picture; the paper is sized from the
face's own metrics, with room on every side for the hand's wander.
"""

import math

import numpy as np

from pyntpot.ink.colour import Colour
from pyntpot.ink.paper import paper_plate
from pyntpot.ink.sheet import Canvas, Sheet
from pyntpot.ink.style import PaperStyle
from pyntpot.letters.grid_labels import write_over
from pyntpot.letters.hand import Hand
from pyntpot.letters.setting import Setting
from pyntpot.letters.style import FaceStyle, NibGroups

#: The type size a word is written at when none is given, in pixels.
WORD_PX = 104.0
#: The paper left round the word on every side, as a share of the type size.
_MARGIN = 0.6
#: The paper left above and below for the line's tilt, as a share of its length: the hand
#: turns a line about one of its ends by an angle of 0.012 radians, one standard deviation.
_TILT = 0.02
#: The size of the paper's grain, in pixels.
_GRAN_PX = 5.0


def paint_word(
    text: str,
    *,
    size: float = WORD_PX,
    ink: str | None = None,
    face: FaceStyle | None = None,
    seed: int = 0,
) -> np.ndarray:
    """Write a text in the hand, on one line, on paper cut to fit it.

    A character the face has no glyph for is set as `Hand` sets it: as a plain likeness, or as a
    gap with a warning in the log.

    Args:
        text: What to write.
        size: The type size in pixels.
        ink: The ink, `#rrggbb`; None is the nib's own.
        face: The face it is written in; None is the vendored one.
        seed: The seed of the hand and the paper. Another seed is another writing of the word.

    Returns:
        The picture, `(h, w, 3)` floats in 0 to 1, for `save_image`.

    Raises:
        ValueError: When the face draws nothing for the text, `size` is not a finite number
            above zero, `seed` is below zero, or `ink` is not a `#` and six hexadecimal digits.
    """
    if not 0 < size < math.inf:
        raise ValueError(f"a type size is a finite number above zero, got {size:g}")
    if seed < 0:
        raise ValueError(f"a seed is 0 or more, got {seed}")
    token = "label" if ink is None else str(Colour.parse(ink))
    groups = NibGroups() if face is None else NibGroups(face=face)
    hand = Hand(groups.face, groups.hand)
    if not any(paths for _, _, _, paths in hand.font.run(text, size)):
        raise ValueError(f"the face draws nothing for {text!r}")
    margin = _MARGIN * size
    length = hand.measure(text, size)[0]
    w = math.ceil(length + 2 * margin)
    above = 0.5 * margin + _TILT * length
    rise, fall = hand.font.ascender * size, -hand.font.descender * size
    h = math.ceil(rise + fall + 2 * above)
    sheet = Sheet(w=w, h=h, gran_px=_GRAN_PX, seed=seed)
    paper = paper_plate(sheet, Canvas.pixels(w=w, h=h), PaperStyle())
    setting = Setting(text, size, anchor=(w / 2, above + rise), align="middle", ink=token)
    return write_over(paper, [setting], groups, gran_px=_GRAN_PX, seed=seed)
