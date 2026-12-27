"""Rebuild `saturn.npz`: how Saturn's rings stand as seen from the Earth.

It fetches nothing: give it the folder of JPL Horizons position tables and the NAIF constants file
that `README.md` lists. The angles are worked out here from the two positions and Saturn's pole.
"""

import argparse
import re
from pathlib import Path

import numpy as np

#: One astronomical unit in kilometres.
AU_KM = 149_597_870.7
#: Days in a Julian century, and the Julian date of the epoch J2000.
CENTURY, J2000 = 36_525.0, 2_451_545.0
#: The spans tabulated, by the first year of each.
SPANS = (1655, 1995)


def constant(kernel: str, name: str) -> list[float]:
    """The numbers the NAIF text kernel gives under a name."""
    found = re.search(rf"^\s*{name}\s*=\s*\(([^)]*)\)", kernel, re.MULTILINE)
    if found is None:
        msg = f"the kernel has no {name}"
        raise ValueError(msg)
    return [float(v) for v in found[1].split()]


def positions(path: Path) -> tuple[np.ndarray, np.ndarray]:
    """A Horizons vector table's Julian dates and positions in kilometres."""
    body = path.read_text(encoding="utf-8").split("$$SOE\n")[1].split("$$EOE")[0]
    rows = [line.split(",") for line in body.splitlines()]
    values = np.array([[row[0], *row[2:5]] for row in rows], np.float64)
    return values[:, 0], values[:, 1:]


def rings(day: np.ndarray, sight: np.ndarray, kernel: str) -> dict[str, np.ndarray]:
    """The rings' opening and tilt and Saturn's size, from the line of sight to it.

    `opening_deg` is the Earth's latitude above the ring plane, north face positive.
    `pole_angle_deg` is the position angle of Saturn's north pole, from north through east.
    """
    century = (day - J2000) / CENTURY
    ra, dec = (
        np.radians(zero + rate * century)
        for zero, rate, _ in (constant(kernel, f"BODY699_POLE_{a}") for a in ("RA", "DEC"))
    )
    pole = np.stack([np.cos(dec) * np.cos(ra), np.cos(dec) * np.sin(ra), np.sin(dec)], 1)
    far = np.linalg.norm(sight, axis=1)
    toward = sight / far[:, None]
    at_ra, at_dec = np.arctan2(toward[:, 1], toward[:, 0]), np.arcsin(toward[:, 2])
    tilt = np.arctan2(
        np.cos(dec) * np.sin(ra - at_ra),
        np.sin(dec) * np.cos(at_dec) - np.cos(dec) * np.sin(at_dec) * np.cos(ra - at_ra),
    )
    radius = constant(kernel, "BODY699_RADII")[0]
    return {
        "opening_deg": np.degrees(np.arcsin(-(pole * toward).sum(1))).astype(np.float32),
        "pole_angle_deg": (np.degrees(tilt) % 360).astype(np.float32),
        "distance_au": (far / AU_KM).astype(np.float32),
        "diameter_arcsec": (np.degrees(2 * np.arcsin(radius / far)) * 3600).astype(np.float32),
    }


def main() -> None:
    """Write `saturn.npz` beside this script from the folder of sources named."""
    ask = argparse.ArgumentParser(description=__doc__)
    ask.add_argument("sources", type=Path, help="the folder of downloaded sources")
    ask.add_argument("--out", type=Path, default=Path(__file__).parent, help="where to write")
    given = ask.parse_args()
    kernel = (given.sources / "pck00011.tpc").read_text(encoding="utf-8")
    arrays: dict[str, np.ndarray] = {}
    for first in SPANS:
        day, saturn = positions(given.sources / f"saturn-{first}.txt")
        _, earth = positions(given.sources / f"earth-{first}.txt")
        arrays[f"jd_{first}"] = day
        for name, values in rings(day, saturn - earth, kernel).items():
            arrays[f"{name}_{first}"] = values
    np.savez_compressed(given.out / "saturn.npz", allow_pickle=False, **arrays)


if __name__ == "__main__":
    main()
