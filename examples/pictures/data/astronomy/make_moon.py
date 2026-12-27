"""Rebuild `moon-albedo.jpg` and `moon.npz` from NASA's CGI Moon Kit, downloaded as `README.md` lists.

It fetches nothing: give it the folder that holds the colour map and the elevation map.
"""

import argparse
from pathlib import Path

import numpy as np
from PIL import Image

#: Width and height of the albedo map and of the relief map.
ALBEDO, RELIEF = (2880, 1440), (1440, 720)
#: The JPEG quality of the albedo, and the step the heights are rounded to, in metres.
QUALITY, STEP_M = 85, 10
#: The kit's unsigned elevation counts half metres, from 10 km below the 1737.4 km sphere.
COUNT_M, FLOOR_M = 0.5, -10_000.0


def albedo(path: Path) -> Image.Image:
    """The colour map as grey, equirectangular, longitude 0 in the middle."""
    return Image.open(path).convert("L").resize(ALBEDO, Image.Resampling.LANCZOS)


def heights(path: Path) -> np.ndarray:
    """Heights in metres above the 1737.4 km sphere, north first, longitude 0 in the middle."""
    counts = np.asarray(Image.open(path), np.float32)
    high = Image.fromarray(counts * COUNT_M + FLOOR_M)
    small = np.asarray(high.resize(RELIEF, Image.Resampling.BOX))
    return ((small / STEP_M).round() * STEP_M).astype(np.int16)


def main() -> None:
    """Write `moon.npz` beside this script from the folder of sources named."""
    ask = argparse.ArgumentParser(description=__doc__)
    ask.add_argument("sources", type=Path, help="the folder of downloaded sources")
    ask.add_argument("--out", type=Path, default=Path(__file__).parent, help="where to write")
    given = ask.parse_args()
    Image.MAX_IMAGE_PIXELS = None
    grey = albedo(given.sources / "lroc_color_poles_4k.tif")
    grey.save(given.out / "moon-albedo.jpg", quality=QUALITY, optimize=True)
    high = heights(given.sources / "ldem_16_uint.tif")
    np.savez_compressed(given.out / "moon.npz", allow_pickle=False, height_m=high)


if __name__ == "__main__":
    main()
