"""A map of Britain and Ireland, coloured, named and framed as in an old atlas: the shortest way from nothing to a map to print.

Run it with:

    uv run python examples/map_of_countries.py out/
"""

import sys
from pathlib import Path

from pyntpot import atlas, charts
from pyntpot.ink import save_image


def main(out_dir: Path) -> Path:
    """Paint the map into `out_dir` as `isles.png`, and return its path."""
    path = out_dir / "isles.png"

    isles = atlas.MapPanel.between((90, 70, 1110, 1450), lngs=(-10.8, 2.2), lats=(49.8, 60.95))
    nations = isles.countries.parted("Scotland", "Wales", "Northern Ireland")
    seas = atlas.Names(isles, "seas")
    parts = [
        atlas.Land(isles, ("#c4584e", "#d8a03a", "#6d9455", "#5a83ad"), of=nations, edged_px=16),
        atlas.Sea(isles, "", lined=6),
        seas,
        atlas.Cities(isles, rank=7, clear_of=[seas]),
        atlas.DegreeFrame(isles, every=2),
    ]
    save_image(charts.paint_chart(charts.Chart((1200, 1520), parts), seed=1), path, seed=1)
    return path


if __name__ == "__main__":
    main(Path(sys.argv[1]))
