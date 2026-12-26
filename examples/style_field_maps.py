"""What a few style fields do to a whole map: one field changed at a time, side by side.

Each figure is a grid of small maps of the Ambleside loop in the default theme, with the field's
value lettered over each. No map is lettered, so nothing covers the ground. A map draws its minor
roads only when it is painted large enough (`brush.minor_roads_mppd`), so the roads are painted
larger than the rest and a cell shows a window of them. `FIGURES` lists the
figures by name:

- `"roads"`: `basemap.roads` at `major`, `key`, its default, and `all`, on the east of the map.
- `"rivers"`: `basemap.rivers` at `rivers`, `key`, its default, and `all`.
- `"land-cover"`: `cover.land_cover` on and off.
- `"ribbon"`: `ribbon.ribbon_mult` at 0.5, 1 and 1.5.

A cell is one `fetch`, `paint` and `compose` in the default theme with one field set over it. It
writes `out_dir / "style-<figure>.png"` and checks no difference between its cells.

Run it with a track, a cache directory, an output directory and a contact::

    uv run python examples/style_field_maps.py route.gpx cache/ out/ https://example.org/your-project

Public names it uses: from `pyntpot.maps`, `Cache`, `Lettering`, `OpenTopoData`,
`OverpassFeatures`, `Style`, `Track`, `compose`, `fetch` and `paint`; from `pyntpot.ink`, `Sheet`
and `save_image`; from `pyntpot.letters`, `Setting` and `label_grid`; `LABELS` and `grid_paper`
from the sibling `labelled_grid.py`. It introduces none.
"""

import argparse
import logging
from pathlib import Path
from typing import NamedTuple

import numpy as np
from labelled_grid import LABELS, grid_paper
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


class Cell(NamedTuple):
    """One small map: the name lettered over it and the one field it sets over the default theme."""

    name: str
    group: str
    field: str
    value: str | bool | float


class Figure(NamedTuple):
    """One figure: its cells in one row, the display width they are painted at and what they show.

    `window` is the left, top, right and bottom of the part of the map a cell shows, as shares of
    the map's width and height.
    """

    cells: tuple[Cell, ...]
    display_px: int = 450
    window: tuple[float, float, float, float] = (0.0, 0.0, 1.0, 1.0)


#: The pictures `main` paints.
FIGURES: dict[str, Figure] = {
    "roads": Figure(
        tuple(Cell(v, "basemap", "roads", v) for v in ("major", "key", "all")),
        800,
        (0.55, 0.3, 1.0, 1.0),
    ),
    "rivers": Figure(tuple(Cell(v, "basemap", "rivers", v) for v in ("rivers", "key", "all"))),
    "land-cover": Figure(
        tuple(
            Cell(f"land cover {'on' if on else 'off'}", "cover", "land_cover", on)
            for on in (True, False)
        )
    ),
    "ribbon": Figure(
        tuple(Cell(f"{mult:g}", "ribbon", "ribbon_mult", mult) for mult in (0.5, 1.0, 1.5))
    ),
}
#: The figure's width in pixels, the margin round it and between its cells, and the room over the
#: cells for their names.
GRID_W, PAD, NAME_H = 720, 12, 40
#: The seed of the paper's noise and of the dither the file is written with.
SEED = 7


def main(
    out_dir: Path,
    *,
    track: Path,
    cache_dir: Path,
    features: OverpassFeatures,
    elevation: OpenTopoData,
    figure: str = "roads",
) -> Path:
    """Paint one figure's maps side by side, each named, and save the picture.

    Args:
        out_dir: Where the picture is written; created when missing.
        track: The GPX file of the route.
        cache_dir: The fetch cache: provider payloads, and the plates painted from them.
        features: The map feature and land cover provider.
        elevation: The elevation provider.
        figure: The picture, a key of `FIGURES`.

    Returns:
        The path of the saved picture, `out_dir / "style-<figure>.png"`.

    Raises:
        ValueError: When `figure` is not a key of `FIGURES`.
    """
    if figure not in FIGURES:
        raise ValueError(f"no such figure {figure!r}; the figures are {', '.join(FIGURES)}")
    cells, display_px, (left, top, right, bottom) = FIGURES[figure]
    gps_track, cache = Track.from_gpx(track), Cache(cache_dir)
    default = Style.default().with_fields(card={"display_px": display_px})
    maps = []
    for cell in cells:
        style = default.with_fields(**{cell.group: {cell.field: cell.value}})
        basemap = fetch(gps_track, cache, features, elevation, style)
        plates = paint(basemap, style, cache.plates_dir(basemap.key))
        bare = Lettering((), (), None)
        whole = compose(plates, bare, basemap, style, attribution=False).convert("RGB")
        w, h = whole.size
        maps.append(
            whole.crop((round(left * w), round(top * h), round(right * w), round(bottom * h)))
        )

    cell_w = (GRID_W - PAD * (len(cells) + 1)) // len(cells)
    cell_h = round(maps[0].height * cell_w / maps[0].width)
    boxes = [(PAD + i * (cell_w + PAD), NAME_H, cell_w, cell_h) for i in range(len(maps))]
    height = NAME_H + cell_h + PAD
    grid = grid_paper(Sheet(w=GRID_W, h=height, gran_px=6.0, seed=SEED))
    for (x, y, w, h), route_map in zip(boxes, maps, strict=True):
        resized = route_map.resize((w, h), Image.Resampling.LANCZOS)
        grid[y : y + h, x : x + w] = np.asarray(resized, np.float32) / 255
    names = [
        Setting(
            cell.name,
            LABELS.px,
            anchor=(x + w / 2, y - LABELS.col_dy),
            align="middle",
            backing_wash=False,
        )
        for cell, (x, y, w, _) in zip(cells, boxes, strict=True)
    ]
    lettered = label_grid(grid, [boxes], ("",) * len(boxes), ("",), LABELS, extra=names)
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"style-{figure}.png"
    save_image(lettered, path, seed=SEED)
    logger.info("wrote %s", path)
    return path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Paint maps that differ in one style field.")
    parser.add_argument("track", type=Path, help="the GPX file of the route")
    parser.add_argument("cache_dir", type=Path, help="the fetch cache directory")
    parser.add_argument("out_dir", type=Path, help="where the picture is written")
    parser.add_argument(
        "contact", help="how the public servers' operators can reach you, such as a project URL"
    )
    parser.add_argument("--figure", choices=tuple(FIGURES), default="roads", help="the picture")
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
