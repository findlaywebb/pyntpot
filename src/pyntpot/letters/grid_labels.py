"""Lettering a picture's settings in one hand, and the names round a grid of cells.

Key names: `write_over`, which writes settings with one hand and letters them over an image;
`label_grid`, which letters a name over each column and beside each row of a grid; and
`LabelStyle`, how those names are lettered.

It does not paint the cells, lay them out or choose the names: the caller passes the painted
image and its cells as boxes. `letter_over` takes marks already written; `write_over` takes
the settings and writes them first.

Invariants: every setting of one call is written from one generator, in the order given, so
the same settings in another order are another hand; a grid's names are written columns
first, then the extra settings, then rows; the image passed in is never written into.
"""

import dataclasses
from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np

from pyntpot.ink.colour import Colour, normalise_colours
from pyntpot.letters.hand import Hand
from pyntpot.letters.image_lettering import letter_over
from pyntpot.letters.setting import Setting
from pyntpot.letters.style import NibGroups, NibStyle


@dataclass(frozen=True, kw_only=True)
class LabelStyle:
    """How a grid's names are lettered.

    Sizes and offsets are in the image's pixels.

    Attributes:
        px: The type size.
        ink: The nib's ink.
        pen_px: The nib's width.
        gran_px: The grain of the paper the grid is painted on.
        seed: The hand's seed.
        col_dy: How far above the first row a column's name sits.
        row_dx: How far left of the first column a row's name ends.
        row_dy: How far below a row's middle its name's baseline falls.
    """

    px: float = 21.0
    ink: Colour = Colour("#4a3a2a")
    pen_px: float = 1.5
    gran_px: float = 6.0
    seed: int = 7
    col_dy: float = 14
    row_dx: float = 12
    row_dy: float = 7

    def __post_init__(self) -> None:
        """Normalise the ink to `Colour`, so a plain `str` is accepted."""
        normalise_colours(self, "ink")

    def scaled(self, unit: float, *, px: float | None = None) -> "LabelStyle":
        """Return the style with every size and offset multiplied by `unit`.

        Args:
            unit: What the sizes are multiplied by.
            px: A type size to scale in place of the style's own.
        """
        return dataclasses.replace(
            self,
            px=(self.px if px is None else px) * unit,
            pen_px=self.pen_px * unit,
            gran_px=self.gran_px * unit,
            col_dy=self.col_dy * unit,
            row_dx=self.row_dx * unit,
            row_dy=self.row_dy * unit,
        )


def write_over(
    image: np.ndarray,
    settings: Sequence[Setting],
    groups: NibGroups | None = None,
    *,
    gran_px: float,
    seed: int,
    dark: np.ndarray | None = None,
) -> np.ndarray:
    """Write the settings with one hand and letter them over an image.

    Args:
        image: The picture, `(h, w, 3)` float in 0 to 1; not written into.
        settings: What to write, in the image's pixels, in the order the hand writes it.
        groups: The face and hand the settings are written in and the groups the nib reads;
            None is `NibGroups()`.
        gran_px: The grain of the paper the image was painted on, in its pixels.
        seed: The seed of the one generator every setting is written from.
        dark: How dark the ground is under each pixel, as `letter_over` takes it.

    Returns:
        A new image with the lettering laid on, as `letter_over` returns it.

    Raises:
        ValueError: When the settings draw no marks, or `letter_over` refuses the image.
    """
    read = NibGroups() if groups is None else groups
    hand = Hand(read.face, read.hand)
    rng = hand.generator(seed)
    marks = [mark for setting in settings for mark in hand.write(setting, rng)]
    if not marks:
        raise ValueError("the hand wrote no marks")
    return letter_over(image, marks, read, gran_px=gran_px, dark=dark)


def label_grid(
    image: np.ndarray,
    boxes: Sequence[Sequence[tuple[int, int, int, int]]],
    columns: Sequence[str | float],
    rows: Sequence[str | float],
    style: LabelStyle,
    *,
    extra: Sequence[Setting] = (),
) -> np.ndarray:
    """Letter a name over each column and beside each row of a grid, and any `extra` settings.

    Args:
        image: The painted grid, `(h, w, 3)` float in 0 to 1; not written into.
        boxes: The cells, a list for each row, each cell `(x, y, w, h)` in pixels.
        columns: The columns' names. A float is written without trailing zeros.
        rows: The rows' names, written the same way.
        style: How the names are lettered.
        extra: Settings lettered with the names, written after the columns and before the rows.

    Returns:
        A new image with the names lettered on.

    Raises:
        ValueError: When there is not one name for each column and each row, or no name draws
            a mark.
    """
    top, left = boxes[0][0][1], boxes[0][0][0]
    settings = [
        Setting(
            _name(text),
            style.px,
            anchor=(x + w / 2, top - style.col_dy),
            align="middle",
            backing_wash=False,
        )
        for text, (x, _, w, _) in zip(columns, boxes[0], strict=True)
    ]
    settings += extra
    settings += [
        Setting(
            _name(text),
            style.px,
            anchor=(left - style.row_dx, row[0][1] + row[0][3] / 2 + style.row_dy),
            align="end",
            backing_wash=False,
        )
        for text, row in zip(rows, boxes, strict=True)
    ]
    nib = NibStyle(label_ink=style.ink, label_pen_width_px=style.pen_px)
    return write_over(image, settings, NibGroups(nib=nib), gran_px=style.gran_px, seed=style.seed)


def _name(value: str | float) -> str:
    """A grid label's text: a float without trailing zeros, a word or a whole number as it is."""
    return f"{value:g}" if isinstance(value, float) else str(value)
