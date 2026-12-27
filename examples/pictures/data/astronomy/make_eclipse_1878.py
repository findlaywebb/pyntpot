"""The sky at the total eclipse of 29 July 1878: Horizons' answers to `eclipse-1878.npz`.

Run with the folder that holds `10.txt`, `301.txt`, `199.txt`, `299.txt` and `499.txt`; the README beside this
says how each was asked for.
"""

import sys
from pathlib import Path

import numpy as np

#: The bodies in the file's order, by their numbers in Horizons, and the columns kept of each.
BODIES = {"Sun": 10, "Moon": 301, "Mercury": 199, "Venus": 299, "Mars": 499}
#: Right ascension, declination, azimuth and height, all of date and in degrees.
PLACE = slice(3, 7)
#: Where the apparent diameter stands, and, for the Sun, the position angle of its north pole.
DIAMETER, POLE = {"Sun": 9, "Moon": 7}, 12
OUT = Path(__file__).resolve().parent / "eclipse-1878.npz"


def rows(path: Path) -> list[list[str]]:
    """The lines of one answer's table, split at the commas."""
    table = path.read_text().split("$$SOE")[1].split("$$EOE")[0]
    return [[cell.strip() for cell in line.split(",")] for line in table.strip().splitlines()]


def main(folder: Path) -> None:
    """Read the five answers and write the file."""
    answers = {name: rows(folder / f"{number}.txt") for name, number in BODIES.items()}
    place = [[row[PLACE] for row in answer] for answer in answers.values()]
    np.savez_compressed(
        OUT,
        body=np.array(list(BODIES)),
        time=np.array([row[0] for row in answers["Sun"]]),
        place_deg=np.array(place, np.float64),
        diameter_arcsec=np.array(
            [[float(row[column]) for row in answers[name]] for name, column in DIAMETER.items()]
        ),
        pole_angle_deg=np.array([float(row[POLE]) for row in answers["Sun"]]),
    )


if __name__ == "__main__":
    main(Path(sys.argv[1]))
