"""Give each disputed place a part of its own, with the country it is counted in and who holds it."""

from pathlib import Path
from typing import Any

import numpy as np
import shapefile  # ty: ignore[import-not-found]
import shapely  # ty: ignore[import-not-found]
import shapely.geometry  # ty: ignore[import-not-found]

#: The disputed areas cut out of the country that Natural Earth has them in, by its codes.
PLACES = {
    **{"B16": "Golan Heights", "B98": "East Jerusalem", "B19": "Western Sahara, held by Morocco"},
    **{"B35": "Abkhazia", "B37": "South Ossetia", "B36": "Transnistria"},
    **{"B09": "Azad Kashmir", "B08": "Gilgit-Baltistan", "B05": "Jammu and Kashmir"},
    **{"B07": "Aksai Chin", "B06": "Shaksgam Valley", "B00": "Arunachal Pradesh"},
    **{"B29": "Southern Kuril Islands", "B93": "Hala'ib Triangle", "B13": "Abyei"},
    **{"B56": "Essequibo"},
}
#: Parts counted in another country than the one Natural Earth gives them to, which is the one that
#: holds the ground. The first five are where the United Nations declared the change to be null or
#: invalid: General Assembly resolution 68/262, and Security Council resolutions 497, 478 and 541,
#: with the zone between the two sides of Cyprus.
#: The last is on its list of territories that do not govern themselves.
COUNTED_IN = {
    **{"Crimea": "UKR", "Golan Heights": "SYR", "East Jerusalem": "PSX"},
    **{"Northern Cyprus": "CYP", "Cyprus No Mans Area": "CYP"},
    "Western Sahara, held by Morocco": "SAH",
}
#: How near, in degrees, a point of a disputed area is to a country's to be the same point.
SAME = 0.0002
#: The least piece worth keeping when one outline is cut by another, in square degrees.
SLIVER = 1e-6

#: A ring: the number of its part, its points, and whether it is a hole.
type Ring = tuple[int, np.ndarray, bool]


def _areas(folder: Path, scale: str) -> list[tuple[dict[str, Any], shapely.Geometry]]:
    """The rows and shapes of the layer of disputed areas."""
    layer = {"10m": "admin_0_disputed_areas", "50m": "admin_0_breakaway_disputed_areas"}[scale]
    book = shapefile.Reader(str(folder / f"ne_{scale}_{layer}.zip"), encoding="utf-8")
    return [
        (r.record.as_dict(), shapely.make_valid(shapely.geometry.shape(r.shape.__geo_interface__)))
        for r in book.iterShapeRecords()
    ]


def _rings(shape: shapely.Geometry, part: int) -> list[Ring]:
    """The rings of a shape, without its slivers."""
    out = []
    for piece in shapely.get_parts(shape):
        if piece.geom_type == "Polygon" and piece.area > SLIVER:
            out.append((part, shapely.get_coordinates(piece.exterior), False))
            out += [(part, shapely.get_coordinates(hole), True) for hole in piece.interiors]
    return out


def _shape(rings: list[Ring]) -> shapely.Geometry:
    """One shape from the rings of a part."""
    land = shapely.union_all(
        [shapely.make_valid(shapely.Polygon(r)) for _, r, hole in rings if not hole]
    )
    holes = [shapely.make_valid(shapely.Polygon(r)) for _, r, hole in rings if hole]
    return shapely.difference(land, shapely.union_all(holes)) if holes else land


def split(parts: list[dict[str, Any]], rings: list[Ring], folder: Path, scale: str) -> list[Ring]:
    """Cut each of `PLACES` out of its country, adding a row to `parts`, and give the new rings.

    Every part is also given what Natural Earth says of who holds and who claims it, as `NOTE`.
    """
    areas = _areas(folder, scale)
    notes = {row["BRK_NAME"]: row["NOTE_BRK"] for row, _ in areas}
    for part in parts:
        part["NOTE"] = notes.get(part["BRK_NAME"], "") or part["NOTE_BRK"]
    for row, area in sorted(areas, key=lambda a: a[0]["BRK_A3"]):
        if row["BRK_A3"] not in PLACES:
            continue
        hosts = [i for i, p in enumerate(parts) if p["ADMIN"] == row["ADMIN"]]
        number, name = len(parts), {"SUBUNIT": PLACES[row["BRK_A3"]], "NOTE": row["NOTE_BRK"]}
        parts.append(parts[hosts[0]] | name)
        for host in hosts:
            own = [r for r in rings if r[0] == host]
            whole = _shape(own)
            if not shapely.intersects(whole, area):
                continue
            cutter = shapely.snap(area, whole, SAME)
            inside = _rings(shapely.intersection(whole, cutter), number)
            if inside:
                rings = [r for r in rings if r[0] != host] + inside
                rings += _rings(shapely.difference(whole, cutter), host)
    return rings
