"""Make `rivers-africa.npz`: the main rivers of Africa, as lines of longitude and latitude.

It takes one file by hand from Natural Earth: the rivers and lake centre lines at 1:10 million, `ne_10m_rivers_lake_centerlines.zip`.

Run it with `uv run --with pyshp --with shapely python examples/pictures/data/atlas/make_african_rivers.py FILE`.
"""

import argparse
from pathlib import Path

import numpy as np
import shapefile  # ty: ignore[import-not-found]
import shapely  # ty: ignore[import-not-found]

#: The west, south, east and north that a river has to lie inside, in degrees.
BOX = (-18.0, -35.5, 51.5, 33.0)
#: The least important rank that is kept, from Natural Earth's own ranking, in which 0 is the greatest.
RANK = 6
#: Rivers of a lesser rank that are the chief ones of a smaller country.
ALSO = {
    "Aïna", "Bandama", "Bandama Blanc", "Gambia", "Ivindo", "Komoé",
    "Mbini", "Ngounie", "Ogooué", "Oti", "Ouémé", "Saint Paul",
}  # fmt: skip
#: How far a line may be moved to save points, and to what a point is rounded, in degrees.
NEAR, ROUND = 0.01, 0.001


def main() -> None:
    """Write the rivers from the file named on the command line."""
    ask = argparse.ArgumentParser(description=__doc__)
    ask.add_argument("file", type=Path, help="the zipped shapefile of rivers")
    ask.add_argument("--out", type=Path, default=Path(__file__).parent)
    given = ask.parse_args()
    west, south, east, north = BOX
    lines = []
    for each in shapefile.Reader(str(given.file), encoding="utf-8").iterShapeRecords():
        main_one = each.record["scalerank"] <= RANK or each.record["name"] in ALSO
        if not main_one or not each.shape.points:
            continue
        points = np.array(each.shape.points)
        for start, end in zip(each.shape.parts, [*each.shape.parts[1:], len(points)], strict=True):
            line = points[start:end]
            if len(line) > 1 and ((line > (west, south)) & (line < (east, north))).all():
                fewer = shapely.LineString(line).simplify(NEAR).coords
                lines.append(np.rint(np.array(fewer) / ROUND).astype(np.int32))
    np.savez_compressed(
        given.out / "rivers-africa.npz",
        allow_pickle=False,
        points=np.concatenate(lines),
        start=np.append(0, np.cumsum([len(line) for line in lines])).astype(np.int32),
        to_a_degree=np.array(round(1 / ROUND)),
    )


if __name__ == "__main__":
    main()
