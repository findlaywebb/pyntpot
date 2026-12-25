"""The brush sheet: every brush id, stroked once, and the treatments by width, for the reference page.

Two figures, selected by `figure=`. `sheet` strokes every id; `grid` strokes one ink's eight
treatments at three widths, 3, 6 and 12 pixels, with the treatment numbers and their kinds
lettered, because a stroke four pixels wide hides what a treatment does and a twelve-pixel one
shows it.

`brush_from_id` reads a brush id such as `MAJ2-a`: a three-letter prefix, a treatment
row `1` to `8`, a hyphen and an ink colour column. `stamp` lays one stroke of each brush
along a short line and `ink_density` turns the accumulator into ink density on the
paper's tooth. The sheet has one row for each prefix and colour column and one column for
each treatment row, so a row reads left to right from row 1 to row 8. Strokes of one ink
are combined before the ink is composited over the paper.

Public names it uses: from `pyntpot.ink`, `Sheet`, `Canvas`, `PaperStyle`, `paper_plate`,
`brush_from_id`, `brush_ids`, `stamp`, `ink_density`, `rgb`, `composite` and `save_image`; for
the grid's lettering, from `pyntpot.letters`, `Setting`; and `GridSpec`, `LabelStyle` and
`label_grid` from the sibling `labelled_grid.py`, which lays out the cells and letters the names.

Run it with `uv run python examples/brush_sheet.py out/ --figure grid`; it writes
`out/brush-grid.png`. The `sheet` figure writes `out/brush-sheet.png`.
"""

import argparse
import logging
from pathlib import Path

import numpy as np
from labelled_grid import GridSpec, LabelStyle, label_grid

from pyntpot.ink import (
    Canvas,
    Colour,
    PaperStyle,
    Sheet,
    brush_from_id,
    brush_ids,
    composite,
    ink_density,
    paper_plate,
    rgb,
    save_image,
    stamp,
)
from pyntpot.letters import Setting

logger = logging.getLogger(__name__)

# fmt: on

#: The treatment rows on one sheet row, and so the cells across.
COLUMNS = 8
#: One cell's width and height, and the sheet's margin, in pixels.
CELL_W, CELL_H, MARGIN = 96, 40, 16
#: The size of the paper's granulation noise, in pixels.
GRAN_PX = 8.0
#: The seed of the paper's noise, the bristles and the dither the file is written with.
SEED = 11
#: The width every brush is stroked at, in pixels.
STROKE_PX = 4.0

#: The figures, the sheet of every id and the grid of one ink's treatments by width.
FIGURES: tuple[str, ...] = ("sheet", "grid")
#: The grid's width, its widths of stroke, the ink column it strokes and the treatments' kinds.
GRID_W, GRID_WIDTHS, GRID_INK = 960, (3.0, 6.0, 12.0), "MAJ{row}-c"
KINDS = ("wet", "soft", "gritty", "dry", "nib", "pen", "driest", "light nib")
#: The grid's cell height, left margin, top margin and gap, in pixels.
GRID_CELL_H, GRID_LEFT, GRID_TOP, GRID_GAP = 84, 74, 44, 8
#: The size of the grid's labels, in pixels.
LABEL_PX = 20.0
#: How the grid's names are lettered.
LABELS = LabelStyle(px=LABEL_PX, ink=Colour("#3a2c20"), pen_px=1.5, gran_px=GRAN_PX, seed=SEED)


def _cell_line(row: int, column: int) -> np.ndarray:
    """A gentle S-shaped line across one cell of the sheet."""
    x0 = MARGIN + column * CELL_W + 8
    y0 = MARGIN + row * CELL_H + CELL_H / 2
    x = np.linspace(x0, x0 + CELL_W - 20, 60)
    return np.column_stack([x, y0 + 5.0 * np.sin(2 * np.pi * (x - x0) / (CELL_W - 20))])


def sheet_rows() -> list[list[str]]:
    """Return every brush id, a row for each prefix and colour column, treatments 1 to 8 across."""
    rows: dict[tuple[str, str], list[str]] = {}
    for brush_id in brush_ids():
        rows.setdefault((brush_id[:3], brush_id[-1]), []).append(brush_id)
    return list(rows.values())


def _sheet(out_dir: Path) -> Path:
    """Stroke every brush id on the paper, write `brush-sheet.png` into `out_dir` and return its path."""
    rows = sheet_rows()
    w, h = 2 * MARGIN + COLUMNS * CELL_W, 2 * MARGIN + len(rows) * CELL_H
    sheet = Sheet(w=w, h=h, gran_px=GRAN_PX, seed=SEED)
    paper = paper_plate(sheet, Canvas.pixels(w=w, h=h), PaperStyle(paper_foxing=0.0))

    by_ink: dict[str, np.ndarray] = {}
    for index, brush_id in enumerate(brush_id for row in rows for brush_id in row):
        brush, ink_hex = brush_from_id(brush_id, STROKE_PX)
        acc = np.zeros((h, w), np.float32)
        line = _cell_line(*divmod(index, COLUMNS))
        stamp(acc, line, brush, np.random.default_rng(SEED + index))
        density = ink_density(acc, brush, sheet)
        by_ink[ink_hex] = np.maximum(by_ink.get(ink_hex, 0.0), density)

    out = composite([(density, rgb(ink)) for ink, density in by_ink.items()], paper, PaperStyle())
    path = out_dir / "brush-sheet.png"
    save_image(out, path, seed=SEED)
    logger.info("wrote %s", path)
    return path


def _grid(out_dir: Path) -> Path:
    """Stroke the eight treatments of one ink at three widths, write `brush-grid.png` into `out_dir` and return its path."""
    spec = GridSpec(
        GRID_W, COLUMNS, len(GRID_WIDTHS), GRID_CELL_H, GRID_LEFT, GRID_TOP, GRID_GAP, MARGIN, 42
    )
    cell_w, h = spec.cell_w, spec.height
    boxes = spec.boxes()
    sheet = Sheet(w=GRID_W, h=h, gran_px=GRAN_PX, seed=SEED)
    paper = paper_plate(sheet, Canvas.pixels(w=GRID_W, h=h), PaperStyle(paper_foxing=0.0), GRID_W)

    by_ink: dict[str, np.ndarray] = {}
    for r, width in enumerate(GRID_WIDTHS):
        for c in range(COLUMNS):
            brush, ink_hex = brush_from_id(GRID_INK.format(row=c + 1), width)
            x0 = boxes[r][c][0] + 8
            y0 = boxes[r][c][1] + GRID_CELL_H / 2
            t = np.linspace(0.0, 1.0, 80)
            line = np.column_stack(
                [x0 + t * (cell_w - 16), y0 + 0.28 * GRID_CELL_H * np.sin(2 * np.pi * t)]
            )
            acc = np.zeros((h, GRID_W), np.float32)
            stamp(acc, line, brush, np.random.default_rng(SEED + 8 * r + c))
            by_ink[ink_hex] = np.maximum(by_ink.get(ink_hex, 0.0), ink_density(acc, brush, sheet))
    out = composite([(density, rgb(ink)) for ink, density in by_ink.items()], paper, PaperStyle())

    kinds = [
        Setting(
            KINDS[c], LABEL_PX - 3, anchor=(x + w / 2, h - 12), align="middle", backing_wash=False
        )
        for c, (x, _, w, _) in enumerate(boxes[0])
    ]
    columns = [str(c + 1) for c in range(COLUMNS)]
    rows = [f"{width:g} px" for width in GRID_WIDTHS]
    labelled = label_grid(out, boxes, columns, rows, LABELS, extra=kinds)
    path = out_dir / "brush-grid.png"
    save_image(labelled, path, seed=SEED)
    logger.info("wrote %s", path)
    return path


def main(out_dir: Path, figure: str = "sheet") -> Path:
    """Paint one figure and return the path of its PNG in `out_dir`.

    Args:
        out_dir: The directory the image is written into.
        figure: `sheet`, every id stroked once, or `grid`, one ink's treatments by width.

    Returns:
        The path of the image, `brush-sheet.png` or `brush-grid.png`.

    Raises:
        ValueError: When `figure` is not one of `FIGURES`.
    """
    if figure not in FIGURES:
        raise ValueError(f"no such figure {figure!r}; the figures are {', '.join(FIGURES)}")
    return _sheet(out_dir) if figure == "sheet" else _grid(out_dir)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Stroke the brush ids and write a PNG.")
    parser.add_argument("out_dir", type=Path, help="the directory the PNG is written into")
    parser.add_argument("--figure", choices=FIGURES, default="sheet", help="the figure to paint")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO)
    main(args.out_dir, args.figure)
