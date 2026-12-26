"""One small painting built up a layer at a time, in the painter's order.

Six cells, each the one before with one more layer: bare paper; a wash of blue for a lake; a
brush stroke of burnt sienna for a path; a second wash, a yellow ochre hill, glazed where it crosses
the lake; a pen line along the hill's edge; and the hand's "Keswick", with the backing wash the
nib lifts under it. They are the six sections of `docs/explanation/the-painters-order.md`, in
its order. Every cell is painted from the same seeds, so a cell differs from the one before by
its new layer and by nothing else.

Run it with `uv run python examples/painting_stages.py out/`; it writes
`out/painting-stages.png`. `--size` sets the image's width in pixels, 720 by default, and the
rest scales with it. It is a picture of the order, not a tutorial: `composition.py` is the
program that puts the layers together in one go.

Public names it uses: from `pyntpot.ink`, `Sheet`, `Canvas`, `PaperStyle`, `BrushStyle`,
`PigmentLayer`, `PAINTERS_PIGMENTS`, `PAINTERS_TRANSPARENCY`, `rgb`, `paper_plate`, `wash`,
`brush_from_id`, `stamp`, `ink_density`, `composite` and `save_image`; from `pyntpot.letters`,
`FaceStyle`, `HandStyle`, `Hand`, `Setting`, `NibStyle`, `NibGroups`, `letter_over` and
`label_grid`; `LABELS`, `GridSpec` and `grid_paper` from the sibling `labelled_grid.py`. It
introduces none.
"""

import argparse
import logging
from pathlib import Path

import numpy as np
from labelled_grid import LABELS, GridSpec, grid_paper

from pyntpot.ink import (
    PAINTERS_PIGMENTS,
    PAINTERS_TRANSPARENCY,
    BrushStyle,
    Canvas,
    PaperStyle,
    PigmentLayer,
    Sheet,
    brush_from_id,
    composite,
    ink_density,
    paper_plate,
    rgb,
    save_image,
    stamp,
    wash,
)
from pyntpot.letters import (
    FaceStyle,
    Hand,
    HandStyle,
    NibGroups,
    NibStyle,
    Setting,
    label_grid,
    letter_over,
)

logger = logging.getLogger(__name__)

#: The layers in the order they go down, as each cell is lettered.
STAGES: tuple[str, ...] = ("paper", "wash", "brush", "pigments", "pen", "hand")
#: The figure's design width, in pixels, and a cell's design height.
DESIGN_W, CELL_H = 720, 196
#: The size of the paper's granulation noise, in pixels at the design width.
GRAN_PX = 5.0
#: The seed of the paper's noise, the bristles, the hand and the dither the file is written with.
SEED = 7
#: The name the hand writes, and its type size in pixels at the design width.
NAME, NAME_PX = "Keswick", 46.0
#: How far down a cell the hill's foot is, as a share of its height.
HILL_FOOT = 0.7


def _hill(x: np.ndarray, w: int, h: int) -> np.ndarray:
    """The height of the hill's edge at each `x`, in pixels down a cell `w` by `h`."""
    t = x / w
    peak = 0.5 * np.exp(-(((t - 0.68) / 0.15) ** 2)) + 0.25 * np.exp(-(((t - 0.46) / 0.1) ** 2))
    return h * (HILL_FOOT + 0.02 - peak)


def _washes(sheet: Sheet) -> tuple[np.ndarray, np.ndarray]:
    """The densities of the lake's wash and the hill's, which cross in the middle of the cell."""
    w, h = sheet.w, sheet.h
    yy, xx = np.mgrid[0:h, 0:w]
    lake = np.hypot((xx - 0.36 * w) / (0.3 * w), (yy - 0.56 * h) / (0.24 * h)) <= 1
    hill = (yy > _hill(xx, w, h)) & (yy < HILL_FOOT * h)
    return (
        wash(lake.astype(np.float32), sheet, body=0.42, pool=0.4),
        wash(hill.astype(np.float32), sheet, body=0.6, pool=0.4),
    )


def _stroke(
    sheet: Sheet, brush_id: str, width_px: float, line: np.ndarray
) -> tuple[np.ndarray, str]:
    """The density of one stroke of a brush of the sheet along `line`, and the brush's own ink."""
    brush, ink = brush_from_id(brush_id, width_px, style=BrushStyle())
    acc = np.zeros((sheet.h, sheet.w), np.float32)
    stamp(acc, line, brush, np.random.default_rng(SEED))
    return ink_density(acc, brush, sheet), ink


def _cells(w: int, h: int, unit: float) -> list[np.ndarray]:
    """Paint the picture `w` by `h` pixels six times, each with one more of `STAGES`."""
    sheet = Sheet(w=w, h=h, gran_px=GRAN_PX * unit, seed=SEED)
    paper = paper_plate(sheet, Canvas.pixels(w=w, h=h), PaperStyle(paper_foxing=0.0))
    lake, hill = _washes(sheet)
    x = np.linspace(0.06 * w, 0.94 * w, 200)
    path = np.column_stack([x, 0.87 * h - 0.05 * h * np.sin(2 * np.pi * x / w)])
    track, _ = _stroke(sheet, "MAJ2-a", 9.0 * unit, path)
    ridge = np.linspace(0.32 * w, 0.93 * w, 200)
    line, ink = _stroke(
        sheet, "MAJ6-e", 2.4 * unit, np.column_stack([ridge, _hill(ridge, w, h) - 1.5 * unit])
    )

    def tube(density: np.ndarray, name: str) -> PigmentLayer:
        """A density laid in a painter's pigment."""
        return density, rgb(PAINTERS_PIGMENTS[name]), PAINTERS_TRANSPARENCY[name]

    layers: list[PigmentLayer] = [
        tube(lake, "ultramarine"),
        tube(track, "burnt_sienna"),
        tube(hill, "yellow_ochre"),
        (line, rgb(ink)),
    ]
    cells = [paper] + [composite(layers[:n], paper, PaperStyle()) for n in range(1, 5)]
    hand = Hand(FaceStyle(), HandStyle())
    name = Setting(NAME, NAME_PX * unit, anchor=(0.56 * w, 0.68 * h), align="middle")
    marks = hand.write(name, hand.generator(SEED))
    nib = NibGroups(nib=NibStyle(label_size_px=NAME_PX * unit, label_pen_width_px=2.8 * unit))
    dark = np.clip(lake + hill, 0.0, 1.0)
    return [*cells, letter_over(cells[-1], marks, nib, gran_px=GRAN_PX * unit, dark=dark)]


def main(out_dir: Path, size: int = DESIGN_W) -> Path:
    """Paint the picture layer by layer, write it into `out_dir` and return its path.

    Args:
        out_dir: The directory the image is written into.
        size: The image's width in pixels; its height follows its rows.

    Returns:
        The path of the image, `painting-stages.png`.
    """
    unit = size / DESIGN_W
    spec = GridSpec(size, 2, 3, CELL_H, 12, 40, gap=12, pad_right=12, pad_bottom=12, unit=unit)
    name_h = round(28 * unit)
    boxes = [
        (x, y + row * name_h, w, h)
        for row, cells in enumerate(spec.boxes())
        for x, y, w, h in cells
    ]
    height = spec.height + 2 * name_h
    out = grid_paper(Sheet(w=size, h=height, gran_px=GRAN_PX * unit, seed=SEED))
    for (x, y, w, h), cell in zip(boxes, _cells(boxes[0][2], boxes[0][3], unit), strict=True):
        out[y : y + h, x : x + w] = cell
    style = LABELS.scaled(unit)
    names = [
        Setting(
            stage,
            style.px,
            anchor=(x + w / 2, y - style.col_dy),
            align="middle",
            backing_wash=False,
        )
        for stage, (x, y, w, _) in zip(STAGES, boxes, strict=True)
    ]
    lettered = label_grid(out, [boxes], ("",) * len(boxes), ("",), style, extra=names)
    path = out_dir / "painting-stages.png"
    save_image(lettered, path, seed=SEED)
    logger.info("wrote %s", path)
    return path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Paint one picture a layer at a time.")
    parser.add_argument("out_dir", type=Path, help="the directory the PNG is written into")
    parser.add_argument("--size", type=int, default=DESIGN_W, help="the image's width in pixels")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO)
    main(args.out_dir, args.size)
