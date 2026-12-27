"""Rebuild `sunspots.npz` from downloaded copies of the sources that `README.md` lists.

It fetches nothing: give it the folder that holds `bflydata.txt`, `yearrg.txt` and `monthrg.txt`.
"""

import argparse
from pathlib import Path

import numpy as np

#: A Carrington rotation's mean length in days, and the day rotation 1 began: 9 November 1853.
ROTATION_DAYS, FIRST_ROTATION = 27.2753, np.datetime64("1853-11-09")
#: The bands of latitude in each rotation of `bflydata.txt`, equal in the sine of latitude.
BANDS = 50
#: The mark the NOAA files give a month without an observation.
MISSING = -99.0


def butterfly(path: Path) -> dict[str, np.ndarray]:
    """Spot area in each band of latitude for every rotation, south first."""
    values = np.array(path.read_text(encoding="ascii").replace(",", " ").split(), np.int32)
    rows = values.reshape(-1, BANDS + 1)
    turn = rows[:, 0]
    days = (turn - 1) * ROTATION_DAYS
    start = FIRST_ROTATION + days.round().astype("timedelta64[D]")
    year = start.astype("datetime64[Y]")
    length = (year + np.timedelta64(1, "Y")).astype("datetime64[D]") - year.astype("datetime64[D]")
    part = (start - year.astype("datetime64[D]")) / length
    return {
        "rotation": turn.astype(np.int16),
        "rotation_start": (year.astype(int) + 1970 + part).astype(np.float32),
        "area": rows[:, 1:].astype(np.int16),
        "sine_edge": np.linspace(-1.0, 1.0, BANDS + 1, dtype=np.float32),
    }


def group_numbers(yearly: Path, monthly: Path) -> dict[str, np.ndarray]:
    """Hoyt and Schatten's group sunspot number, by year and by month, NaN where unobserved."""
    year = np.loadtxt(yearly, dtype=np.float32)
    lines = monthly.read_text(encoding="ascii").splitlines()
    month = np.array([line.split()[:4] for line in lines if line.strip()])
    number = month[:, 3].astype(np.float32)
    number[number == MISSING] = np.nan
    when = month[:, 0].astype(np.float32) + (month[:, 1].astype(np.float32) - 0.5) / 12
    return {
        "year": year[:, 0].astype(np.int16),
        "yearly": year[:, 1],
        "month": when.astype(np.float32),
        "monthly": number,
    }


def main() -> None:
    """Write `sunspots.npz` beside this script from the folder of sources named."""
    ask = argparse.ArgumentParser(description=__doc__)
    ask.add_argument("sources", type=Path, help="the folder of downloaded sources")
    ask.add_argument("--out", type=Path, default=Path(__file__).parent, help="where to write")
    given = ask.parse_args()
    arrays = butterfly(given.sources / "bflydata.txt")
    arrays |= group_numbers(given.sources / "yearrg.txt", given.sources / "monthrg.txt")
    np.savez_compressed(given.out / "sunspots.npz", allow_pickle=False, **arrays)


if __name__ == "__main__":
    main()
