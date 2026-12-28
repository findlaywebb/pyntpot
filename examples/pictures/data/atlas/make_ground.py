"""Make `ground-world.npz`, `ground-iceland.npz` and `ice-iceland.npz`: the land in summer, as a satellite saw it.

It takes three files by hand from NASA's Blue Marble: Next Generation, into one folder: `world.200407.3x5400x2700.jpg`, the Earth in
July 2004; `world.200408.3x21600x10800.jpg`, the same in August and four times as fine; and `world.200408.3x21600x21600.B1.jpg`, a
quarter of the northern half in August, four times as fine again. None has relief or depths, and the sea is
one dark blue. A cell of the world is the mean of the land in it, so a coast is not darkened by the water beside it, and a cell
that is all sea is 0. Iceland is cut out as it is, with its sea, and its ice is cut from the finest, where the tongues can be told apart.

Run it with `uv run python examples/pictures/data/atlas/make_ground.py FOLDER`.
"""

import argparse
from pathlib import Path

import numpy as np
from PIL import Image

#: The rows and the columns of the world's file, and how many times finer the survey is first made.
SHAPE, FINER = (360, 720), 8
#: Land is brighter than the sea in green or in red, by at least this much of 255.
SEA = 26
#: The west, south, east and north of Iceland's files, in degrees, and the cells to a degree of its survey.
ICELAND, TO_A_DEGREE = (-25.5, 62.75, -12.5, 67.25), 60
#: The west and the north of the finest file, and the cells to a degree of it.
FINEST, FINEST_TO_A_DEGREE = (-90, 90), 240
#: Ground darker than this, of 255, is not ice, bare or dirty.
DARK = 70


def world(image: Image.Image) -> np.ndarray:
    """The mean colour of the land in each cell, 0 where there is none."""
    h, w = SHAPE
    fine = np.asarray(image.resize((w * FINER, h * FINER), Image.Resampling.BOX), np.float32)
    land = (fine[..., :2].max(axis=2) > SEA).astype(np.float32)
    share = land.reshape(h, FINER, w, FINER).mean(axis=(1, 3))
    colour = (fine * land[..., None]).reshape(h, FINER, w, FINER, 3).mean(axis=(1, 3))
    colour /= np.maximum(share, 1e-6)[..., None]
    colour[share < 0.04] = 0  # noqa: PLR2004 - a speck of land in a cell of sea
    return np.rint(colour).astype(np.uint8)


def iceland(image: Image.Image, corner: tuple[int, int], to_a_degree: int) -> np.ndarray:
    """A survey over Iceland. `corner` is the west and the north of the survey."""
    west, south, east, north = ICELAND
    left, right = ((lng - corner[0]) * to_a_degree for lng in (west, east))
    top, foot = ((corner[1] - lat) * to_a_degree for lat in (north, south))
    return np.asarray(image.crop((int(left), int(top), int(right), int(foot))))


def main() -> None:
    """Write the three files from the folder of surveys named on the command line."""
    ask = argparse.ArgumentParser(description=__doc__)
    ask.add_argument("folder", type=Path, help="where the two surveys are")
    ask.add_argument("--out", type=Path, default=Path(__file__).parent, help="where to write")
    given = ask.parse_args()
    # The finer surveys are larger than Pillow opens unasked.
    Image.MAX_IMAGE_PIXELS = 21_600 * 21_600 + 1
    with Image.open(given.folder / "world.200407.3x5400x2700.jpg") as image:
        colour = world(image.convert("RGB"))
    everywhere = np.array((-180, -90, 180, 90), np.float64)
    np.savez_compressed(given.out / "ground-world.npz", colour=colour, box=everywhere)
    with Image.open(given.folder / "world.200408.3x21600x10800.jpg") as image:
        colour = iceland(image.convert("RGB"), (-180, 90), TO_A_DEGREE)
    box = np.array(ICELAND, np.float64)
    np.savez_compressed(given.out / "ground-iceland.npz", colour=colour, box=box)
    with Image.open(given.folder / "world.200408.3x21600x21600.B1.jpg") as image:
        white = iceland(image.convert("L"), FINEST, FINEST_TO_A_DEGREE)
    white = np.where(white < DARK, 0, white // 4 * 4).astype(np.uint8)
    np.savez_compressed(given.out / "ice-iceland.npz", white=white, box=box)


if __name__ == "__main__":
    main()
