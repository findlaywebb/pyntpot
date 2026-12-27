"""Rebuild `asteroids.npz` from JPL's answer.

It fetches nothing: give it the folder that holds the files `README.md` lists.
"""

import argparse
import json
from pathlib import Path

import numpy as np


def read(path: Path) -> tuple[list[str], list[list[str | None]]]:
    """A Small-Body Database answer's column names and rows."""
    answer = json.loads(path.read_text(encoding="utf-8"))
    fields = [str(name) for name in answer["fields"]]
    return fields, [[None if v is None else str(v) for v in row] for row in answer["data"]]


def numbers(rows: list[list[str | None]], column: int) -> np.ndarray:
    """One column as floats, NaN where the database has nothing."""
    return np.array([float(r[column] or "nan") for r in rows])


def asteroids(path: Path) -> dict[str, np.ndarray]:
    """Number, semi-major axis, eccentricity, inclination and magnitude of the belt's asteroids."""
    fields, rows = read(path)
    names = {"a": "semi_major_au", "e": "eccentricity", "i": "inclination_deg", "H": "magnitude"}
    arrays = {n: numbers(rows, fields.index(o)).astype(np.float32) for o, n in names.items()}
    number = numbers(rows, fields.index("pdes")).astype(np.int32)
    if not (np.diff(number) > 0).all():
        msg = f"{path.name} is not in the order of the asteroids' numbers"
        raise ValueError(msg)
    return {"number": number, **arrays}


def main() -> None:
    """Write the file beside this script from the folder of sources named."""
    ask = argparse.ArgumentParser(description=__doc__)
    ask.add_argument("sources", type=Path, help="the folder of downloaded sources")
    ask.add_argument("--out", type=Path, default=Path(__file__).parent, help="where to write")
    given = ask.parse_args()
    folder, out = given.sources, given.out
    belt = asteroids(folder / "asteroids.json")
    np.savez_compressed(out / "asteroids.npz", allow_pickle=False, **belt)


if __name__ == "__main__":
    main()
