"""The Symmetry page's opening program: half a petal, mirrored, then turned six times.

Run it with `uv run python examples/opening_symmetry.py out/`; it writes
`out/opening-symmetry.png`.
"""

import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from pyntpot.ink import (
    PIGMENTS,
    Canvas,
    PaperStyle,
    Sheet,
    composite,
    paper_plate,
    rgb,
    save_image,
    wash,
)

#: The picture's side in pixels, and the seed of the paper.
SIDE, SEED = 360, 9
#: Half a petal, drawn once: each point a radius, as a share of the reach, and an angle in degrees.
HALF_PETAL: list[tuple[float, float]] = [(0.15, 0.0), (0.45, 13.0), (0.75, 9.0), (0.95, 0.0)]


def main(out_dir: Path) -> Path:
    """Wash a six-petalled rosette and return the path of `opening-symmetry.png`."""
    sheet = Sheet(w=SIDE, h=SIDE, gran_px=8.0, seed=SEED)
    paper = paper_plate(sheet, Canvas.pixels(w=SIDE, h=SIDE), PaperStyle())

    # Mirror: the same points with the angle negated close the petal.
    petal = HALF_PETAL + [(r, -a) for r, a in reversed(HALF_PETAL)]
    mask = Image.new("L", (SIDE, SIDE), 0)
    # Rotation: add 60 degrees to every angle, six times round.
    for turn in range(0, 360, 60):
        angles = np.radians([a + turn for _, a in petal])
        radii = 0.45 * SIDE * np.array([r for r, _ in petal])
        xs, ys = SIDE / 2 + radii * np.cos(angles), SIDE / 2 + radii * np.sin(angles)
        ImageDraw.Draw(mask).polygon(list(zip(xs, ys, strict=True)), fill=255)

    density = wash(np.asarray(mask, np.float32) / 255, sheet, body=0.6, pool=0.4)
    out = composite([(density, rgb(PIGMENTS["water"]))], paper, PaperStyle())

    path = out_dir / "opening-symmetry.png"
    save_image(out, path, seed=SEED)
    return path


if __name__ == "__main__":
    main(Path(sys.argv[1]))
