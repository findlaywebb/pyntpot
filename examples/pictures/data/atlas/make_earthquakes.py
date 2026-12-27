"""Rebuild `earthquakes.npz`: a row for each earthquake of magnitude 5.5 and more from 1976 to 2025.

It fetches nothing. Give it the United States Geological Survey's answers, the earlier years first.
"""

import argparse
import csv
from pathlib import Path

import numpy as np

#: Two rows the catalogue calls earthquakes, which are nuclear tests under Nevada: Hermosa, on 2 April 1985 at 20:00:00.09,
#: and Darwin, on 25 June 1986 at 20:27:45.09. The Department of Energy's list has both, at the same seconds and places.
TESTS = ("usp0002dde", "usp0002vdk")


def main() -> None:
    """Write the earthquakes from the tables named on the command line."""
    ask = argparse.ArgumentParser(description=__doc__)
    ask.add_argument(
        "answers", type=Path, nargs="+", help="the tables, in the order of their years"
    )
    ask.add_argument("--out", type=Path, default=Path(__file__).parent / "earthquakes.npz")
    given = ask.parse_args()
    rows = []
    for answer in given.answers:
        with answer.open(encoding="utf-8-sig", newline="") as f:
            rows += [r for r in csv.DictReader(f) if r["id"] not in TESTS]
    at = [(float(r["longitude"]), float(r["latitude"])) for r in rows]
    np.savez_compressed(
        given.out,
        allow_pickle=False,
        at=np.array(at, np.float32).round(2),
        depth_km=np.floor([float(r["depth"] or 0) for r in rows]).astype(np.int16),
        magnitude=np.array([float(r["mag"]) for r in rows], np.float32).round(1),
        year=np.array([int(r["time"][:4]) for r in rows], np.int16),
    )


if __name__ == "__main__":
    main()
