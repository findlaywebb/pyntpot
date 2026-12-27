"""Read the lines of a polyline shapefile, and the text fields of its table, in plain Python."""

import struct
import zipfile
from itertools import pairwise
from pathlib import Path

import numpy as np

HEADER, POLYLINE = 100, 3


def _records(shp: bytes) -> list[list[np.ndarray]]:
    """Each record's parts, every part an array of longitude and latitude."""
    at, out = HEADER, []
    while at < len(shp):
        size = 2 * struct.unpack(">i", shp[at + 4 : at + 8])[0]
        body = shp[at + 8 : at + 8 + size]
        at += 8 + size
        if struct.unpack("<i", body[:4])[0] != POLYLINE:
            out.append([])
            continue
        parts, points = struct.unpack("<2i", body[36:44])
        starts = [*struct.unpack(f"<{parts}i", body[44 : 44 + 4 * parts]), points]
        xy = np.frombuffer(body, "<f8", 2 * points, 44 + 4 * parts).reshape(-1, 2)
        out.append([xy[a:b] for a, b in pairwise(starts)])
    return out


def _column(dbf: bytes, name: str) -> list[str]:
    """One field of a dBase table, a value for each record."""
    count, head, width = struct.unpack("<IHH", dbf[4:12])
    offset, at = 1, 32
    while dbf[at] != 13:  # noqa: PLR2004 - the byte that ends the field list
        field = dbf[at : at + 11].split(b"\0")[0].decode("ascii")
        if field == name:
            size = dbf[at + 16]
            cells = (dbf[head + i * width + offset :][:size] for i in range(count))
            return [c.decode("utf-8", "replace").strip("\0 ") for c in cells]
        offset += dbf[at + 16]
        at += 32
    raise KeyError(name)


def lines(archive: Path, field: str = "name") -> list[tuple[str, np.ndarray]]:
    """Every part of every line in a zipped shapefile, with the record's `field`."""
    with zipfile.ZipFile(archive) as z:
        by_suffix = {Path(n).suffix: n for n in z.namelist()}
        records = _records(z.read(by_suffix[".shp"]))
        names = _column(z.read(by_suffix[".dbf"]), field)
    return [(n, part) for n, parts in zip(names, records, strict=True) for part in parts]
