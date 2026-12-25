"""The Pictures page's opening program: three hills washed far to near, and a name beneath.

Run it with `uv run python examples/opening_pictures.py out/`; it writes
`out/opening-pictures.png`.
"""

import sys
from pathlib import Path

import numpy as np

from pyntpot.ink import (
    PIGMENTS,
    Canvas,
    PaperStyle,
    PigmentLayer,
    Sheet,
    composite,
    paper_plate,
    rgb,
    save_image,
    wash,
)
from pyntpot.letters import FaceStyle, Hand, HandStyle, Setting, letter_over

#: The picture's width and height in pixels, the paper's grain in pixels, and the seed.
W, H, GRAN_PX, SEED = 420, 280, 8.0, 21
#: The hills, far to near: a pigment, the row of the ridge and how many crests it has.
HILLS: tuple[tuple[str, float, float], ...] = (
    ("wetland", 70.0, 1.5),
    ("rock", 105.0, 2.5),
    ("heath", 140.0, 4.0),
)
#: The row the hills stand on, and the bare margin at each side, in pixels.
SHORE, MARGIN = 200, 30


def main(out_dir: Path) -> Path:
    """Wash three hills, write "Derwentwater" under them and return the picture's path."""
    sheet = Sheet(w=W, h=H, gran_px=GRAN_PX, seed=SEED)
    paper = paper_plate(sheet, Canvas.pixels(w=W, h=H), PaperStyle())

    # Every hill is a mask: the ground under a ridge line, down to the shore.
    yy, xx = np.mgrid[0:H, 0:W]
    layers: list[PigmentLayer] = []
    for key, top, crests in HILLS:
        ridge = top + 18 * np.sin(crests * 2 * np.pi * xx / W + top)
        cover = ((yy >= ridge) & (yy < SHORE) & (xx > MARGIN) & (xx < W - MARGIN)).astype(
            np.float32
        )
        layers.append((wash(cover, sheet, body=0.5, pool=0.25), rgb(PIGMENTS[key])))
    painted = composite(layers, paper, PaperStyle())

    # The name is written by the hand and laid over the paint.
    hand = Hand(FaceStyle(), HandStyle())
    name = Setting("Derwentwater", 30.0, anchor=(W / 2, 248.0), align="middle")
    out = letter_over(painted, hand.write(name, hand.generator(SEED)), gran_px=GRAN_PX)

    path = out_dir / "opening-pictures.png"
    save_image(out, path, seed=SEED)
    return path


if __name__ == "__main__":
    main(Path(sys.argv[1]))
