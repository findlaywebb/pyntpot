"""Rung 7 of the tutorial: composition, a wash, a brush stroke and a name on one sheet.

On a 480 by 320 sheet of cream paper a water wash fills a disc and one wet `RIV1-a`
brush stroke in burnt sienna runs along a sine under it; both are composited over the
paper. The hand then sets "Keswick" along a path as long as the word is wide, centred on
the disc and above the stroke, and `letter_over` strokes its marks with the nib and lays
them over the painted paper.

Public names: nothing new. It puts together what earlier rungs introduced: from
`pyntpot.ink`, `Sheet`, `Canvas`, `PaperStyle`, `paper_plate`, `wash`, `PIGMENTS`,
`PAINTERS_PIGMENTS`, `rgb`, `BrushStyle`, `brush_from_id`, `stamp`, `ink_density`, `composite` and
`save_image`; from `pyntpot.letters`, `FaceStyle`, `HandStyle`, `Hand`, `Setting`,
`Mark` and `letter_over`.

It writes one file into the directory it is given, the finished image `composition.png`.
Every seed is fixed, so one run writes the same file. The setting takes its default ink.

Run it with:

    uv run python examples/composition.py out/
"""

import argparse
import logging
from pathlib import Path

import numpy as np

from pyntpot.ink import (
    PAINTERS_PIGMENTS,
    PIGMENTS,
    Canvas,
    PaperStyle,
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
    Mark,
    Setting,
    letter_over,
)

logger = logging.getLogger(__name__)

#: The image's width and height, in pixels.
W, H = 480, 320
#: The size of the paper's granulation noise, in pixels.
GRAN_PX = 3.0
#: The seed of the paper's noise, the stroke, the hand and the dither the file is written with.
SEED = 7
#: The name the hand writes.
NAME = "Keswick"
#: The size the name is set at, in pixels.
NAME_PX = 46.0


def _line() -> np.ndarray:
    """Return a nearly level line, as long as the name is wide and centred on the disc, in display pixels."""
    width, _ = Hand(FaceStyle(), HandStyle()).measure(NAME, NAME_PX)
    x = np.linspace(0.5 * (W - width), 0.5 * (W + width), 40)
    y = 0.45 * H - 0.02 * H * (x - x[0]) / width
    return np.column_stack([x, y])


def _wash_and_stroke(sheet: Sheet) -> tuple[np.ndarray, np.ndarray, str]:
    """Return a water wash's density over a disc, one wet brush stroke's density and its colour."""
    yy, xx = np.mgrid[0:H, 0:W]
    disc = ((xx - W / 2) ** 2 + (yy - 0.46 * H) ** 2 <= (0.36 * min(W, H)) ** 2).astype(np.float32)
    wash_density = wash(disc, sheet, body=0.6, pool=0.3)

    brush, _ = brush_from_id("RIV1-a", 6.0)
    acc = np.zeros((H, W), np.float32)
    x = np.linspace(0.1 * W, 0.9 * W, 200)
    line = np.column_stack([x, 0.74 * H + 0.04 * H * np.sin(2 * np.pi * x / W)])
    stamp(acc, line, brush, np.random.default_rng(SEED))
    stroke_density = ink_density(acc, brush, sheet)
    return wash_density, stroke_density, PAINTERS_PIGMENTS["burnt_sienna"]


def main(out_dir: Path) -> Path:
    """Paint a wash and a stroke, write a name over them, and return the finished image's path.

    Args:
        out_dir: The directory the finished image is written into.

    Returns:
        The path of the finished image, `composition.png`.
    """
    out_dir.mkdir(parents=True, exist_ok=True)
    sheet = Sheet(w=W, h=H, gran_px=GRAN_PX, seed=SEED)
    canvas = Canvas.pixels(w=W, h=H)
    paper = paper_plate(sheet, canvas, PaperStyle())

    wash_density, stroke_density, stroke_hex = _wash_and_stroke(sheet)
    paper = composite(
        [(wash_density, rgb(PIGMENTS["water"])), (stroke_density, rgb(stroke_hex))],
        paper,
        PaperStyle(),
    )

    hand = Hand(FaceStyle(), HandStyle())
    marks: list[Mark] = hand.write(Setting(NAME, NAME_PX, path=_line()), hand.generator(SEED))

    out = letter_over(paper, marks, gran_px=GRAN_PX)

    path = out_dir / "composition.png"
    save_image(out, path, seed=SEED)
    logger.info("wrote %s", path)
    return path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Paint a wash, a stroke and a name and write a PNG."
    )
    parser.add_argument("out_dir", type=Path, help="the directory to write the images into")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO)
    main(args.out_dir)
