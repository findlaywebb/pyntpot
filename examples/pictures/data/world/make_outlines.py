"""Rebuild `outlines.npz`: every country as arcs, with lakes, rivers, cities and names.

It fetches nothing. Give it the folder of Natural Earth's zipped shapefiles that `README.md` lists.
`--scale 50m --out outlines-small.npz` builds the smaller set. Run it with
`uv run --with pyshp --with shapely`.
"""

import argparse
from pathlib import Path
from typing import Any

import arcs
import numpy as np
import shapefile  # ty: ignore[import-not-found]
import shapely  # ty: ignore[import-not-found]
import shapely.geometry  # ty: ignore[import-not-found]
from disputed_places import COUNTED_IN, split
from outline_words import cities, countries, lakes, names, rivers

#: Whole numbers to a degree in the file: a point is within 80 metres of where it was.
SCALE = 1000
#: A country keeps the bends that would show with its largest piece this many pixels long.
SHEET = 950
#: The least and the greatest distance, in kilometres, that a line may be moved, by scale.
LEAST, MOST = {"10m": 0.08, "50m": 0.5}, {"10m": 3.5, "50m": 6.0}
#: An island smaller than this many times the square of that distance is left out.
SPECK = 5.0
#: How often a crossing is tried again, and how many times the allowed distance is about it.
ROUNDS, ABOUT = 10, 4
#: What an arc is, in the order the file numbers them.
COAST, BORDER, INNER, EDGE = range(4)


def rings(path: Path) -> tuple[list[dict[str, Any]], list[tuple[int, np.ndarray, bool]]]:
    """The table of a polygon shapefile, and its rings with the row each belongs to."""
    book = shapefile.Reader(str(path), encoding="utf-8")
    out = []
    for row, shape in enumerate(book.iterShapes()):
        points = np.array(shape.points)
        for a, b in zip(shape.parts, [*shape.parts[1:], len(points)], strict=True):
            # A shapefile runs its outer rings clockwise and its holes anticlockwise.
            out.append((row, points[a:b], arcs.area(points[a:b]) > 0))
    return [r.as_dict() for r in book.records()], out


def reach(net: arcs.Net, owner: list[int], count: int) -> np.ndarray:
    """The length in kilometres of the diagonal round each country's largest piece."""
    most, out = np.zeros(count), np.zeros(count)
    for ring, part in zip(net.rings, net.part, strict=True):
        line = arcs.joined(net, ring)
        size, country = abs(arcs.area(line)), owner[part]
        if size > most[country]:
            wide, tall = np.ptp(line, axis=0) * (np.cos(np.radians(line[:, 1].mean())), 1)
            most[country], out[country] = size, np.hypot(wide, tall) * arcs.KM
    return out


def thin(net: arcs.Net, allowed: np.ndarray, scale: str) -> np.ndarray:
    """Simplify the arcs where they stand, and give the distance allowed to each.

    `allowed` is the distance for each part: a border takes the shorter of its two.

    Where a ring comes out crossing itself, the stretch about the crossing is taken again from the
    source with half the distance, until it no longer does.
    """
    near = np.array([min(allowed[p] for p in side) for side in net.sides])
    near[np.array(net.label) == arcs.EDGE] = LEAST[scale]
    source = list(net.arcs)
    care = [np.full(len(line), d) for line, d in zip(source, near, strict=True)]
    net.arcs = [arcs.simpler(line, d) for line, d in zip(source, near, strict=True)]
    todo = set(range(len(net.rings)))
    for _ in range(ROUNDS):
        again = set()
        for ring in todo:
            places = _crossings(arcs.joined(net, net.rings[ring]))
            again |= {
                i for n in net.rings[ring] if _closer(source[i := abs(n) - 1], care[i], places)
            }
        for i in again:
            net.arcs[i] = arcs.simpler(source[i], care[i])
        todo = {r for r, ring in enumerate(net.rings) if again & {abs(n) - 1 for n in ring}}
    return near


def _closer(line: np.ndarray, care: np.ndarray, places: np.ndarray) -> bool:
    """Halve the distance allowed near each of the places, and say whether any point is near one."""
    found = False
    for place in places:
        wide = np.cos(np.radians(place[1])), 1
        there = np.hypot(*((line - place) * wide * arcs.KM).T) < ABOUT * care
        care[there] /= 2
        found |= bool(there.any())
    return found


def _crossings(line: np.ndarray) -> np.ndarray:
    """The places where a ring, in the whole numbers it is written in, crosses or touches itself."""
    whole = np.rint(line * SCALE)
    whole = whole[np.r_[True, np.any(np.diff(whole, axis=0) != 0, axis=1)]]
    if len(whole) < arcs.RING:
        return line[:1]
    if shapely.is_valid(shapely.polygons(whole)):
        return np.empty((0, 2))
    pieces = shapely.get_parts(shapely.node(shapely.linestrings(whole)))
    ends = np.concatenate([shapely.get_coordinates(p)[[0, -1]] for p in pieces])
    places, times = np.unique(ends, axis=0, return_counts=True)
    return places[times > 2] / SCALE  # noqa: PLR2004 - a ring's own start is met twice


def without_specks(net: arcs.Net, near: np.ndarray, owner: list[int]) -> arcs.Net:
    """Leave out the islands too small to draw, but never a country's or a part's largest piece."""
    sizes = [abs(arcs.area(arcs.joined(net, ring))) for ring in net.rings]
    largest: dict[tuple[str, int], int] = {}
    for i, part in enumerate(net.part):
        for key in (("part", part), ("country", owner[part])):
            if key not in largest or sizes[i] > sizes[largest[key]]:
                largest[key] = i
    kept = set(largest.values())
    out, number = arcs.Net(), {}
    for i, ring in enumerate(net.rings):
        alone = len(ring) == 1 and len(net.sides[abs(ring[0]) - 1]) == 1
        if alone and i not in kept and sizes[i] < SPECK * near[abs(ring[0]) - 1] ** 2:
            continue
        for n in ring:
            if abs(n) not in number:
                out.arcs.append(net.arcs[abs(n) - 1])
                out.sides.append(net.sides[abs(n) - 1])
                out.label.append(net.label[abs(n) - 1])
                number[abs(n)] = len(out.arcs)
        out.rings.append([int(np.sign(n)) * number[abs(n)] for n in ring])
        out.part.append(net.part[i])
        out.hole.append(net.hole[i])
    return out


def disputed(path: Path) -> shapely.Geometry:
    """Every border that Natural Earth does not call an international boundary, as lines."""
    book = shapefile.Reader(str(path), encoding="utf-8")
    return shapely.union_all(
        [
            shapely.geometry.shape(row.shape.__geo_interface__)
            for row in book.iterShapeRecords()
            if not row.record["FEATURECLA"].startswith("International")
        ]
    )


def outlines(folder: Path, scale: str, sheet: int) -> dict[str, np.ndarray]:
    """The countries, their arcs, rings, parts and table, and the rivers, which follow their detail."""
    parts, polygons = rings(folder / f"ne_{scale}_admin_0_map_subunits.zip")
    table = countries(folder / f"ne_{scale}_admin_0_countries.zip")
    row = {code: i for i, code in enumerate(table["country_code"])}
    polygons = split(parts, polygons, folder, scale)
    held = np.array([row[p["ADM0_A3"]] for p in parts])
    owner = [row[COUNTED_IN.get(p["SUBUNIT"], p["ADM0_A3"])] for p in parts]
    net = arcs.cut(polygons, disputed(folder / f"ne_{scale}_admin_0_boundary_lines_land.zip"))
    size = reach(net, owner, len(row))[owner]
    land = [(shapely.Polygon(ring), size[part]) for part, ring, hole in polygons if not hole]
    near = thin(net, np.clip(size / sheet, LEAST[scale], MOST[scale]), scale)
    net = without_specks(net, near, owner)
    sides = np.array([[*sorted(side), -1][:2] for side in net.sides], np.int16)
    abroad = [len({owner[p] for p in side}) > 1 for side in net.sides]
    kind = np.where(sides[:, 1] < 0, COAST, np.where(abroad, BORDER, INNER))
    # A line that is a border by one reckoning and not by the other is in dispute too.
    moved = np.array(abroad) != (held[sides[:, 0]] != held[sides[:, 1]])
    doubtful = (np.array(net.label) == arcs.DOUBTFUL) | moved
    sizes = [len(ring) for ring in net.rings]
    return {
        "scale": np.array(SCALE),
        **arcs.packed("arc", net.arcs, SCALE),
        "arc_kind": np.where(np.array(net.label) == arcs.EDGE, EDGE, kind).astype(np.uint8),
        "arc_part": sides,
        "arc_disputed": doubtful & (sides[:, 1] >= 0),
        "ring_arcs": np.array([n for ring in net.rings for n in ring], np.int16),
        "ring_start": np.cumsum([0, *sizes]).astype(np.int32),
        "ring_part": np.array(net.part, np.int16),
        "ring_hole": np.array(net.hole),
        "part_name": np.array([p["SUBUNIT"] for p in parts]),
        "part_country": np.array(owner, np.int16),
        "part_held": held.astype(np.int16),
        "part_note": np.array([p["NOTE"] for p in parts]),
        **table,
        **rivers(folder, scale, SCALE, land),
    }


def main() -> None:
    """Write the outlines from the folder of sources named on the command line."""
    ask = argparse.ArgumentParser(description=__doc__)
    ask.add_argument("sources", type=Path, help="the folder of zipped shapefiles")
    ask.add_argument("--scale", choices=("10m", "50m"), default="10m")
    ask.add_argument("--sheet", type=int, default=SHEET, help="pixels along a country")
    ask.add_argument("--out", type=Path, default=Path(__file__).parent / "outlines.npz")
    given = ask.parse_args()
    np.savez_compressed(
        given.out,
        allow_pickle=False,
        **outlines(given.sources, given.scale, given.sheet),
        **lakes(given.sources, given.scale, SCALE),
        **cities(given.sources, given.scale),
        **names(given.sources, given.scale, SCALE),
    )


if __name__ == "__main__":
    main()
