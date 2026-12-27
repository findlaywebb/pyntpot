"""Windermere's shores, and every river and beck that runs into it, from Ordnance Survey's open maps."""

import sqlite3
import struct
import tempfile
import zipfile
from collections import defaultdict
from pathlib import Path
from typing import Any

import numpy as np
import shapefile  # ty: ignore[import-not-found]
import shapely  # ty: ignore[import-not-found]

#: The box looked in, in metres: west, south, east, north.
BOX = (325_000, 484_000, 346_000, 516_000)
#: How far a line that is kept may lie from the survey's, in metres: a river, and a shore.
RIVER_NEAR, SHORE_NEAR = 12, 5
#: The smallest water drawn with a shore, in square metres.
SMALLEST = 20_000
#: Bytes of a geopackage's header before its envelope, and in each kind of envelope.
HEADER, ENVELOPES = 8, (0, 32, 48, 48, 64)


def _points(blob: bytes) -> np.ndarray:
    """A geopackage's line, as metres east and north."""
    body = blob[HEADER + ENVELOPES[(blob[3] >> 1) & 7] :]
    order = "<" if body[0] else ">"
    count = struct.unpack(f"{order}I", body[5:9])[0]
    return np.frombuffer(body, f"{order}f8", 2 * count, 9).reshape(-1, 2)


def _links(archive: Path) -> list[tuple[Any, ...]]:
    """Each link of a river in the box: its form, name, first and last node, and shape."""
    west, south, east, north = BOX
    ask = """SELECT form, watercourse_name, start_node, end_node, l.geometry FROM watercourse_link l
        JOIN rtree_watercourse_link_geometry r ON l.fid = r.id
        WHERE r.maxx > ? AND r.minx < ? AND r.maxy > ? AND r.miny < ?"""
    with tempfile.TemporaryDirectory() as room, zipfile.ZipFile(archive) as z:
        path = z.extract("Data/oprvrs_gb.gpkg", room)
        link = sqlite3.connect(path)
        rows = link.execute(ask, (west, east, south, north)).fetchall()
        link.close()
    return rows


def _joined(parts: list[np.ndarray], key: str) -> dict[str, np.ndarray]:
    """Lines end to end in kilometres, with the first index of each."""
    return {
        key: np.concatenate(parts).astype(np.float32) / 1000,
        f"{key}_start": np.cumsum([0, *(len(p) for p in parts[:-1])]).astype(np.int32),
    }


def rivers(archive: Path) -> dict[str, Any]:
    """All that runs to the foot of the lake, by going upstream from where the Leven leaves it.

    A link through the middle of a lake is kept and marked in `river_lake`.
    """
    into = defaultdict(list)
    links = _links(archive)
    for link in links:
        into[link[3]].append(link)
    # The Leven's first link is the one that begins where a lake's link ends.
    lakes = {link[3] for link in links if link[0] == "lake"}
    foot = [link for link in links if link[1] == "River Leven" and link[2] in lakes]
    top = max(foot, key=lambda link: _points(link[4])[0, 1])
    kept, todo, seen = [], [top[2]], set()
    while todo:
        node = todo.pop()
        if node in seen:
            continue
        seen.add(node)
        kept += into[node]
        todo += [link[2] for link in into[node]]
    lines = [shapely.LineString(_points(link[4])).simplify(RIVER_NEAR) for link in kept]
    return _joined([np.array(line.coords) for line in lines], "river") | {
        "river_name": [link[1] or "" for link in kept],
        "river_lake": np.array([link[0] == "lake" for link in kept]),
    }


def _named(archive: Path) -> list[Any]:
    """The surface water of one hundred-kilometre square that lies in the box."""
    with tempfile.TemporaryDirectory() as room, zipfile.ZipFile(archive) as z:
        names = [n for n in z.namelist() if "SurfaceWater_Area." in n]
        paths = [Path(z.extract(n, room)) for n in names]
        with shapefile.Reader(str(next(p for p in paths if p.suffix == ".shp"))) as r:
            return [shapely.geometry.shape(s.__geo_interface__) for s in r.iterShapes(bbox=BOX)]


def _called(water: shapely.Polygon, names: dict[str, tuple[float, ...]]) -> str:
    """The name of a lake: that of the longest named thing in it, and any half as long."""
    held = {
        n: at[2]
        for n, at in names.items()
        if water.contains(shapely.Point(1000 * at[0], 1000 * at[1]))
    }
    return " and ".join(n for n, long in held.items() if long > max(held.values()) / 2)


def lakes(
    archives: list[Path], river: np.ndarray, names: dict[str, tuple[float, ...]]
) -> dict[str, Any]:
    """The shore of each lake and tarn that a kept river runs through, the largest first.

    The maps cut a lake where two squares meet, so the parts are grown by half a metre, joined
    and drawn in again.
    """
    parts = [p.buffer(0.5) for archive in archives for p in _named(archive)]
    whole = shapely.unary_union(parts).buffer(-0.5)
    ways = shapely.MultiPoint(river * 1000).buffer(1)
    kept = [p for p in whole.geoms if p.area > SMALLEST and p.intersects(ways)]
    kept.sort(key=lambda p: -p.area)
    filled = [shapely.Polygon(p.exterior) for p in kept]
    rings, lake, island = [], [], []
    for i, p in enumerate(kept):
        for j, ring in enumerate((p.exterior, *p.interiors)):
            rings.append(np.array(ring.simplify(SHORE_NEAR).coords))
            lake.append(i)
            island.append(j > 0)
    return _joined(rings, "shore") | {
        "shore_lake": np.array(lake, np.int32),
        "shore_island": np.array(island),
        "lake": [_called(p, names) for p in filled],
    }
