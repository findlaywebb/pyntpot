"""Make `depths-mediterranean.npz`: the depth of the sea from the Strait of Gibraltar to Syria, for the soundings of a chart.

It takes one file by hand from NOAA's ETOPO 2022 into a folder: the surface at 60 seconds for the whole world, saved as `surface.nc`.

Run it with `uv run --with netcdf4 python examples/pictures/data/atlas/make_depths.py FOLDER`.
"""

import argparse
from pathlib import Path

import netCDF4  # ty: ignore[import-not-found]
import numpy as np

#: The west, south, east and north of the piece, in degrees; cells to a degree in the source, and how many go into one here.
BOX, FINE, BY = (-9, 29, 39, 48), 60, 2
#: To how many metres a depth is rounded, down to 100 metres, down to 500, and below.
STEPS = ((100, 1), (500, 5), (12_000, 10))


def rounded(depth: np.ndarray) -> np.ndarray:
    """Depths to the metre in shallow water, and more roughly the deeper it is, as they are sounded."""
    out = np.zeros_like(depth)
    top = 0
    for foot, step in STEPS:
        there = (depth > top) & (depth <= foot)
        out[there] = np.maximum(np.rint(depth[there] / step) * step, 1)
        top = foot
    return out


def main() -> None:
    """Write the depths from the folder named on the command line."""
    ask = argparse.ArgumentParser(description=__doc__)
    ask.add_argument("folder", type=Path, help="where surface.nc is")
    ask.add_argument("--out", type=Path, default=Path(__file__).parent)
    given = ask.parse_args()
    west, south, east, north = BOX
    with netCDF4.Dataset(given.folder / "surface.nc") as held:
        rows = slice((south + 90) * FINE, (north + 90) * FINE)
        columns = slice((west + 180) * FINE, (east + 180) * FINE)
        # The source's first row is the south.
        height = np.asarray(held["z"][rows, columns], float)[::-1]
    tall, wide = height.shape[0] // BY, height.shape[1] // BY
    mean = height.reshape(tall, BY, wide, BY).mean(axis=(1, 3))
    np.savez_compressed(
        given.out / "depths-mediterranean.npz",
        allow_pickle=False,
        depth=rounded(np.maximum(-mean, 0)).astype(np.int16),
        box=np.array(BOX, np.float32),
    )


if __name__ == "__main__":
    main()
