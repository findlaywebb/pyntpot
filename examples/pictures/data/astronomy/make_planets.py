"""Rebuild `mars.npz` from MOLA's elevation grid and TES's albedo map.

It fetches nothing: give it the folder that holds the two files `README.md` lists.
"""

import argparse
from pathlib import Path

import numpy as np
from PIL import Image

#: Rows and columns of both maps.
SHAPE = (720, 1440)
#: What an albedo is multiplied by to be kept in a byte.
ALBEDO_SCALE = 500.0
#: The step the heights are rounded to, in metres.
STEP_M = 10


def heights(path: Path) -> np.ndarray:
    """MOLA's median heights in metres, north first, turned to put longitude 0 in the middle."""
    east_of_zero = np.frombuffer(path.read_bytes(), ">i2").reshape(SHAPE)
    turned = np.roll(east_of_zero, SHAPE[1] // 2, axis=1)
    return ((turned / STEP_M).round() * STEP_M).astype(np.int16)


def albedo(path: Path) -> np.ndarray:
    """TES's albedo, halved in size and kept as a byte of `ALBEDO_SCALE` to one."""
    values = np.asarray(Image.open(path), np.float32)
    small = Image.fromarray(values).resize((SHAPE[1], SHAPE[0]), Image.Resampling.BOX)
    return (np.asarray(small) * ALBEDO_SCALE).round().clip(0, 255).astype(np.uint8)


def main() -> None:
    """Write `mars.npz` beside this script from the folder of sources named."""
    ask = argparse.ArgumentParser(description=__doc__)
    ask.add_argument("sources", type=Path, help="the folder of downloaded sources")
    ask.add_argument("--out", type=Path, default=Path(__file__).parent, help="where to write")
    given = ask.parse_args()
    high = heights(given.sources / "megt90n000cb.img")
    bright = albedo(given.sources / "Mars_MGS_TES_Albedo_mosaic_global_7410m.tif")
    np.savez_compressed(given.out / "mars.npz", allow_pickle=False, height_m=high, albedo=bright)


if __name__ == "__main__":
    main()
