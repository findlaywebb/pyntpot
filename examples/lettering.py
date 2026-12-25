"""Rung 6 of the tutorial: a name written by hand with a nib, laid over the paper.

The hand sets "Ambleside" along a gentle sine across the middle of a 360 by 240 picture, and
`letter_over` strokes its marks with the nib and lays them over the cream paper.

Public names it introduces: from `pyntpot.letters`, `FaceStyle` and `HandStyle` (the
face and the hand's style), `Hand` (which writes a `Setting` as a list of `Mark`) and
`letter_over` (the marks stroked with the nib onto a plate twice the picture's size, which
is brought down and laid over the picture by its alpha; `gran_px` is the grain of the
paper under it). From `pyntpot.ink` it uses `Sheet`, `Canvas`, `PaperStyle`,
`paper_plate` and `save_image`, met in earlier rungs.

It writes one file into the directory it is given, the finished image `lettering.png`.
Every seed is fixed, so one run writes the same file. The setting takes its default ink,
and the nib its default style.

Run it with:

    uv run python examples/lettering.py out/
"""

import argparse
import logging
from pathlib import Path

import numpy as np

from pyntpot.ink import Canvas, PaperStyle, Sheet, paper_plate, save_image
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
W, H = 360, 240
#: The size of the paper's granulation noise, in pixels.
GRAN_PX = 3.0
#: The seed of the paper's noise, the hand and the dither the file is written with.
SEED = 7
#: The name the hand writes.
NAME = "Ambleside"
#: The name's type size, in pixels.
NAME_PX = 36.0


def _line() -> np.ndarray:
    """Return a gentle sine across the middle half of the canvas, in display pixels."""
    x = np.linspace(W / 4, 3 * W / 4, 60)
    y = H / 2 + 0.04 * H * np.sin(2 * np.pi * (x - W / 4) / (W / 2))
    return np.column_stack([x, y])


def main(out_dir: Path) -> Path:
    """Write a hand-lettered name over the paper and return the finished image's path.

    Args:
        out_dir: The directory the finished image is written into.

    Returns:
        The path of the finished image, `lettering.png`.
    """
    out_dir.mkdir(parents=True, exist_ok=True)
    sheet = Sheet(w=W, h=H, gran_px=GRAN_PX, seed=SEED)
    canvas = Canvas.pixels(w=W, h=H)
    paper = paper_plate(sheet, canvas, PaperStyle())

    hand = Hand(FaceStyle(), HandStyle())
    marks: list[Mark] = hand.write(Setting(NAME, NAME_PX, path=_line()), hand.generator(SEED))

    out = letter_over(paper, marks, gran_px=GRAN_PX)

    path = out_dir / "lettering.png"
    save_image(out, path, seed=SEED)
    logger.info("wrote %s", path)
    return path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Letter a name over the paper and write a PNG.")
    parser.add_argument("out_dir", type=Path, help="the directory to write the images into")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO)
    main(args.out_dir)
