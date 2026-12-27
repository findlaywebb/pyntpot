"""Rebuild `cet.npz` from the Met Office Hadley Centre's Central England Temperature.

It fetches nothing. Give it a folder holding `meantemp_monthly_totals.txt`. A month not yet
measured, printed there as -99.9, is NaN.
"""

import argparse
from pathlib import Path

import numpy as np

#: Below this a figure is the file's mark for a month not yet measured.
MISSING = -90.0
#: A row of the table holds a year, twelve months and the annual mean.
CELLS = 14


def read(path: Path) -> dict[str, np.ndarray]:
    """The years, each month's mean and the annual mean, in degrees Celsius."""
    rows = [line.split() for line in path.read_text(encoding="ascii").splitlines()]
    values = np.array([r for r in rows if len(r) == CELLS and r[0].isdigit()], np.float32)
    values[values < MISSING] = np.nan
    return {
        "year": values[:, 0].astype(np.int16),
        "month": values[:, 1:13],
        "annual": values[:, 13],
    }


def main() -> None:
    """Write `cet.npz` from the folder of sources named on the command line."""
    ask = argparse.ArgumentParser(description=__doc__)
    ask.add_argument("sources", type=Path, help="the folder of downloaded sources")
    ask.add_argument("--out", type=Path, default=Path(__file__).parent, help="where to write")
    given = ask.parse_args()
    data = read(given.sources / "meantemp_monthly_totals.txt")
    np.savez_compressed(given.out / "cet.npz", allow_pickle=False, **data)


if __name__ == "__main__":
    main()
