"""Rebuild `exoplanet-systems.npz` and `exoplanet-hosts.npz` from the NASA Exoplanet Archive.

It fetches nothing: give it the folder that holds the two tables `README.md` lists.
"""

import argparse
import csv
from pathlib import Path

import numpy as np

#: The columns of the tables that are text; every other one is a number.
TEXT = {"hostname", "pl_name", "discoverymethod", "st_spectype"}


def columns(path: Path) -> dict[str, np.ndarray]:
    """A table's columns under the archive's own names, NaN where it has no value."""
    with path.open(encoding="utf-8", newline="") as table:
        rows = list(csv.DictReader(table))
    return {
        name: np.array([r[name] for r in rows])
        if name in TEXT
        else np.array([float(r[name] or "nan") for r in rows], np.float32)
        for name in rows[0]
    }


def main() -> None:
    """Write the two files beside this script from the folder of sources named."""
    ask = argparse.ArgumentParser(description=__doc__)
    ask.add_argument("sources", type=Path, help="the folder of downloaded sources")
    ask.add_argument("--out", type=Path, default=Path(__file__).parent, help="where to write")
    given = ask.parse_args()
    for name in ("systems", "hosts"):
        arrays = columns(given.sources / f"{name}.csv")
        np.savez_compressed(given.out / f"exoplanet-{name}.npz", allow_pickle=False, **arrays)


if __name__ == "__main__":
    main()
