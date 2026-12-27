"""Rebuild `section.npz`: the land and the rock under a line from Yr Wyddfa to London.

It fetches nothing. Give it a folder holding the SRTM one arc second tiles the line crosses, as
`TILE.SRTMGL1.hgt.zip`, `ends.json` (where the line's two ends are, from Wikidata), and the answers of the BGS 625k bedrock service, `seg00.json` onward,
that `README.md` beside it describes.
"""

import argparse
import json
import zipfile
from itertools import pairwise
from pathlib import Path
from typing import Any

import numpy as np

#: The Wikidata items at the line's ends: Yr Wyddfa and St Paul's Cathedral.
ENDS = ("Q217142", "Q173882")
#: Points along the line, about 0.4 km apart.
POINTS = 801
#: The fields of a unit the file keeps, as the service names them.
FIELDS = ("map_code", "lex_d", "rcs_d", "max_period", "min_period")
EARTH_KM = 6371.0


def ends(path: Path) -> list[tuple[float, float]]:
    """Where each of `ENDS` is, as latitude and longitude, from the saved answer."""
    found = {
        row["m"]["value"].rsplit("/", 1)[-1]: (
            float(row["lat"]["value"]),
            float(row["lon"]["value"]),
        )
        for row in json.loads(path.read_text(encoding="utf-8"))["results"]["bindings"]
    }
    return [found[item] for item in ENDS]


def heights(folder: Path, lat: np.ndarray, lon: np.ndarray) -> np.ndarray:
    """The height in metres of the highest ground within a few cells of each point."""
    out = np.zeros(len(lat), np.float32)
    corners = np.floor(np.c_[lat, lon]).astype(int)
    for south, west in np.unique(corners, axis=0):
        path = folder / f"N{south}W{-west:03}.SRTMGL1.hgt.zip"
        with zipfile.ZipFile(path) as z:
            tile = np.frombuffer(z.read(z.namelist()[0]), ">i2").reshape(3601, 3601)
        here = np.flatnonzero((corners[:, 0] == south) & (corners[:, 1] == west))
        i = np.round((south + 1 - lat[here]) * 3600).astype(int).clip(2, 3598)
        j = np.round((lon[here] - west) * 3600).astype(int).clip(2, 3598)
        cells = [tile[i + di, j + dj] for di in range(-2, 3) for dj in range(-2, 3)]
        out[here] = np.max(cells, axis=0).clip(0)
    return out


def within(ring: np.ndarray, x: np.ndarray, y: np.ndarray) -> np.ndarray:
    """Whether each point is inside the closed ring, by counting crossings."""
    inside = np.zeros(len(x), bool)
    for (x0, y0), (x1, y1) in pairwise(ring):
        if y0 != y1:
            inside ^= ((y0 > y) != (y1 > y)) & (x < x0 + (y - y0) * (x1 - x0) / (y1 - y0))
    return inside


def units(folder: Path, lat: np.ndarray, lon: np.ndarray) -> tuple[np.ndarray, list[Any]]:
    """Which unit lies under each point, -1 for none, and each unit's fields."""
    under = np.full(len(lat), -1, np.int16)
    table: list[tuple[str, ...]] = []
    for path in sorted(folder.glob("seg*.json")):
        for feature in json.loads(path.read_text(encoding="utf-8"))["features"]:
            shape = feature["geometry"]
            parts = shape["coordinates"]
            polygons = [parts] if shape["type"] == "Polygon" else parts
            hit = np.zeros(len(lat), bool)
            for polygon in polygons:
                for ring in polygon:
                    hit ^= within(np.array(ring), lon, lat)
            if hit.any():
                row = tuple(str(feature["properties"][f]) for f in FIELDS)
                if row not in table:
                    table.append(row)
                under[hit] = table.index(row)
    return under, table


def main() -> None:
    """Write `section.npz` from the folder of sources named on the command line."""
    ask = argparse.ArgumentParser(description=__doc__)
    ask.add_argument("sources", type=Path, help="the folder of downloaded sources")
    ask.add_argument("--out", type=Path, default=Path(__file__).parent, help="where to write")
    given = ask.parse_args()
    first, last = ends(given.sources / "ends.json")
    lat = np.linspace(first[0], last[0], POINTS)
    lon = np.linspace(first[1], last[1], POINTS)
    mid = np.radians((lat[1:] + lat[:-1]) / 2)
    step = np.hypot(np.radians(np.diff(lat)), np.radians(np.diff(lon)) * np.cos(mid))
    under, table = units(given.sources, lat, lon)
    np.savez_compressed(
        given.out / "section.npz",
        allow_pickle=False,
        distance=np.concatenate([[0], np.cumsum(step) * EARTH_KM]).astype(np.float32),
        height=heights(given.sources, lat, lon),
        lat=lat.astype(np.float32),
        lon=lon.astype(np.float32),
        unit=under,
        **{f"unit_{f}": np.array([row[i] for row in table]) for i, f in enumerate(FIELDS)},
    )


if __name__ == "__main__":
    main()
