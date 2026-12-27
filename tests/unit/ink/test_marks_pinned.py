"""Each drawn mark on a swatch of 64 by 24 pixels, pinned by the means of its blocks.

The rule is that what is painted today does not move by a pixel, and a picture shows a change to a pen or a tint
only where it uses one. So each kind of mark has a swatch here: the four pens fine and broad, two of them,
a brush and a tint at twice the size, the four tints, a border and a hand's wash. A block is 8 pixels square and its mean is in
thousandths of full density. A failure here is a change to what every picture is drawn with: say so in an
ADR, or put it back.
"""

from collections.abc import Callable
from functools import partial

import numpy as np
import pytest

from pyntpot.ink.brush import Brush, brush_from_id
from pyntpot.ink.frame_lines import engraved_border
from pyntpot.ink.hand_colouring import hand_colour
from pyntpot.ink.line_inking import ink_lines
from pyntpot.ink.pen import Pen
from pyntpot.ink.sheet import Sheet
from pyntpot.ink.tinting import TintKind, tint

#: The swatch's height and width, and the side of a block, in pixels.
H, W, BLOCK = 24, 64, 8
#: How far a mean may be from its pin, which is a whole number: another machine can round it the other way.
NEAR = 1.0


def _lines(scale: float) -> list[np.ndarray]:
    """A curve that is pulled and pushed, a stroke across it twice over, a short tick and a dot."""
    x = np.linspace(3, 45, 40)
    curve = np.stack([x, 12 - 8 * np.sin((x - 3) / 42 * 2 * np.pi)], axis=1)
    cross = np.array([[30.0, 3.0], [18.0, 21.0]])
    lines = [curve, cross, cross, np.array([[52.0, 4.0], [55.0, 7.0]]), np.array([[56.0, 16.0]])]
    return [line * scale for line in lines]


def _paper(scale: float = 1.0) -> Sheet:
    """The swatch's paper, at a scale."""
    return Sheet(w=int(W * scale), h=int(H * scale), gran_px=4.0, seed=6, scale=scale)


def _drawn(pen: Pen | Brush, scale: float = 1.0) -> np.ndarray:
    """The lines in one pen or brush, on a sheet of a scale."""
    return ink_lines(_lines(scale), pen, _paper(scale), seed=2)


def _tinted(kind: TintKind, scale: float = 1.0) -> np.ndarray:
    """A tone from nearly bare to full, in one kind of tint, on a sheet of a scale."""
    tone = np.tile(np.linspace(0.05, 1.0, int(W * scale), dtype=np.float32), (int(H * scale), 1))
    return tint(tone, _paper(scale), kind=kind, seed=3)


def _bordered() -> np.ndarray:
    """A heavy and a fine line round the swatch."""
    return engraved_border((6, 5, 58, 19), _paper(), heavy_px=3, fine_px=1, gap_px=2, seed=3)


def _coloured() -> np.ndarray:
    """A block coloured by hand."""
    cover = np.zeros((H, W), np.float32)
    cover[4:20, 6:58] = 1
    return hand_colour(cover, _paper(), miss_px=2, seed=3)


MARKS: dict[str, Callable[[], np.ndarray]] = {
    "pointed-fine": partial(_drawn, Pen.pointed(0.8)),
    "pointed-broad": partial(_drawn, Pen.pointed(3.0)),
    "pointed-doubled": partial(_drawn, Pen.pointed(3.0), 2.0),
    "ruling-fine": partial(_drawn, Pen.ruling(0.8)),
    "ruling-broad": partial(_drawn, Pen.ruling(3.0)),
    "pencil-fine": partial(_drawn, Pen.pencil(0.8)),
    "pencil-broad": partial(_drawn, Pen.pencil(3.0)),
    "pencil-doubled": partial(_drawn, Pen.pencil(3.0), 2.0),
    "crayon-fine": partial(_drawn, Pen.crayon(0.8)),
    "crayon-broad": partial(_drawn, Pen.crayon(3.0)),
    "brush-doubled": partial(_drawn, brush_from_id("MAJ6-a", 3.0)[0], 2.0),
    "tint-crayon": partial(_tinted, "crayon"),
    "tint-doubled": partial(_tinted, "crayon", 2.0),
    "tint-stipple": partial(_tinted, "stipple"),
    "tint-ruled": partial(_tinted, "ruled"),
    "tint-mezzotint": partial(_tinted, "mezzotint"),
    "border": _bordered,
    "wash": _coloured,
}


def _means(laid: np.ndarray) -> np.ndarray:
    """The mean of each block, in thousandths; a swatch of twice the size has blocks twice as large."""
    side = BLOCK * laid.shape[0] // H
    return np.rint(1000 * laid.reshape(H // BLOCK, side, W // BLOCK, side).mean((1, 3)))


PINS: dict[str, list[list[int]]] = {
    "pointed-fine": [
        [4, 108, 80, 83, 0, 0, 48, 0],
        [59, 0, 113, 145, 0, 23, 0, 0],
        [0, 0, 60, 78, 75, 29, 0, 7],
    ],
    "pointed-broad": [
        [25, 386, 289, 424, 59, 0, 326, 15],
        [294, 6, 394, 458, 0, 65, 19, 19],
        [0, 0, 218, 289, 234, 60, 19, 39],
    ],
    "pointed-doubled": [
        [50, 337, 299, 452, 32, 0, 326, 4],
        [265, 3, 406, 462, 0, 73, 18, 19],
        [0, 0, 216, 270, 227, 54, 21, 34],
    ],
    "ruling-fine": [
        [4, 105, 64, 65, 0, 0, 33, 0],
        [72, 0, 92, 113, 0, 49, 0, 0],
        [0, 0, 73, 61, 73, 37, 0, 5],
    ],
    "ruling-broad": [
        [35, 368, 224, 349, 29, 0, 235, 12],
        [416, 11, 318, 374, 0, 212, 18, 20],
        [0, 0, 283, 238, 305, 121, 16, 34],
    ],
    "pencil-fine": [
        [2, 76, 51, 76, 0, 0, 20, 0],
        [51, 0, 77, 138, 0, 20, 0, 0],
        [0, 0, 84, 57, 44, 22, 0, 1],
    ],
    "pencil-broad": [
        [12, 241, 143, 210, 0, 0, 91, 2],
        [154, 3, 235, 344, 0, 92, 12, 9],
        [0, 0, 247, 169, 174, 67, 5, 7],
    ],
    "pencil-doubled": [
        [29, 107, 140, 157, 0, 0, 46, 0],
        [125, 3, 260, 320, 0, 73, 3, 5],
        [0, 0, 203, 110, 128, 48, 13, 24],
    ],
    "crayon-fine": [
        [4, 98, 65, 82, 0, 0, 24, 0],
        [71, 0, 91, 146, 0, 36, 0, 0],
        [0, 0, 93, 68, 74, 38, 0, 2],
    ],
    "crayon-broad": [
        [21, 306, 184, 244, 0, 0, 122, 3],
        [214, 7, 274, 390, 0, 138, 14, 13],
        [0, 0, 282, 200, 266, 100, 9, 14],
    ],
    "brush-doubled": [
        [86, 432, 320, 400, 0, 0, 293, 31],
        [209, 9, 532, 538, 7, 199, 9, 0],
        [0, 0, 380, 312, 488, 124, 0, 0],
    ],
    "tint-crayon": [
        [126, 294, 437, 460, 622, 713, 727, 796],
        [119, 274, 396, 504, 571, 682, 695, 715],
        [107, 237, 328, 451, 541, 558, 666, 727],
    ],
    "tint-doubled": [
        [135, 283, 422, 481, 580, 687, 759, 798],
        [134, 258, 386, 519, 609, 621, 682, 785],
        [128, 258, 356, 445, 511, 591, 650, 717],
    ],
    "tint-stipple": [
        [58, 253, 369, 395, 438, 750, 886, 853],
        [90, 299, 343, 361, 692, 806, 822, 940],
        [96, 232, 328, 432, 470, 802, 840, 949],
    ],
    "tint-ruled": [
        [42, 148, 188, 270, 476, 611, 745, 774],
        [103, 175, 313, 457, 531, 702, 823, 760],
        [83, 219, 319, 370, 421, 520, 524, 451],
    ],
    "tint-mezzotint": [
        [113, 252, 355, 435, 573, 699, 818, 939],
        [143, 246, 335, 483, 563, 682, 839, 950],
        [143, 272, 364, 441, 610, 685, 844, 944],
    ],
    "border": [
        [228, 345, 309, 316, 315, 337, 308, 258],
        [368, 283, 227, 213, 206, 194, 229, 307],
        [230, 301, 302, 303, 330, 344, 333, 260],
    ],
    "wash": [
        [28, 118, 136, 168, 209, 255, 269, 123],
        [153, 338, 338, 355, 368, 393, 405, 185],
        [81, 265, 231, 213, 209, 209, 200, 70],
    ],
}


@pytest.mark.parametrize("name", MARKS, ids=MARKS)
def test_a_mark_is_as_it_was(name: str) -> None:
    """Every block of its swatch has the mean it had when the mark was made."""
    assert _means(MARKS[name]()) == pytest.approx(np.array(PINS[name]), abs=NEAR)
