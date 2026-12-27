"""Rebuild `asteroids.npz` and `comets.npz` from JPL's answers.

It fetches nothing: give it the folder that holds the files `README.md` lists.
"""

import argparse
import json
import re
from pathlib import Path

import numpy as np

#: The Julian dates the nineteenth century's comets pass perihelion between: 1801 and 1901.
CENTURY_JD = (2_378_496.5, 2_415_385.5)
#: The perihelion line of a Horizons comet record: its Julian date, and its calendar date.
JULIAN = re.compile(r"QR=\s*\S+\s+TP=\s*([\d.]+)")
CALENDAR = re.compile(r"TP=\s*(-?\d+-\w{3}-\d+)\.\d+")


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


def comets(path: Path) -> dict[str, np.ndarray]:
    """The orbits of the comets whose listed perihelion falls between 1801 and 1901."""
    fields, rows = read(path)
    at = fields.index("tp")
    rows = [r for r in rows if CENTURY_JD[0] <= float(r[at] or "nan") < CENTURY_JD[1]]
    rows.sort(key=lambda r: float(r[at] or "nan"))
    names = {
        "e": "eccentricity",
        "q": "perihelion_au",
        "i": "inclination_deg",
        "om": "node_deg",
        "w": "argument_deg",
        "M1": "magnitude",
    }
    arrays = {n: numbers(rows, fields.index(o)).astype(np.float32) for o, n in names.items()}
    arrays["perihelion_jd"] = numbers(rows, at)
    arrays["name"] = np.array([str(r[fields.index("full_name")]).strip() for r in rows])
    return arrays


def halley(folder: Path) -> dict[str, np.ndarray]:
    """The date of each perihelion of 1P/Halley that JPL holds a record of, oldest first."""
    julian, dates = [], []
    for path in sorted(folder.glob("*.txt")):
        text = path.read_text(encoding="utf-8")
        jd, calendar = JULIAN.search(text), CALENDAR.search(text)
        if jd is None or calendar is None:
            msg = f"{path.name} holds no perihelion"
            raise ValueError(msg)
        julian.append(float(jd[1]))
        dates.append(calendar[1])
    return {"halley_jd": np.array(julian), "halley_date": np.array(dates)}


def main() -> None:
    """Write the two files beside this script from the folder of sources named."""
    ask = argparse.ArgumentParser(description=__doc__)
    ask.add_argument("sources", type=Path, help="the folder of downloaded sources")
    ask.add_argument("--out", type=Path, default=Path(__file__).parent, help="where to write")
    given = ask.parse_args()
    folder, out = given.sources, given.out
    belt = asteroids(folder / "asteroids.json")
    np.savez_compressed(out / "asteroids.npz", allow_pickle=False, **belt)
    seen = comets(folder / "comets.json") | halley(folder / "halley")
    np.savez_compressed(out / "comets.npz", allow_pickle=False, **seen)


if __name__ == "__main__":
    main()
