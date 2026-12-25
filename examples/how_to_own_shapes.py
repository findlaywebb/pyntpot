"""How-to: paint a picture from your own outline and your own path.

A hand-drawn outline of a fell, a list of (x, y) points you could have read from anywhere,
is rasterised into a coverage mask with Pillow's `ImageDraw`, and the mask is faded out over
its lowest part so the fell has no ruled foot. `wash` lays the mask as a wash on the paper
in the `water` pigment, a pen nib (`brush_from_id`, `stamp`, `ink_density`) strokes the
outline's edge as a line that swells and thins (`stamp`'s `wprof`), and the hand sets
"Skiddaw" along a path of your own (a `Setting` with a `path`, centred below the fell and
as long as the name is wide), which `letter_over` strokes with the nib and lays over the
painting.

Public names it uses, all met in the tutorial: from `pyntpot.ink`, `Sheet`, `Canvas`,
`PaperStyle`, `PIGMENTS`, `brush_from_id`, `composite`, `ink_density`,
`paper_plate`, `rgb`, `save_image`, `stamp` and `wash`; from `pyntpot.letters`, `FaceStyle`,
`Hand`, `HandStyle`, `Mark`, `Setting` and `letter_over`. What is new is where the shapes come from: the mask is rasterised from a
polygon and the line and the lettering path are your own points.

It writes one file into the directory it is given, the finished image `own-shapes.png`.
Every seed is fixed.

Run it with:

    uv run python examples/how_to_own_shapes.py out/
"""

import argparse
import logging
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from pyntpot.ink import (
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
#: The seed of the paper's noise, the line and the dither the file is written with.
SEED = 5
#: The hand's seed, chosen so that the name has even spacing.
HAND_SEED = 2
#: The name the hand writes.
NAME = "Skiddaw"
#: The size the name is set at, in pixels.
NAME_PX = 38.0

#: Where the fell's filled foot is, and how many pixels above it the wash fades out over.
FOOT, FADE = 262, 60

#: A fell's skyline, left to right, as (x, y) points on the canvas. Yours can come from anywhere.
SKYLINE: tuple[tuple[float, float], ...] = (
    (40, 250),
    (95, 205),
    (140, 215),
    (205, 120),
    (245, 105),
    (285, 140),
    (330, 170),
    (375, 150),
    (440, 250),
)


def _smoothed(points: tuple[tuple[float, float], ...], rounds: int = 3) -> np.ndarray:
    """Return the points with each corner cut `rounds` times, ends kept, so the line curves."""
    line = np.array(points, np.float64)
    for _ in range(rounds):
        near, far = 0.75 * line[:-1] + 0.25 * line[1:], 0.25 * line[:-1] + 0.75 * line[1:]
        line = np.vstack([line[:1], np.column_stack([near, far]).reshape(-1, 2), line[-1:]])
    return line


def _outline_mask(skyline: np.ndarray) -> np.ndarray:
    """Return the skyline closed along the bottom and filled, as a 0 to 1 coverage mask that fades out over the lowest `FADE` pixels."""
    image = Image.new("L", (W, H), 0)
    corners = [(float(x), float(y)) for x, y in skyline]
    ImageDraw.Draw(image).polygon(
        [*corners, (corners[-1][0], FOOT), (corners[0][0], FOOT)], fill=255
    )
    ramp = np.clip((FOOT - np.arange(H)) / FADE, 0.0, 1.0)[:, None]
    return np.asarray(image, np.float32) / 255 * ramp


def _lettering_path() -> np.ndarray:
    """Return a gentle rise below the fell, in display pixels, as long as the name is wide and centred."""
    width, _ = Hand(FaceStyle(), HandStyle()).measure(NAME, NAME_PX)
    x = np.linspace(0.5 * (W - width), 0.5 * (W + width), 50)
    y = 298 - 8 * np.sin(np.pi * (x - x[0]) / width)
    return np.column_stack([x, y])


def main(out_dir: Path) -> Path:
    """Wash a hand-drawn fell, ink its skyline, letter its name, and return the image's path.

    Args:
        out_dir: The directory the finished image is written into.

    Returns:
        The path of the finished image, `own-shapes.png`.
    """
    out_dir.mkdir(parents=True, exist_ok=True)
    sheet = Sheet(w=W, h=H, gran_px=GRAN_PX, seed=SEED)
    canvas = Canvas.pixels(w=W, h=H)
    paper = paper_plate(sheet, canvas, PaperStyle())

    skyline = _smoothed(SKYLINE)
    density = wash(_outline_mask(skyline), sheet, body=0.6, pool=0.3)

    brush, ink_hex = brush_from_id("MAJ6-e", 3.0)
    acc = np.zeros((H, W), np.float32)
    swell = 0.65 + 0.35 * np.sin(np.linspace(0.0, 4.5 * np.pi, 24) + 0.5)
    stamp(acc, skyline, brush, np.random.default_rng(SEED), wprof=swell)
    line_density = ink_density(acc, brush, sheet)
    painted = composite(
        [(density, rgb(PIGMENTS["water"])), (line_density, rgb(ink_hex))], paper, PaperStyle()
    )

    hand = Hand(FaceStyle(), HandStyle())
    marks: list[Mark] = hand.write(
        Setting(NAME, NAME_PX, path=_lettering_path()), hand.generator(HAND_SEED)
    )
    out = letter_over(painted, marks, gran_px=GRAN_PX)

    path = out_dir / "own-shapes.png"
    save_image(out, path, seed=SEED)
    logger.info("wrote %s", path)
    return path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Paint a picture from your own shapes and write a PNG."
    )
    parser.add_argument("out_dir", type=Path, help="the directory to write the images into")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO)
    main(args.out_dir)
