"""Rebuild the data files the showpieces read, from downloaded copies of their public sources.

It fetches nothing. Give it a folder holding the sources that the entries in `../showpieces.toml` name, under
the names in `SOURCES`; it writes `sky.npz`, `prelude.json`, `yr-wyddfa.npz` and `cuillin.npz`
beside itself.
"""

import argparse
import json
import zipfile
from collections import defaultdict
from itertools import pairwise
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageDraw

#: The name each source file is read under.
SOURCES = {
    "stars": "stars.6.json",
    "names": "starnames.json",
    "lines": "constellations.lines.json",
    "milky way": "mw.json",
    "prelude": "wtk1-prelude1.mid",
    "yr-wyddfa": "N53W005.SRTMGL1.hgt.zip",
    "cuillin": "N57W007.SRTMGL1.hgt.zip",
}
#: The Yr Wyddfa fixture's box: south, west, north, east.
WYDDFA = (53.06, -4.13, 53.11, -4.02)
#: The most southerly declination the sky keeps, in degrees.
SOUTH = -38.0
#: Only stars brighter than this keep their names.
NAMED = 2.6
#: Where the Cuillin are seen from: the pier at Elgol, and the height of an eye above it.
ELGOL = (57.1455, -6.1085)
EYE_M = 6.0
#: The arc of the horizon seen, in degrees from north, and how finely.
AZIMUTHS = np.linspace(298.0, 352.0, 1200)
#: The edges of the distance bands the hills are cut into, in metres.
BANDS_M = (1500.0, 5000.0, 6500.0, 8000.0, 9500.0, 11500.0, 22000.0)
#: The Earth's radius, and the share of its curve that refraction takes back.
EARTH_M, REFRACTION = 6_371_000.0, 0.13
#: MIDI: a byte with its top bit set is a status, the kinds of status, and the first that is not a channel's.
STATUS, NOTE_OFF, NOTE_ON, ONE_BYTE, SYSTEM, META = 0x80, 8, 9, (12, 13), 0xF0, 0xFF


def tile(path: Path) -> np.ndarray:
    """One SRTM tile's heights in metres, north first: 3601 rows of 3601."""
    with zipfile.ZipFile(path) as z:
        raw = z.read(next(n for n in z.namelist() if n.endswith(".hgt")))
    return np.frombuffer(raw, ">i2").reshape(3601, 3601).astype(np.float64)


def height_at(
    tile_m: np.ndarray, north: int, west: int, lat: np.ndarray, lon: np.ndarray
) -> np.ndarray:
    """Heights at points of a tile whose north-west corner is `north`, `west`, bilinear."""
    y = np.clip((north - lat) * 3600, 0, 3599.999)
    x = np.clip((lon - west) * 3600, 0, 3599.999)
    i, j = y.astype(int), x.astype(int)
    fy, fx = y - i, x - j
    top = tile_m[i, j] * (1 - fx) + tile_m[i, j + 1] * fx
    low = tile_m[i + 1, j] * (1 - fx) + tile_m[i + 1, j + 1] * fx
    return np.maximum(top * (1 - fy) + low * fy, 0.0)


def wyddfa(source: Path) -> dict[str, np.ndarray]:
    """The heights inside the fixture's box, one row an arc second, north first."""
    south, west, north, east = WYDDFA
    rows = slice(round((54 - north) * 3600), round((54 - south) * 3600) + 1)
    cols = slice(round((west + 5) * 3600), round((east + 5) * 3600) + 1)
    return {"height": tile(source)[rows, cols].astype(np.int16), "box": np.array(WYDDFA)}


def cuillin(source: Path) -> dict[str, np.ndarray]:
    """How high each distance band of hills stands above the horizon, along the arc, in degrees."""
    tile_m, (lat, lon) = tile(source), ELGOL
    dist = np.arange(60.0, BANDS_M[-1], 25.0)
    far, turn = np.meshgrid(dist, np.radians(AZIMUTHS))
    lats = lat + np.degrees(far * np.cos(turn) / EARTH_M)
    lons = lon + np.degrees(far * np.sin(turn) / (EARTH_M * np.cos(np.radians(lat))))
    stand = height_at(tile_m, 58, -7, np.array([lat]), np.array([lon]))[0] + EYE_M
    drop = (1 - REFRACTION) * far**2 / (2 * EARTH_M)
    up = np.degrees(np.arctan2(height_at(tile_m, 58, -7, lats, lons) - stand - drop, far))
    edges = (0.0, *BANDS_M)
    skyline = [up[:, (dist >= a) & (dist < b)].max(axis=1) for a, b in pairwise(edges)]
    return {
        "azimuth": AZIMUTHS.astype(np.float32),
        "band_m": np.array(edges, np.float32),
        "skyline": np.array(skyline, np.float32),
    }


def milky_way(features: list[dict[str, Any]]) -> np.ndarray:
    """How many of the five outlines hold each half degree of sky: row 0 is the north pole.

    The rings are filled on a chart centred on the pole, where none of them meets a seam, then
    read back on a grid of declination and right ascension.
    """
    n, reach = 2400, 170.0
    level = np.zeros((n, n), np.uint8)
    for feature in features:
        inside = np.zeros((n, n), bool)
        for polygon in feature["geometry"]["coordinates"]:
            for ring in polygon:
                ra, dec = np.radians(np.array(ring)[:, 0]), np.array(ring)[:, 1]
                r = (90 - dec) / reach * n / 2
                pts = np.c_[n / 2 + r * np.sin(ra), n / 2 - r * np.cos(ra)]
                img = Image.new("1", (n, n))
                ImageDraw.Draw(img).polygon([(float(x), float(y)) for x, y in pts], fill=1)
                inside ^= np.asarray(img)
        level += inside
    dec = np.arange(90 - 0.25, SOUTH - 4, -0.5)
    r = (90 - dec)[:, None] / reach * n / 2
    ra = np.radians(np.arange(0.25, 360, 0.5))[None]
    return level[(n / 2 - r * np.cos(ra)).astype(int), (n / 2 + r * np.sin(ra)).astype(int)]


def sky(folder: Path) -> dict[str, np.ndarray]:
    """The stars, the constellation lines and the Milky Way north of `SOUTH`."""

    def read(key: str) -> dict[str, Any]:
        return json.loads((folder / SOURCES[key]).read_text(encoding="utf-8"))

    names = read("names")
    rows, called = [], []
    for star in read("stars")["features"]:
        ra, dec = star["geometry"]["coordinates"]
        if dec >= SOUTH:
            p = star["properties"]
            rows.append((ra % 360, dec, p["mag"], float(p["bv"] or 0)))
            called.append(
                names.get(str(star["id"]), {}).get("name", "") if p["mag"] < NAMED else ""
            )
    joins = [
        (*a, *b)
        for f in read("lines")["features"]
        for line in f["geometry"]["coordinates"]
        for a, b in pairwise(line)
        if min(a[1], b[1]) >= SOUTH
    ]
    return {
        "star": np.array(rows, np.float32).round(3),
        "name": np.array(called),
        "join": np.array(joins, np.float32).round(3),
        "milky_way": milky_way(read("milky way")["features"]),
    }


def _number(b: bytes, i: int) -> tuple[int, int]:
    """A MIDI variable-length number at `i`, and where it ends."""
    value = 0
    while True:
        value = (value << 7) | (b[i] & 127)
        i += 1
        if b[i - 1] < STATUS:
            return value, i


def track_notes(b: bytes) -> list[tuple[int, int, int]]:
    """One MIDI track's notes as start, pitch and length, in ticks."""
    out: list[tuple[int, int, int]] = []
    sounding: defaultdict[int, list[int]] = defaultdict(list)
    now = status = i = 0
    while i < len(b):
        wait, i = _number(b, i)
        now += wait
        if b[i] & STATUS:
            status, i = b[i], i + 1
        if status >= SYSTEM:
            size, i = _number(b, i + (status == META))
            i += size
            continue
        kind, pitch = status >> 4, b[i]
        if kind == NOTE_ON and b[i + 1]:
            sounding[pitch].append(now)
        elif kind in (NOTE_OFF, NOTE_ON) and sounding[pitch]:
            start = sounding[pitch].pop(0)
            out.append((start, pitch, now - start))
        i += 1 if kind in ONE_BYTE else 2
    return out


def prelude(source: Path) -> list[list[int]]:
    """Every note as its start, MIDI pitch and length, the times in semiquavers."""
    b = source.read_bytes()
    tick, i, out = int.from_bytes(b[12:14], "big") // 4, 14, []
    while i < len(b):
        size = int.from_bytes(b[i + 4 : i + 8], "big")
        out += [[s // tick, p, n // tick] for s, p, n in track_notes(b[i + 8 : i + 8 + size])]
        i += 8 + size
    return sorted(out)


def main() -> None:
    """Write the four files from the folder of sources named on the command line."""
    ask = argparse.ArgumentParser(description=__doc__)
    ask.add_argument("sources", type=Path, help="the folder of downloaded sources")
    ask.add_argument("--out", type=Path, default=Path(__file__).parent, help="where to write")
    given = ask.parse_args()
    folder, out = given.sources, given.out
    np.savez_compressed(out / "sky.npz", allow_pickle=False, **sky(folder))
    heights = wyddfa(folder / SOURCES["yr-wyddfa"])
    np.savez_compressed(out / "yr-wyddfa.npz", allow_pickle=False, **heights)
    skyline = cuillin(folder / SOURCES["cuillin"])
    np.savez_compressed(out / "cuillin.npz", allow_pickle=False, **skyline)
    text = json.dumps(prelude(folder / SOURCES["prelude"]), separators=(",", ":"))
    (out / "prelude.json").write_text(text + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
