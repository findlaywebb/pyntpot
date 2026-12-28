"""What goes with the outlines: the table of countries, lakes, rivers, cities, and names to letter."""

import re
from pathlib import Path
from typing import Any

import arcs
import numpy as np
import shapefile  # ty: ignore[import-not-found]
import shapely  # ty: ignore[import-not-found]

#: The least important lake, river, city and name that is kept, by Natural Earth's own rank.
LAKE_RANK, RIVER_RANK, CITY_RANK, NAME_RANK = {"10m": 4, "50m": 1}, 6, 4, 4
#: How far, in kilometres, a lake's shore may be moved, by scale.
SHORE = {"10m": 1.2, "50m": 2.0}
#: A river is moved by at most this part of the length of the country it is in, within these limits.
STREAM, STREAM_LEAST, STREAM_MOST = 1 / 1300, {"10m": 0.25, "50m": 0.8}, {"10m": 3.5, "50m": 4.0}
#: A country shorter than this, in kilometres, keeps rivers of this rank, which are less important.
SHORT, SHORT_RANK = 1000, 8
#: The number of the upper Þjórsá in Natural Earth, which calls it the Drau, a river in Austria, and
#: of the lower, which it ranks below: together they are one river from the ice to the sea.
THJORSA = (1159116727, 1159126449)
#: Whose colour a scrap of land takes where a table of figures does not list it: this project's
#: choice and not Natural Earth's. An empty string is no country's.
COUNTED = {
    **{"SOL": "SOM", "CYN": "CYP", "CNM": "CYP", "WSB": "CYP", "ESB": "CYP", "KAB": "KAZ"},
    **{"USG": "CUB", "BRI": "BRA", "KAS": "", "SPI": "", "BRT": "", "PGA": "", "BJN": ""},
    **{"SER": "", "SCR": "", "CSI": "AUS", "ATC": "AUS", "IOA": "AUS", "CLP": "FRA", "ALD": "FIN"},
}
#: Kosovo's code: ISO has not given it one, and the World Bank and others use this.
KOSOVO = {"KOS": "XKX"}
#: Whole numbers to a degree in the line that a name stands along: a point is within two kilometres of where it was.
SPINE_WHOLE = 50
#: Words cut short in the names, and some that are misspelt.
WORDS = (
    (r"\bMts\.?$", "Mountains"),
    (r"\bRa\.?$", "Range"),
    (r"\bCord\. ", "Cordillera "),
    (r"\bIs\.$", "Islands"),
    ("Quilian", "Qilian"),
    ("Appennini", "Apennines"),
    (r"\bPen\.$", "Peninsula"),
    (r"\bI\.$", "Island"),
    ("Honshü", "Honshū"),
    ("Kyüshü", "Kyūshū"),
    ("Hokkaidö", "Hokkaidō"),
    (r"  +", " "),
    (r" (Of|The|De|Del|Do|Da)\b(?=.)", lambda found: found[0].lower()),
)


def table(path: Path) -> tuple[list[dict[str, Any]], list[shapefile.Shape]]:
    """The rows of a shapefile with their field names in small letters, and its shapes."""
    book = shapefile.Reader(str(path), encoding="utf-8")
    return [{k.lower(): v for k, v in r.as_dict().items()} for r in book.records()], book.shapes()


def pieces(shape: shapefile.Shape) -> list[np.ndarray]:
    """The lines or rings of a shape."""
    points = np.array(shape.points)
    if not len(points):
        return []
    ends = [*shape.parts[1:], len(points)]
    return [points[a:b] for a, b in zip(shape.parts, ends, strict=True)]


def countries(path: Path) -> dict[str, np.ndarray]:
    """The table of countries, largest population first."""
    rows = sorted(table(path)[0], key=lambda r: (-r["pop_est"], r["admin"]))
    code = [r["adm0_a3"] for r in rows]
    iso = [r["iso_a3_eh"].replace("-99", "") or KOSOVO.get(r["adm0_a3"], "") for r in rows]
    counted = [COUNTED.get(c, i) for c, i in zip(code, iso, strict=True)]
    return {
        "country_code": np.array(code),
        "country_name": np.array([r["name_long"].split(" / ")[0] for r in rows]),
        "country_short": np.array([r["name"] for r in rows]),
        "country_iso3": np.array(iso),
        "country_iso2": np.array([r["iso_a2_eh"].replace("-99", "") for r in rows]),
        "country_number": np.array([max(0, int(r["iso_n3_eh"])) for r in rows], np.int16),
        "country_counted": np.array(counted),
        "country_kind": np.array([r["type"] for r in rows]),
        "country_sovereign": np.array([r["sov_a3"] for r in rows]),
        "country_continent": np.array([r["continent"] for r in rows]),
        "country_region": np.array([r["subregion"] for r in rows]),
        "country_people": np.array([r["pop_est"] for r in rows], np.int64),
        "country_label_at": np.array([(r["label_x"], r["label_y"]) for r in rows], np.float32),
        "country_label_rank": np.array([r["labelrank"] for r in rows], np.int8),
    }


def lakes(folder: Path, scale: str, whole: int) -> dict[str, np.ndarray]:
    """The larger lakes as rings; one that runs anticlockwise is an island."""
    kept = []
    for row, shape in zip(*table(folder / f"ne_{scale}_lakes.zip"), strict=True):
        if row["scalerank"] > LAKE_RANK[scale]:
            continue
        for i, ring in enumerate(pieces(shape)):
            if i == 0 or abs(arcs.area(ring)) > 6 * SHORE[scale] ** 2:
                line = arcs.simpler(ring, SHORE[scale])
                line = line if len(line) >= arcs.RING else ring
                kept.append((line, row["name"] or "", row["scalerank"], arcs.area(ring) > 0))
    lines, names, ranks, islands = zip(*kept, strict=True)
    return {
        **arcs.packed("lake", list(lines), whole),
        "lake_name": np.array(names),
        "lake_rank": np.array(ranks, np.int8),
        "lake_island": np.array(islands),
    }


def _country_sizes(
    lines: list[np.ndarray], land: list[tuple[shapely.Polygon, float]]
) -> np.ndarray:
    """How long, in kilometres, the smallest country is that holds the middle of each line."""
    tree = shapely.STRtree([ring for ring, _ in land])
    middles = shapely.points([line[len(line) // 2] for line in lines])
    out = np.full(len(lines), np.inf)
    for line, ring in tree.query(middles, predicate="within").T:
        out[line] = min(out[line], land[ring][1])
    return out


def rivers(
    folder: Path, scale: str, whole: int, land: list[tuple[shapely.Polygon, float]]
) -> dict[str, np.ndarray]:
    """The main rivers, each line with its name, its rank, and whether it crosses a lake.

    `land` is rings with the length of the country each belongs to: a river keeps the bends that
    would show on a map of its own country, and a short country keeps more rivers.
    """
    source = folder / f"ne_{scale}_rivers_lake_centerlines.zip"
    found = [
        (line, row) for row, shape in zip(*table(source), strict=True) for line in pieces(shape)
    ]
    for _, row in found:
        if row["ne_id"] in THJORSA:
            row |= {"name": "Þjórsá", "scalerank": 6}
    sizes = _country_sizes([line for line, _ in found], land)
    limits = np.clip(sizes * STREAM, STREAM_LEAST[scale], STREAM_MOST[scale])
    kept = [
        (arcs.simpler(line, near), row)
        for (line, row), near, size in zip(found, limits, sizes, strict=True)
        if row["scalerank"] <= (SHORT_RANK if size < SHORT else RIVER_RANK)
    ]
    rows = [row for _, row in kept]
    return {
        **arcs.packed("river", [line for line, _ in kept], whole),
        "river_name": np.array([row["name"] or "" for row in rows]),
        "river_rank": np.array([row["scalerank"] for row in rows], np.int8),
        "river_lake": np.array([row["featurecla"] == "Lake Centerline" for row in rows]),
    }


def cities(folder: Path, scale: str) -> dict[str, np.ndarray]:
    """The larger cities and every capital, the most important first."""
    del scale  # The finer list holds the coarser one.
    rows = table(folder / "ne_10m_populated_places.zip")[0]
    kept = [
        r
        for r in rows
        if r["featurecla"] != "Scientific station"
        and (r["scalerank"] <= CITY_RANK or r["featurecla"] == "Admin-0 capital")
    ]
    kept.sort(key=lambda r: (r["scalerank"], -r["pop_max"]))
    return {
        "city_name": np.array([r["name"] for r in kept]),
        "city_at": np.array([(r["longitude"], r["latitude"]) for r in kept], np.float32),
        "city_country": np.array([r["adm0_a3"] for r in kept]),
        "city_rank": np.array([r["scalerank"] for r in kept], np.int8),
        "city_capital": np.array([r["featurecla"] == "Admin-0 capital" for r in kept]),
        "city_people": np.array([r["pop_max"] for r in kept], np.int32),
    }


def spine(ring: np.ndarray, stations: int = 9) -> np.ndarray:
    """A line along the middle of a shape, west to east, for letters to stand on."""
    flat = ring * (np.cos(np.radians(ring[:, 1].mean())), 1)
    # Even points along the outline, so that a wiggly stretch counts no more than a straight one.
    along = np.r_[0, np.cumsum(np.hypot(*np.diff(flat, axis=0).T))]
    even = np.linspace(0, along[-1], 400)
    flat = np.stack([np.interp(even, along, flat[:, i]) for i in (0, 1)], axis=1)
    middle = flat.mean(axis=0)
    way = np.linalg.eigh(np.cov((flat - middle).T))[1][:, 1]
    way = way if way[0] >= 0 else -way
    long, across = (flat - middle) @ way, (flat - middle) @ (-way[1], way[0])
    cuts = np.linspace(long.min(), long.max(), stations + 2)
    points = []
    for a, b in zip(cuts[:-2], cuts[2:], strict=True):
        there = across[(long >= a) & (long <= b)]
        at, off = (a + b) / 2, (there.min() + there.max()) / 2 if len(there) else 0.0
        points.append(middle + at * way + off * np.array((-way[1], way[0])))
    return np.array(points) / (np.cos(np.radians(ring[:, 1].mean())), 1)


def _said(name: str) -> str:
    """A name in capitals and small letters, with its words in full."""
    name = (
        name.title().replace("\u2019S", "\u2019s").replace("'S", "'s") if name.isupper() else name
    )
    for short, full in WORDS:
        name = re.sub(short, full, name)
    return name


def names(folder: Path, scale: str) -> dict[str, np.ndarray]:
    """The names of ranges, deserts, islands and seas, each with a line to letter it along: the most important first, and of those the largest."""
    kept = []
    for kind in ("regions", "marine"):
        source = folder / f"ne_{scale}_geography_{kind}_polys.zip"
        for row, shape in zip(*table(source), strict=True):
            if row["scalerank"] > NAME_RANK or not row["name"] or not shape.points:
                continue
            ring = max(pieces(shape), key=lambda r: abs(arcs.area(r)))
            size = abs(arcs.area(ring))
            kept.append(
                (_said(row["name"]), row["featurecla"], row["scalerank"], size, spine(ring))
            )
    kept.sort(key=lambda each: (each[2], -each[3]))
    words, kinds, ranks, _, spines = zip(*kept, strict=True)
    return {
        "name_text": np.array(words),
        "name_kind": np.array([k.lower() for k in kinds]),
        "name_rank": np.array(ranks, np.int8),
        "name_spine": np.rint(np.array(spines) * SPINE_WHOLE).astype(np.int16),
    }
