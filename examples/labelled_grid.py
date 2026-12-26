"""The labelled grid: one layout and one set of paint helpers for the grid scripts.

The five grid scripts (`tutorial_grids.py`, `nib_stages.py`, `brush_sheet.py`,
`wash_stages.py` and `how_to_route_ink.py`) each paint cells on paper and then letter the
names of the columns and rows with the hand. This sibling holds the parts they share, so each
script keeps only what is its own: what goes in a cell, and the names. The lettering is the
library's: the scripts import `LabelStyle`, `label_grid` and `write_over` from `pyntpot.letters`.

- `GridSpec`: a frozen description of a grid's cells. `.boxes()` returns the cells as a list
  of rows, each cell `(x, y, w, h)`; `.height` is the grid's height and `.cell_w` a cell's
  width. Every size is a design value scaled by `unit` and rounded, as the scripts did
  inline, so a grid designed at one width paints at another.
- `sweep_grid`: lays one painted cell in each box of a grid over a copy of the paper, for a
  grid that sweeps one setting across and another down.
- `grid_paper`: the `paper_plate` a grid is painted on, the whole sheet with no foxing.
- `on_paper`: a cell painted over bare white with its crop of that paper multiplied in.
- `SUPERSAMPLE`, `scaled_boxes` and `reduce`: the 2x paint. A figure painted at `SUPERSAMPLE`
  times its size lays its cells in `scaled_boxes(spec, SUPERSAMPLE)`, which is each 1x box
  with all four numbers multiplied (a `GridSpec` built at twice the width would not give
  exactly twice the boxes, because `cell_w` floors). `reduce(rgb, SUPERSAMPLE)` brings the
  finished paint down once with Lanczos, as float32 clipped to 0 to 1, and the names are
  lettered after that at 1x with the 1x boxes, so a label keeps its size.
- `LABELS`: the one `LabelStyle` the line effect, setting and gallery figures letter in.

It does not paint cells, choose names or own any literal a caption or tutorial quotes: each
script keeps its label tuples and lettered names.

Public names it uses: from `pyntpot.ink`, `Canvas`, `PaperStyle`, `Sheet` and `paper_plate`;
from `pyntpot.letters`, `LabelStyle`. It introduces none.
"""

from collections.abc import Callable
from dataclasses import dataclass

import numpy as np
from PIL import Image

from pyntpot.ink import Canvas, PaperStyle, Sheet, paper_plate
from pyntpot.letters import LabelStyle

#: How many times its display size a 2x figure is painted before `reduce` brings it down.
SUPERSAMPLE = 2

Box = tuple[int, int, int, int]


@dataclass(frozen=True)
class GridSpec:
    """The cells of a grid: `cols` by `rows` boxes of `cell_h` pixels, spaced by `gap`.

    `width` is the grid's width in pixels. `left` and `top` are the room before the first cell
    for the rows' and columns' names, `pad_right` and `pad_bottom` the margin after the last.
    `left`, `top`, `cell_h`, `gap`, `pad_right` and `pad_bottom` are design values: each is
    multiplied by `unit` and rounded, so `unit` 1 takes them as pixels. `trailing_gap` adds
    one more `gap` after the last column and the last row. The cell width is what is left of
    `width` shared between the columns.
    """

    width: int
    cols: int
    rows: int
    cell_h: float
    left: float
    top: float
    gap: float = 14
    pad_right: float = 14
    pad_bottom: float = 14
    unit: float = 1.0
    trailing_gap: bool = False

    def _px(self, design: float) -> int:
        """Return a design value scaled by `unit` and rounded to whole pixels."""
        return round(design * self.unit)

    @property
    def cell_w(self) -> int:
        """The width of every cell, in pixels."""
        gaps = self.cols if self.trailing_gap else self.cols - 1
        room = self.width - self._px(self.left) - self._px(self.pad_right)
        return (room - self._px(self.gap) * gaps) // self.cols

    @property
    def height(self) -> int:
        """The grid's height in pixels, to the margin below the last row."""
        gaps = self.rows if self.trailing_gap else self.rows - 1
        cells = self.rows * self._px(self.cell_h) + gaps * self._px(self.gap)
        return self._px(self.top) + cells + self._px(self.pad_bottom)

    def boxes(self) -> list[list[Box]]:
        """Return the cells, a list for each row, each cell `(x, y, w, h)`."""
        left, top, gap = self._px(self.left), self._px(self.top), self._px(self.gap)
        cell_w, cell_h = self.cell_w, self._px(self.cell_h)
        return [
            [
                (left + c * (cell_w + gap), top + r * (cell_h + gap), cell_w, cell_h)
                for c in range(self.cols)
            ]
            for r in range(self.rows)
        ]


#: How the line effect, setting and gallery figures letter their names: the library's own style,
#: with the columns' names 12 pixels above the cells.
LABELS = LabelStyle(col_dy=12)


def sweep_grid(
    paper: np.ndarray,
    boxes: list[list[Box]],
    paint: Callable[[int, int, Box], np.ndarray],
) -> np.ndarray:
    """Lay one painted cell in each box of a grid over a copy of `paper` and return the result.

    `paint(row, col, box)` returns the cell for that box, a float array `(h, w, 3)` of the
    box's own size, so a sweep script holds only how one cell is painted. `paper` is the whole
    image, left bare between the cells, and is not changed.

    Raises:
        ValueError: When a painted cell is not the size of its box.
    """
    out = paper.copy()
    for r, row in enumerate(boxes):
        for c, box in enumerate(row):
            x, y, w, h = box
            cell = paint(r, c, box)
            if cell.shape[:2] != (h, w):
                raise ValueError(f"cell {r},{c} is {cell.shape[:2]}, its box is {(h, w)}")
            out[y : y + h, x : x + w] = cell
    return out


def scaled_boxes(spec: GridSpec, factor: int) -> list[list[Box]]:
    """Return the cells of `spec` with every box number multiplied by `factor`.

    This is the 1x `spec.boxes()` scaled, not a `GridSpec` built at `factor` times the width,
    whose `cell_w` floors and so would not give exactly `factor` times the boxes.
    """
    return [
        [(x * factor, y * factor, w * factor, h * factor) for x, y, w, h in row]
        for row in spec.boxes()
    ]


def reduce(rgb: np.ndarray, factor: int) -> np.ndarray:
    """Return a float `(h, w, 3)` painted at `factor` times its size, brought down once with Lanczos.

    Each channel is resampled as 32-bit float, so nothing is rounded to 8 bits. The result is
    float32, clipped to 0 to 1 (Lanczos overshoots at a hard edge).

    Raises:
        ValueError: When a side of `rgb` is not a multiple of `factor`.
    """
    h, w = rgb.shape[:2]
    if h % factor or w % factor:
        raise ValueError(f"{(h, w)} is not a multiple of {factor} on both sides")
    size = (w // factor, h // factor)
    planes = [
        np.asarray(
            Image.fromarray(rgb[..., c].astype(np.float32)).resize(size, Image.Resampling.LANCZOS)
        )
        for c in range(rgb.shape[2])
    ]
    return np.clip(np.stack(planes, axis=-1), 0.0, 1.0).astype(np.float32)


def grid_paper(sheet: Sheet) -> np.ndarray:
    """Return the `paper_plate` of the whole of `sheet`, with no foxing, at one pixel to one."""
    w, h = sheet.w, sheet.h
    return paper_plate(sheet, Canvas.pixels(w=w, h=h), PaperStyle(paper_foxing=0.0))


def on_paper(laid: np.ndarray, paper: np.ndarray, at: tuple[int, int]) -> np.ndarray:
    """Return a cell painted over bare white with the crop of `paper` at `at` multiplied in.

    `laid` is the cell in wash space, where the paper is 1, and `at` its top left corner on
    `paper`. The result is clipped to 0 to 1 and is float32; neither input is changed.
    """
    x, y = at
    crop = paper[y : y + laid.shape[0], x : x + laid.shape[1]]
    return np.clip(laid * crop, 0.0, 1.0).astype(np.float32)
