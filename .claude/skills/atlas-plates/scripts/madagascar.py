"""Madagascar in three tints of height with hachures over them, from the parts of `pyntpot.atlas` alone.

The one idea: the island is a long back with a steep side to the east. Then it is read back: at places whose height is known,
which tint of the key the paint is nearest to.

The heights are the cells of ten minutes in `examples/pictures/data/atlas/relief-world.npz`. It writes `madagascar.png`, a third of the
size of a print, and logs what it read.
"""

import argparse
import dataclasses
import logging
from pathlib import Path

import numpy as np

from pyntpot import atlas, charts
from pyntpot.ink import save_image

logger = logging.getLogger(__name__)

DATA = Path(__file__).parents[4] / "examples" / "pictures" / "data" / "atlas" / "relief-world.npz"
SIZE, SEED = (2100, 2700), 1895
#: The type has a size of its own, so that the key is where it says it is when it is read back.
MANNER = dataclasses.replace(charts.COPPER_ENGRAVING, type_px=30)
STEPS = (300, 1000)
COLOURS = ("#a9b98a", "#e2c58c", "#bd8a5a")
#: Places whose height is known, in metres: three towns, and the island's highest mountain.
KNOWN = {
    "Morondava": (44.28, -20.28, 8),
    "Antananarivo": (47.52, -18.91, 1280),
    "Antsirabe": (47.03, -19.87, 1500),
    "Maromokotro": (48.97, -14.02, 2876),
}
#: How far round a place its paint is read, and round the middle of a sample in the key, in full-size pixels; and how far a pixel is
#: from a sample at the most to be like it, its red, green and blue together.
ROUND, IN_A_SAMPLE, ALIKE = 45, 9, 0.12


def main(out_dir: Path, scale: float = 1 / 3) -> Path:
    """Paint it."""
    with np.load(DATA) as held:
        heights = atlas.Surface.over(tuple(held["box"].tolist()), held["height"].astype(float))
    island = atlas.MapPanel.of((180, 180, 1920, 2360), "Madagascar")
    tints = atlas.Tints(island, heights, STEPS, COLOURS, of="Madagascar")
    key = atlas.StepsKey(tints, "Metres over the sea", at=(230, 640))
    title = charts.Title("Madagascar\nits high ground", (480, 330))
    # The package has the larger cities only, and these are the places that are read back.
    towns = [
        atlas.City(name, (lng, lat))
        for name, (lng, lat, _) in KNOWN.items()
        if name != "Maromokotro"
    ]
    names = atlas.Names(island, "Mozambique Channel", clear_of=(key, title))
    parts = [
        atlas.Graticule(island, every=5, rim=None),
        atlas.DegreeFrame(island, every=5),
        tints,
        atlas.Hachures(island, heights, of="Madagascar"),
        atlas.Land(island, coast="outline", borders=None, lakes=False),
        names,
        atlas.Cities(island, towns, clear_of=(names, key)),
        key,
        title,
    ]
    credit = "Relief: NOAA, ETOPO 2022. Coasts: Natural Earth. Drawn in 2026."
    chart = charts.Chart(SIZE, parts, credit=credit, manner=MANNER)
    painted = charts.paint_chart(chart, scale=scale, seed=SEED)
    for name, (lng, lat, metres) in KNOWN.items():
        said = heights.at([(lng, lat)])[0]
        logger.info(
            "%s, %d m: the grid says %.0f, and the paint is the tint of step %d where step %d is due",
            name,
            metres,
            said,
            step_painted(painted, island.at(lng, lat)[0], key),
            np.searchsorted(STEPS, said, side="right"),
        )
    path = out_dir / "madagascar.png"
    save_image(painted, path, seed=SEED)
    return path


def step_painted(painted: np.ndarray, at: np.ndarray, key: atlas.StepsKey) -> int:
    """Which of the key's own samples most of the paint round a place is like.

    A colour dries another colour than it is in the pot, so it is not compared with `COLOURS`. Ink, letters and bare paper are like no
    sample, and are not counted.
    """
    middles = [np.mean(each.shapes[0], axis=0) for each in key.drawn(MANNER).colours]
    samples = np.array(
        [np.median(_pixels(painted, middle, IN_A_SAMPLE), axis=0) for middle in middles]
    )
    off = np.abs(_pixels(painted, at, ROUND)[:, None] - samples).sum(2)
    return int((off < ALIKE).sum(0).argmax())


def _pixels(painted: np.ndarray, at: np.ndarray, reach: float) -> np.ndarray:
    """The pixels of a square round a place, one a row."""
    scale = painted.shape[1] / SIZE[0]
    x, y, near = (round(float(v) * scale) for v in (*at, reach))
    return painted[y - near : y + near, x - near : x + near].reshape(-1, 3)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    ask = argparse.ArgumentParser()
    ask.add_argument("out_dir", type=Path)
    main(ask.parse_args().out_dir)
