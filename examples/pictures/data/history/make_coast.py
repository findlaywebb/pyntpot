"""Write the coast and the towns that the storm of 1859 is drawn over.

It fetches nothing. Give it the folder that holds Natural Earth's `ne_10m_coastline.zip` and `places.json`,
Wikidata's answer giving the coordinates (`P625`) of the towns and the wreck, as `t`, `i` and `c`.
"""

import json
import re
import sys
from pathlib import Path

import numpy as np
from shapes import lines

#: The box kept: west, south, east, north, in degrees.
BOX = (-17.0, 46.0, 12.0, 63.0)
#: How near the coarser line lies to the survey's, in degrees of latitude.
NEAR = 0.012
OUT = Path(__file__).parent / "coast.npz"


def _inside(line: np.ndarray) -> list[np.ndarray]:
    """The parts of a line inside the box."""
    west, south, east, north = BOX
    held = (line[:, 0] > west) & (line[:, 0] < east) & (line[:, 1] > south) & (line[:, 1] < north)
    cuts = np.flatnonzero(np.diff(held.astype(int))) + 1
    return [p for p in np.split(line, cuts) if west < p[0, 0] < east and south < p[0, 1] < north]


def _simpler(line: np.ndarray) -> np.ndarray:
    """A line without the points that lie nearer than `NEAR` to it (Douglas and Peucker)."""
    keep = np.zeros(len(line), bool)
    keep[[0, -1]] = True
    todo = [(0, len(line) - 1)]
    flat = line * (np.cos(np.radians(54)), 1)
    while todo:
        a, b = todo.pop()
        if b - a < 2:  # noqa: PLR2004 - no point lies between
            continue
        way, off = flat[b] - flat[a], flat[a + 1 : b] - flat[a]
        long = np.hypot(*way)
        away = (
            np.hypot(*off.T)
            if long == 0
            else np.abs(way[0] * off[:, 1] - way[1] * off[:, 0]) / long
        )
        far = int(away.argmax())
        if away[far] > NEAR:
            keep[a + 1 + far] = True
            todo += [(a, a + 1 + far), (a + 1 + far, b)]
    return line[keep]


def _places(answer: Path) -> tuple[list[str], np.ndarray]:
    """The name of each place, and its longitude and latitude."""
    rows = json.loads(answer.read_text())["results"]["bindings"]
    names = [re.sub(r" \(.*|,.*", "", row["t"]["value"]) for row in rows]
    found = [re.findall(r"-?[\d.]+", row["c"]["value"]) for row in rows]
    return names, np.array(found, np.float32)


def main(folder: Path) -> None:
    """Write the part of the coastline inside the box, and the places."""
    kept = []
    for _, line in lines(folder / "ne_10m_coastline.zip", "featurecla"):
        kept += [_simpler(p) for p in _inside(line) if len(p) > 3]  # noqa: PLR2004 - a rock
    names, where = _places(folder / "places.json")
    starts = np.cumsum([0, *(len(p) for p in kept[:-1])])
    np.savez_compressed(
        OUT,
        coast=np.concatenate(kept).astype(np.float32),
        coast_start=starts,
        place=names,
        place_at=where,
    )


if __name__ == "__main__":
    main(Path(sys.argv[1]))
