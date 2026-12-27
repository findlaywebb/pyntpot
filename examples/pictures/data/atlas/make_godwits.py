"""Rebuild `godwits.npz`: where eighteen bar-tailed godwits stopped in a year, and when.

It fetches nothing. Give it the study's `...-tracks.csv` from the Movebank Data Repository.
"""

import argparse
import csv
from datetime import datetime
from itertools import pairwise
from pathlib import Path

import numpy as np

#: Kilometres round the Earth for a radian.
RADIUS = 6371.0


def _days(text: str) -> float:
    """A time as days since the beginning of its year, in universal time."""
    when = datetime.fromisoformat(text + "+00:00")
    return (when - when.replace(month=1, day=1, hour=0, minute=0)).total_seconds() / 86400


def between(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """The distance in kilometres from each place to another by the great circle."""
    (x, y), (u, v) = np.radians(a).T, np.radians(b).T
    half = np.sin((v - y) / 2) ** 2 + np.cos(y) * np.cos(v) * np.sin((u - x) / 2) ** 2
    return 2 * RADIUS * np.arcsin(np.sqrt(half))


def main() -> None:
    """Write the stops from the table named on the command line."""
    ask = argparse.ArgumentParser(description=__doc__)
    ask.add_argument("tracks", type=Path, help="the table of stops")
    ask.add_argument("--out", type=Path, default=Path(__file__).parent / "godwits.npz")
    given = ask.parse_args()
    with given.tracks.open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    rows.sort(key=lambda r: (r["individual-local-identifier"], r["start-timestamp"]))
    names = [r["individual-local-identifier"] for r in rows]
    birds = sorted(set(names))
    at = np.array([(float(r["location-long"]), float(r["location-lat"])) for r in rows])
    arrive = np.array([_days(r["start-timestamp"]) for r in rows])
    leave = np.array([_days(r["end-timestamp"]) for r in rows])
    same = np.array([a == b for a, b in pairwise(names)])
    flight = np.flatnonzero(same)
    sides = ("long-lower", "long-upper", "lat-lower", "lat-upper")
    np.savez_compressed(
        given.out,
        allow_pickle=False,
        bird=np.array(birds),
        stop_bird=np.array([birds.index(n) for n in names], np.int8),
        stop_at=at.astype(np.float32),
        stop_year=np.array([int(r["start-timestamp"][:4]) for r in rows], np.int16),
        stop_arrive=arrive.astype(np.float32),
        stop_leave=leave.astype(np.float32),
        stop_range=np.array([[float(r[s]) for s in sides] for r in rows], np.float32),
        flight_from=flight.astype(np.int16),
        flight_km=between(at[flight], at[flight + 1]).astype(np.float32),
        flight_days=(arrive[flight + 1] - leave[flight]).astype(np.float32),
    )


if __name__ == "__main__":
    main()
