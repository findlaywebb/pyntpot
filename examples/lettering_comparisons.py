"""How-to: one name written several ways, side by side, each way lettered above its cell.

`FIGURES` lists the figures by name:

- `"traces"`, the default: the hand's own face, Patrick Hand, traced by `centreline` and by
  `outline`, each at 66 pixels and at 22. No other text face comes with the package.
- `"words"`: what `pyntpot letter "Rydal Water"` writes, plainly and with one option changed.
  `paint_word` is the function the command calls. Every cell is shown at one scale.
- `"title-inks"`: a title over a light picture and a dark one, in the nib's own ink and in a pale
  one, set as `how_to_title_on_picture.py` sets it.

It writes `out_dir / "lettering-<figure>.png"`. It paints no map, reads no file and shows no font
but the package's own.

Public names it uses: from `pyntpot.ink`, `Canvas`, `PaperStyle`, `PigmentLayer`, `Sheet`, `composite`,
`paper_plate`, `pigment`, `save_image` and `wash`; from `pyntpot.letters`, `FaceStyle`,
`Hand`, `HandStyle`, `Setting`, `label_grid`, `letter_over` and `paint_word`; `LABELS` and
`grid_paper` from the sibling `labelled_grid.py`. It introduces none.

Run it with::

    uv run python examples/lettering_comparisons.py out/ --figure traces
"""

import argparse
import logging
from pathlib import Path
from typing import Literal

import numpy as np
from labelled_grid import LABELS, grid_paper
from PIL import Image

from pyntpot.ink import (
    Canvas,
    PaperStyle,
    PigmentLayer,
    Sheet,
    composite,
    paper_plate,
    pigment,
    save_image,
    wash,
)
from pyntpot.letters import (
    FaceStyle,
    Hand,
    HandStyle,
    Setting,
    label_grid,
    letter_over,
    paint_word,
)

logger = logging.getLogger(__name__)

#: The pictures `main` paints.
FIGURES: tuple[str, ...] = ("traces", "words", "title-inks")
#: What every cell says.
NAME = "Rydal Water"
#: The figure's width in pixels, the margin round it and between its columns, and the room over
#: each row of cells for their names.
GRID_W, PAD, NAME_H = 720, 12, 40
CELL_W = (GRID_W - 3 * PAD) // 2
#: The seed of the papers, the hand and the dither the file is written with.
SEED = 7

#: How a face is traced, a column each, and the type sizes down a cell with their baselines.
TRACES: tuple[Literal["centreline", "outline"], ...] = ("centreline", "outline")
SIZES: tuple[tuple[float, float], ...] = ((66.0, 78.0), (22.0, 128.0))
TRACES_H = 150

#: The titles' inks, a column each: the nib's own, and a pale one.
INKS: tuple[tuple[str, str], ...] = (("the default ink", "label"), ("#fff6e0", "#fff6e0"))
#: The pictures a title is laid on, a row each: the pigment and strength of its sky, fell and lake.
SCENES: tuple[tuple[tuple[str, float], ...], ...] = (
    (("cerulean", 0.12), ("sap_green", 0.35), ("cerulean", 0.2)),
    (("indigo", 0.5), ("indigo", 0.8), ("indigo", 0.95)),
)
#: A scene's height, and the title's baseline and size as shares of it.
SCENE_H, BASELINE, TITLE = 200, 0.9, 0.12
#: The grain of a scene's paper and of the ink laid on it, in pixels.
GRAN_PX = 5.0

Cell = tuple[str, np.ndarray]


def _traces() -> list[Cell]:
    """Return the name in each trace, large over small, on bare paper."""
    sheet = Sheet(w=CELL_W, h=TRACES_H, gran_px=6.0, seed=SEED)
    cells: list[Cell] = []
    for trace in TRACES:
        hand = Hand(FaceStyle(label_trace=trace), HandStyle())
        cell = grid_paper(sheet)
        for size, y in SIZES:
            setting = Setting(NAME, size, anchor=(CELL_W / 2, y), align="middle")
            cell = letter_over(cell, hand.write(setting, hand.generator(SEED)), gran_px=GRAN_PX)
        cells.append((trace, cell))
    return cells


def _words() -> list[Cell]:
    """Return the word written with each option, every one brought down by the same factor."""
    words = [
        ("no options", paint_word(NAME)),
        ("--ink '#6a2c91'", paint_word(NAME, ink="#6a2c91")),
        ("--seed 3", paint_word(NAME, seed=3)),
        ("--type-size 60", paint_word(NAME, size=60.0)),
    ]
    scale = CELL_W / max(word.shape[1] for _, word in words)
    cells: list[Cell] = []
    for name, word in words:
        image = Image.fromarray((word * 255).round().astype(np.uint8))
        size = (round(image.width * scale), round(image.height * scale))
        resized = image.resize(size, Image.Resampling.LANCZOS)
        cells.append((name, np.asarray(resized, np.float32) / 255))
    return cells


def _scene(strengths: tuple[tuple[str, float], ...]) -> np.ndarray:
    """Return a small picture of a fell over a lake, its sky, fell and lake as named and as strong."""
    sheet = Sheet(w=CELL_W, h=SCENE_H, gran_px=GRAN_PX, seed=SEED)
    paper = paper_plate(sheet, Canvas.pixels(w=CELL_W, h=SCENE_H), PaperStyle())
    yy, xx = np.mgrid[0:SCENE_H, 0:CELL_W]
    share = xx / CELL_W
    skyline = SCENE_H * (0.5 - 0.22 * np.sin(np.pi * share) ** 2 - 0.05 * np.sin(9 * share))
    shore = 0.66 * SCENE_H
    # Each wash runs a little under the next, so that no bare paper shows between two.
    masks = (yy < skyline + 3, (yy >= skyline) & (yy < shore + 5), yy >= shore)
    layers: list[PigmentLayer] = [
        (wash(mask.astype(np.float32), sheet, body=body, pool=0.2), pigment(key).colour.rgb)
        for mask, (key, body) in zip(masks, strengths, strict=True)
    ]
    return composite(layers, paper, PaperStyle())


def _title_inks() -> list[Cell]:
    """Return the title over each scene in each ink, a row to a scene."""
    hand = Hand(FaceStyle(), HandStyle())
    cells: list[Cell] = []
    for strengths in SCENES:
        scene = _scene(strengths)
        for name, ink in INKS:
            at = (CELL_W / 2, BASELINE * SCENE_H)
            setting = Setting(NAME, TITLE * SCENE_H, anchor=at, align="middle", ink=ink)
            marks = hand.write(setting, hand.generator(SEED))
            cells.append((name, letter_over(scene, marks, gran_px=GRAN_PX)))
    return cells


def main(out_dir: Path, *, figure: str = "traces") -> Path:
    """Write the name each way of one figure, two cells across, and save the picture.

    Args:
        out_dir: Where the picture is written; created when missing.
        figure: The picture, one of `FIGURES`.

    Returns:
        The path of the saved picture, `out_dir / "lettering-<figure>.png"`.

    Raises:
        ValueError: When `figure` is not one of `FIGURES`.
    """
    if figure not in FIGURES:
        raise ValueError(f"no such figure {figure!r}; the figures are {', '.join(FIGURES)}")
    cells = {"traces": _traces, "words": _words, "title-inks": _title_inks}[figure]()
    cell_h = max(cell.shape[0] for _, cell in cells)
    boxes = [
        (PAD + i % 2 * (CELL_W + PAD), NAME_H + i // 2 * (cell_h + NAME_H), CELL_W, cell_h)
        for i in range(len(cells))
    ]
    grid = grid_paper(Sheet(w=GRID_W, h=boxes[-1][1] + cell_h + PAD, gran_px=6.0, seed=SEED))
    for (x, y, w, h), (_, cell) in zip(boxes, cells, strict=True):
        cell_h, cell_w = cell.shape[:2]
        left, top = x + (w - cell_w) // 2, y + (h - cell_h) // 2
        grid[top : top + cell_h, left : left + cell_w] = cell
    names = [
        Setting(
            name,
            LABELS.px,
            anchor=(x + w / 2, y - LABELS.col_dy),
            align="middle",
            backing_wash=False,
        )
        for (name, _), (x, y, w, _) in zip(cells, boxes, strict=True)
    ]
    lettered = label_grid(grid, [boxes], ("",) * len(boxes), ("",), LABELS, extra=names)
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"lettering-{figure}.png"
    save_image(lettered, path, seed=SEED)
    logger.info("wrote %s", path)
    return path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Write one name several ways, side by side.")
    parser.add_argument("out_dir", type=Path, help="where the picture is written")
    parser.add_argument("--figure", choices=FIGURES, default="traces", help="the picture")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO)
    main(args.out_dir, figure=args.figure)
