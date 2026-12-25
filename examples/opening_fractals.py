"""The Fractals page's opening program: four maps, applied again and again, washed as a fern.

Run it with `uv run python examples/opening_fractals.py out/`; it writes
`out/opening_fractals.png`.
"""

import sys
from pathlib import Path

import numpy as np

from pyntpot.ink import (
    PAINTERS_PIGMENTS,
    Canvas,
    PaperStyle,
    Sheet,
    composite,
    paper_plate,
    rgb,
    save_image,
    wash,
)

#: The picture's width and height in pixels, and the seed of the paper and the points.
W, H, SEED = 300, 420, 7
#: Barnsley's four maps, each `a, b, c, d, e, f` of `x' = a x + b y + e`, `y' = c x + d y + f`.
MAPS = np.array(
    [
        [0.0, 0.0, 0.0, 0.16, 0.0, 0.0],
        [0.85, 0.04, -0.04, 0.85, 0.0, 1.6],
        [0.2, -0.26, 0.23, 0.22, 0.0, 1.6],
        [-0.15, 0.28, 0.26, 0.24, 0.0, 0.44],
    ]
)
#: How often each map is chosen.
PROBABILITIES = (0.01, 0.85, 0.07, 0.07)


def main(out_dir: Path) -> Path:
    """Wash a Barnsley fern and return the path of `opening_fractals.png`."""
    sheet = Sheet(w=W, h=H, gran_px=8.0, seed=SEED)
    paper = paper_plate(sheet, Canvas.pixels(w=W, h=H), PaperStyle())

    # The rule: move every point by one of the four maps, chosen at random, sixty times over.
    rng = np.random.default_rng(SEED)
    x, y = np.zeros(40_000), np.zeros(40_000)
    for _ in range(60):
        a, b, c, d, e, f = MAPS[rng.choice(4, size=x.size, p=PROBABILITIES)].T
        x, y = a * x + b * y + e, c * x + d * y + f

    # The fern is about 5 wide and 10 tall: count the points that land in each pixel.
    rows, columns = H - 20 - 38 * y, W / 2 + 38 * x
    counts, _, _ = np.histogram2d(rows, columns, bins=(H, W), range=((0, H), (0, W)))
    density = wash(np.minimum(counts, 1.0).astype(np.float32), sheet, body=0.7, pool=0.2)
    out = composite([(density, rgb(PAINTERS_PIGMENTS["sap_green"]))], paper, PaperStyle())

    path = out_dir / "opening_fractals.png"
    save_image(out, path, seed=SEED)
    return path


if __name__ == "__main__":
    main(Path(sys.argv[1]))
