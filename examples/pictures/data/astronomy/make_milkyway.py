"""Rebuild `milky-way.npz` from the pictures of NASA's Deep Star Maps 2020.

It fetches nothing: give it the folder that holds the two pictures `README.md` lists.
"""

import argparse
from pathlib import Path

import numpy as np
from PIL import Image

#: The pictures, under the key each is kept by.
SOURCES = {
    "celestial": "milkyway_2020_4k_print.jpg",
    "galactic": "milkyway_2020_4k_gal_print.jpg",
}


def brightness(path: Path) -> np.ndarray:
    """A sky picture as grey bytes."""
    return np.asarray(Image.open(path).convert("L"))


def main() -> None:
    """Write `milky-way.npz` beside this script from the folder of sources named."""
    ask = argparse.ArgumentParser(description=__doc__)
    ask.add_argument("sources", type=Path, help="the folder of downloaded sources")
    ask.add_argument("--out", type=Path, default=Path(__file__).parent, help="where to write")
    given = ask.parse_args()
    maps = {name: brightness(given.sources / file) for name, file in SOURCES.items()}
    np.savez_compressed(given.out / "milky-way.npz", allow_pickle=False, **maps)


if __name__ == "__main__":
    main()
