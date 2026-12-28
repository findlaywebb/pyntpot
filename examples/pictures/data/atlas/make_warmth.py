"""Rebuild `warmth.npz`: the mean temperature of the air near the ground, for lines of equal warmth.

It fetches nothing. Give it the folder with the thirteen pieces of WeatherBench 2's climate of 1990
to 2019, `2m_temperature/0.0.0.0` to `0.12.0.0`, saved as `t.0` to `t.12`. Run it with
`uv run --with numcodecs python examples/pictures/data/atlas/make_warmth.py FOLDER`.
"""

import argparse
from itertools import pairwise
from pathlib import Path

import numpy as np
from numcodecs import Blosc  # ty: ignore[import-not-found]

#: What each piece holds: hours of the day, days of the year, longitudes, latitudes.
PIECE = (4, 30, 512, 256)
DAYS_IN_MONTHS = (31, 29, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31)
FREEZING = 273.15


def monthly(folder: Path) -> np.ndarray:
    """The mean of each month in degrees Celsius: month, latitude from the north, longitude."""
    days = []
    for i in range(13):
        raw = Blosc().decode((folder / f"t.{i}").read_bytes())
        # Longitudes run from Greenwich eastward in the source, and latitudes from the south.
        days.append(np.frombuffer(raw, "<f4").reshape(PIECE).mean(axis=0) - FREEZING)
    year = np.concatenate(days)[: sum(DAYS_IN_MONTHS)]
    ends = np.cumsum((0, *DAYS_IN_MONTHS))
    months = [year[a:b].mean(axis=0) for a, b in pairwise(ends)]
    return np.roll(np.stack(months).transpose(0, 2, 1)[:, ::-1], PIECE[2] // 2, axis=2)


def main() -> None:
    """Write the mean year, January and July from the folder named on the command line."""
    ask = argparse.ArgumentParser(description=__doc__)
    ask.add_argument("sources", type=Path, help="the folder of pieces")
    ask.add_argument("--out", type=Path, default=Path(__file__).parent / "warmth.npz")
    given = ask.parse_args()
    months = monthly(given.sources)
    weights = np.array(DAYS_IN_MONTHS) / sum(DAYS_IN_MONTHS)
    grids = {
        "year": np.tensordot(weights, months, 1),
        "january": months[0],
        "july": months[6],
    }
    step_along, step_down = 360 / PIECE[2], 180 / PIECE[3]
    np.savez_compressed(
        given.out,
        allow_pickle=False,
        **{name: np.rint(grid * 10).astype(np.int16) for name, grid in grids.items()},
        lon=(-180 + step_along * np.arange(PIECE[2])).astype(np.float32),
        lat=(90 - step_down * (np.arange(PIECE[3]) + 0.5)).astype(np.float32),
    )


if __name__ == "__main__":
    main()
