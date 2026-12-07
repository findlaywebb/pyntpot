"""The Cased strokes page's opening program: one stroke over a wash, with a casing under it.

Run it with `uv run python examples/opening_cased_strokes.py out/`; it writes
`out/opening_cased_strokes.png`.
"""

import sys
from pathlib import Path

import numpy as np

from pyntpot.ink import (
    PIGMENTS,
    Canvas,
    Casing,
    Colour,
    PaperStyle,
    Sheet,
    brush_from_id,
    casing,
    composite,
    ink_density,
    paper_plate,
    rgb,
    save_image,
    stamp,
    wash,
)

#: The picture's width and height in pixels, and the seed of the paper and the brush.
W, H, SEED = 360, 160, 7


def main(out_dir: Path) -> Path:
    """Case one stroke over a wash of wood and return the path of `opening_cased_strokes.png`."""
    sheet = Sheet(w=W, h=H, gran_px=8.0, seed=SEED)
    paper = paper_plate(sheet, Canvas.pixels(w=W, h=H), PaperStyle())

    # The ground is a wash of wood over white, where the paper is 1.
    white = np.ones((H, W, 3), np.float32)
    wood = wash(np.ones((H, W), np.float32), sheet, body=0.8, pool=0.0)
    ground = composite([(wood, rgb(PIGMENTS["wood"]))], white, PaperStyle())

    t = np.linspace(0.0, 1.0, 70)
    line = np.column_stack([20 + t * (W - 40), H / 2 + 0.2 * H * np.sin(2 * np.pi * t)])
    brush, ink_hex = brush_from_id("MAJ2-b", 6.0)
    acc = np.zeros((H, W), np.float32)
    stamp(acc, line, brush, np.random.default_rng(SEED))
    density = ink_density(acc, brush, sheet)

    # The effect goes down first, with the stroke's density as its mask. Then the stroke.
    ring = Casing(width_px=3.0, colour=Colour("#ffffff"), strength=1.0)
    under = casing(ground, density, ring, paper=None)
    out = composite([(density, rgb(ink_hex))], under, PaperStyle()) * paper

    path = out_dir / "opening_cased_strokes.png"
    save_image(out, path, seed=SEED)
    return path


if __name__ == "__main__":
    main(Path(sys.argv[1]))
