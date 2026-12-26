"""How-to: line the shores and carry the roads over the water, before and after.

Three figures, picked by `figure`. Each is the same close window of one map twice, the theme as
it stands above and the theme with one more option set below, except `"close-lines"`, which sets
its options in both.

- `"lines"`, the default, sets `basemap.water_lines`: fading lines follow each shore out into
  the water. Paint it on the Ambleside fixture, whose window holds Grasmere and Rydal Water.
- `"close-lines"` compares two settings of them: four lines at the default gap, then five closer
  together and evenly spaced.
- `"bridges"` sets `basemap.bridge_gap_px`: a road mapped as a bridge passes over the river.
  Paint it on the Oxford fixture, whose window holds the Castle Mill Stream and Folly Bridge.

The options are read when the basemap is fetched and painted, so each cell runs `fetch`,
`paint` and `compose` in its own style. The cells carry no place names, so the water shows. It
writes `out_dir / "water-<figure>.png"`.

Public names it uses: from `pyntpot.maps`, `Cache`, `Lettering`, `OpenTopoData`,
`OverpassFeatures`, `Style`, `Track`, `compose`, `fetch` and `paint`; from `pyntpot.ink`,
`Sheet` and `save_image`; from `pyntpot.letters`, `Setting` and `label_grid`; `LABELS`,
`GridSpec` and `grid_paper` from the sibling `labelled_grid.py`. It introduces none.

Run it with a track, a cache directory, an output directory and a contact::

    uv run python examples/how_to_water.py route.gpx cache/ out/ https://example.org/your-project
"""

import argparse
import logging
from pathlib import Path
from typing import NamedTuple

import numpy as np
from labelled_grid import LABELS, GridSpec, grid_paper
from PIL import Image

from pyntpot.ink import Sheet, save_image
from pyntpot.letters import Setting, label_grid
from pyntpot.maps import (
    Cache,
    Lettering,
    OpenTopoData,
    OverpassFeatures,
    Style,
    Track,
    compose,
    fetch,
    paint,
)

logger = logging.getLogger(__name__)

#: The example themes' directory.
THEMES_DIR = Path(__file__).resolve().parent / "themes"


class Figure(NamedTuple):
    """One figure: its theme, the options it sets, the names of its two cells and its window.

    `window` is the left, top, right and bottom of the part of the map a cell shows, as shares
    of the map's width and height. `before` is what the upper cell sets, nothing in most figures.
    """

    theme: str
    option: dict[str, float]
    names: tuple[str, str]
    window: tuple[float, float, float, float]
    before: dict[str, float] | None = None


#: The pictures `main` paints.
FIGURES: dict[str, Figure] = {
    "lines": Figure(
        "ambleside.yaml",
        {"water_lines": 4},
        ("no water-lines", "four water-lines"),
        (0.06, 0.09, 0.56, 0.38),
    ),
    "close-lines": Figure(
        "ambleside.yaml",
        {"water_lines": 5, "water_line_gap_px": 3.5, "water_line_growth": 1.0},
        ("four, 5 pixels out and widening", "five, 3.5 pixels apart"),
        (0.31, 0.21, 0.56, 0.345),
        {"water_lines": 4},
    ),
    "bridges": Figure(
        "oxford.yaml",
        {"bridge_gap_px": 3.0},
        ("no bridges", "bridges"),
        (0.0, 0.36, 0.46, 0.65),
    ),
}
#: The figure's width in pixels, the room left of the cells, above them, round them and between
#: them (the gap holds the name of the cell below).
GRID_W, LEFT, TOP, PAD, GAP = 720, 12, 44, 12, 40
#: The seed of the paper's noise and of the dither the file is written with.
SEED = 7


def _cell(
    style: Style,
    figure: Figure,
    track: Track,
    cache: Cache,
    providers: tuple[OverpassFeatures, OpenTopoData],
) -> Image.Image:
    """Paint the map in one style, unlettered, and return the figure's window of it."""
    features, elevation = providers
    basemap = fetch(track, cache, features, elevation, style)
    plates = paint(basemap, style, cache.plates_dir(basemap.key))
    route_map = compose(plates, Lettering((), (), None), basemap, style, attribution=False)
    width, height = route_map.size
    left, top, right, bottom = figure.window
    return route_map.crop(
        (round(left * width), round(top * height), round(right * width), round(bottom * height))
    )


def main(
    out_dir: Path,
    *,
    track: Path,
    cache_dir: Path,
    features: OverpassFeatures,
    elevation: OpenTopoData,
    figure: str = "lines",
) -> Path:
    """Paint a map without a water option and with it, one above the other, and save the picture.

    Args:
        out_dir: Where the picture is written; created when missing.
        track: The GPX file of the route.
        cache_dir: The fetch cache: provider payloads, and the plates painted from them.
        features: The map feature and land cover provider.
        elevation: The elevation provider.
        figure: The picture, a key of `FIGURES`.

    Returns:
        The path of the saved picture: `out_dir / "water-<figure>.png"`.

    Raises:
        ValueError: When `figure` is not a key of `FIGURES`.
    """
    if figure not in FIGURES:
        raise ValueError(f"no such figure {figure!r}; the figures are {', '.join(FIGURES)}")
    chosen = FIGURES[figure]
    gps_track, cache = Track.from_gpx(track), Cache(cache_dir)
    plain = Style.from_yaml(THEMES_DIR / chosen.theme)
    before = plain.with_fields(basemap=chosen.before) if chosen.before is not None else plain
    styles = (before, plain.with_fields(basemap=chosen.option))
    providers = (features, elevation)
    cells = [_cell(style, chosen, gps_track, cache, providers) for style in styles]

    cell_w = GRID_W - LEFT - PAD
    cell_h = round(cells[0].height * cell_w / cells[0].width)
    spec = GridSpec(GRID_W, 1, len(cells), cell_h, LEFT, TOP, GAP, PAD, PAD)
    boxes = spec.boxes()
    grid = grid_paper(Sheet(w=GRID_W, h=spec.height, gran_px=6.0, seed=SEED))
    for ((x, y, _, _),), cell in zip(boxes, cells, strict=True):
        resized = cell.resize((cell_w, cell_h), Image.Resampling.LANCZOS)
        grid[y : y + cell_h, x : x + cell_w] = np.asarray(resized, np.float32) / 255
    x, y, w, _ = boxes[1][0]
    above, below = chosen.names
    # `label_grid` names the top cell above it; the other's name sits in the gap over it.
    name = Setting(
        below,
        LABELS.px,
        anchor=(x + w / 2, y - LABELS.col_dy),
        align="middle",
        backing_wash=False,
    )
    lettered = label_grid(grid, boxes, (above,), ("",) * len(boxes), LABELS, extra=[name])
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"water-{figure}.png"
    save_image(lettered, path, seed=SEED)
    logger.info("wrote %s", path)
    return path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Paint a map without a water option and with it.")
    parser.add_argument("track", type=Path, help="the GPX file of the route")
    parser.add_argument("cache_dir", type=Path, help="the fetch cache directory")
    parser.add_argument("out_dir", type=Path, help="where the picture is written")
    parser.add_argument(
        "contact", help="how the public servers' operators can reach you, such as a project URL"
    )
    parser.add_argument("--figure", choices=tuple(FIGURES), default="lines", help="the picture")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO)
    main(
        args.out_dir,
        track=args.track,
        cache_dir=args.cache_dir,
        features=OverpassFeatures(args.contact),
        elevation=OpenTopoData(args.contact),
        figure=args.figure,
    )
