"""The Curves page's opening program: one rule, stepped and drawn with the pen.

Run it with `uv run python examples/opening_curves.py out/`; it writes `out/opening-curves.png`.
"""

import sys
from pathlib import Path

import numpy as np

from pyntpot.ink import (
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
)

#: The picture's side in pixels, and the seed of the paper and the pen.
SIDE, SEED = 360, 5


def main(out_dir: Path) -> Path:
    """Draw a five-petalled rose with the pen and return the path of `opening-curves.png`."""
    sheet = Sheet(w=SIDE, h=SIDE, gran_px=8.0, seed=SEED)
    paper = paper_plate(sheet, Canvas.pixels(w=SIDE, h=SIDE), PaperStyle())

    # The rule: a radius for every angle `t`. Step `t`, and the points are the curve.
    t = np.linspace(0.0, np.pi, 2000)
    radius = 0.42 * SIDE * np.cos(5 * t)
    curve = np.column_stack([SIDE / 2 + radius * np.cos(t), SIDE / 2 + radius * np.sin(t)])

    pen, ink_hex = brush_from_id("MAJ6-e", 3.0)
    acc = np.zeros((SIDE, SIDE), np.float32)
    stamp(acc, curve, pen, np.random.default_rng(SEED))
    out = composite([(ink_density(acc, pen, sheet), rgb(ink_hex))], paper, PaperStyle())

    path = out_dir / "opening-curves.png"
    save_image(out, path, seed=SEED)
    return path


if __name__ == "__main__":
    main(Path(sys.argv[1]))
