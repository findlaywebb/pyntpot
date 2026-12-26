"""How-to: what each theme on the "Write a theme" page does to a map, side by side.

Each figure is a grid of small maps, one theme to a cell, with the theme or the setting lettered
above it. The themes are the page's own snippets, kept as files in `themes/how-to/`, so a picture
shows what its snippet paints. `FIGURES` lists the figures by name: the packaged themes, the first
theme, how a pigment merges, colour names, palettes and pigments, names down `extends`, line
effects, a union of casings, the cover order, the six pins a leader can end in and the way a pin
faces. The cover and pin figures are painted on the Oxford fixture and the rest on Ambleside.

A theme is read when the basemap is fetched, painted and lettered, so each cell runs `fetch`,
`paint`, `letter` and `compose` in its own style; cells that differ only in their pins share one
paint. A cell shows a window of its map, not the whole card, where the point is small. It writes
`out_dir / "theme-<figure>.png"`. It does not check that a theme differs from its neighbour.

Public names it uses: from `pyntpot.maps`, `Cache`, `OpenTopoData`, `OverpassFeatures`, `Palette`,
`Style`, `Track`, `compose`, `fetch`, `letter` and `paint`; from `pyntpot.ink`, `Sheet` and `save_image`;
from `pyntpot.letters`, `Setting` and `label_grid`; `LABELS` and `grid_paper` from the sibling
`labelled_grid.py`. It introduces none.

Run it with a track, a cache directory, an output directory and a contact::

    uv run python examples/how_to_theme.py route.gpx cache/ out/ https://example.org/your-project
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
    OpenTopoData,
    OverpassFeatures,
    Palette,
    Style,
    Track,
    compose,
    fetch,
    letter,
    paint,
)

logger = logging.getLogger(__name__)

#: The page's snippets, each saved under the name the page gives it.
THEMES_DIR = Path(__file__).resolve().parent / "themes" / "how-to"

Window = tuple[float, float, float, float]


class Cell(NamedTuple):
    """One small map: the name lettered above it, its theme, and the fields set over the theme.

    `theme` is a packaged theme's name or a file in `THEMES_DIR`. `fields` maps a style group to
    the fields to change in it, for a cell that shows one value of a setting.
    """

    name: str
    theme: str
    fields: dict[str, dict[str, object]] | None = None


class Figure(NamedTuple):
    """One figure: its cells in reading order, its columns, and what a cell shows.

    `display_px` is the display width the maps are painted at. `window` is the left, top, right
    and bottom of the part of the map a cell shows, as shares of the map's width and height.
    """

    cells: tuple[Cell, ...]
    cols: int
    display_px: int
    window: Window


WHOLE: Window = (0.0, 0.0, 1.0, 1.0)
#: The west of the Ambleside loop: woods on the slopes above Grasmere and Rydal Water.
WOODS: Window = (0.14, 0.27, 0.32, 0.46)
#: The south-east of the Ambleside loop, where the route, the main road and lanes meet.
TOWN: Window = (0.7, 0.54, 0.86, 0.72)
#: A lane meeting the main road by the Rothay, south of the loop.
JUNCTION: Window = (0.67, 0.72, 0.77, 0.84)
#: A bend of the Ambleside route, close enough to read its colour.
BEND: Window = (0.5, 0.28, 0.82, 0.68)
#: The colleges north and east of the Oxford route.
COLLEGES: Window = (0.25, 0.1, 0.75, 0.6)
#: Magdalen Tower's name, its leader and its pin.
TOWER: Window = (0.43, 0.35, 0.63, 0.48)

#: The pictures `main` paints.
FIGURES: dict[str, Figure] = {
    "themes": Figure(
        (
            *(Cell(name, name) for name in ("default", "pen-and-ink", "sepia", "bold", "winter")),
            Cell("my-theme.yaml", "my-theme.yaml"),
        ),
        2,
        450,
        WHOLE,
    ),
    "first": Figure(
        (Cell("sepia", "sepia"), Cell("my-theme.yaml", "my-theme.yaml")), 2, 450, WHOLE
    ),
    "transparency": Figure(
        (
            Cell("transparency 0.03", "transparency.yaml"),
            Cell("transparency 0.9", "compare-transparency.yaml"),
        ),
        2,
        900,
        WOODS,
    ),
    "colours": Figure((Cell("sepia", "sepia"), Cell("names.yaml", "names.yaml")), 2, 450, WHOLE),
    "palette": Figure(
        tuple(
            Cell(word, "pen-and-ink", {"route_ink": {"colour": pigment.colour}})
            for word, pigment in Palette.named("plain").pigments.items()
        ),
        5,
        450,
        BEND,
    ),
    "pigments": Figure(
        (
            Cell(
                "cerulean",
                "pigments.yaml",
                {"route_ink": {"colour": Palette.named("plain").pigments["sky"].colour}},
            ),
            Cell("loch blue", "pigments.yaml"),
            Cell("slate", "pigments.yaml", {"route_ink": {"colour": "#4a5560"}}),
        ),
        3,
        450,
        BEND,
    ),
    "extends": Figure(
        (
            Cell("parent.yaml", "parent.yaml"),
            Cell("child.yaml", "child.yaml"),
            Cell("child-route.yaml", "child-route.yaml"),
        ),
        3,
        450,
        WHOLE,
    ),
    "effects": Figure(
        (Cell("no effect", "default"), Cell("effects.yaml", "effects.yaml")), 2, 900, TOWN
    ),
    "reserve": Figure(
        (Cell("no reserve", "default"), Cell("reserve.yaml", "reserve.yaml")), 2, 900, TOWN
    ),
    "unions": Figure(
        (Cell("two casings", "compare-casings.yaml"), Cell("one union", "unions.yaml")),
        2,
        900,
        JUNCTION,
    ),
    "cover-order": Figure(
        (Cell("bold", "bold"), Cell("cover-order.yaml", "cover-order.yaml")), 2, 600, COLLEGES
    ),
    "pins": Figure(
        tuple(
            Cell(
                icon.replace("_", " "),
                "default",
                {"lettering": {"pin_icon": icon, "pin_size_mult": 2.0}},
            )
            for icon in ("open_ring", "closed_ring", "dot", "cross", "flag", "none")
        ),
        2,
        900,
        TOWER,
    ),
    "pin-angle": Figure(
        (
            Cell("turned to its leader", "pins-fixed.yaml", {"lettering": {"pin_turns": True}}),
            Cell("pins-fixed.yaml", "pins-fixed.yaml"),
            Cell("pins.yaml", "pins.yaml"),
            Cell(
                "a flag at 0",
                "pins.yaml",
                {"lettering": {"pin_turns": False, "pin_angle_deg": 0.0}},
            ),
        ),
        2,
        900,
        TOWER,
    ),
}
#: The figure's width in pixels, the margin round it, and the room between two columns.
GRID_W, PAD, GAP = 720, 12, 12
#: The room above each row of cells, which holds their names.
NAME_H = 40
#: The seed of the paper's noise and of the dither the file is written with.
SEED = 7


def _style(cell: Cell, display_px: int) -> Style:
    """Load a cell's theme at the figure's display width, with the cell's fields set over it."""
    style = Style.from_theme(cell.theme, relative_to=THEMES_DIR)
    groups = {"card": {"display_px": display_px}, **(cell.fields or {})}
    return style.with_fields(**groups)


def _map(
    style: Style,
    window: Window,
    track: Track,
    cache: Cache,
    providers: tuple[OverpassFeatures, OpenTopoData],
) -> Image.Image:
    """Paint and letter the map in one style and return the window of it."""
    features, elevation = providers
    basemap = fetch(track, cache, features, elevation, style)
    plates = paint(basemap, style, cache.plates_dir(basemap.key))
    lettering = letter(plates, basemap, None, style)
    route_map = compose(plates, lettering, basemap, style, attribution=False)
    width, height = route_map.size
    left, top, right, bottom = window
    return route_map.convert("RGB").crop(
        (round(left * width), round(top * height), round(right * width), round(bottom * height))
    )


def main(
    out_dir: Path,
    *,
    track: Path,
    cache_dir: Path,
    features: OverpassFeatures,
    elevation: OpenTopoData,
    figure: str = "first",
) -> Path:
    """Paint one figure's themes side by side, each named, and save the picture.

    Args:
        out_dir: Where the picture is written; created when missing.
        track: The GPX file of the route.
        cache_dir: The fetch cache: provider payloads, and the plates painted from them.
        features: The map feature and land cover provider.
        elevation: The elevation provider.
        figure: The picture, a key of `FIGURES`.

    Returns:
        The path of the saved picture, `out_dir / "theme-<figure>.png"`.

    Raises:
        ValueError: When `figure` is not a key of `FIGURES`.
    """
    if figure not in FIGURES:
        raise ValueError(f"no such figure {figure!r}; the figures are {', '.join(FIGURES)}")
    chosen = FIGURES[figure]
    gps_track, cache = Track.from_gpx(track), Cache(cache_dir)
    maps = [
        _map(
            _style(cell, chosen.display_px), chosen.window, gps_track, cache, (features, elevation)
        )
        for cell in chosen.cells
    ]

    cols = chosen.cols
    cell_w = (GRID_W - 2 * PAD - GAP * (cols - 1)) // cols
    cell_h = round(maps[0].height * cell_w / maps[0].width)
    boxes = [
        (PAD + i % cols * (cell_w + GAP), NAME_H + i // cols * (cell_h + NAME_H), cell_w, cell_h)
        for i in range(len(maps))
    ]
    height = boxes[-1][1] + cell_h + PAD
    grid = grid_paper(Sheet(w=GRID_W, h=height, gran_px=6.0, seed=SEED))
    for (x, y, w, h), cell_map in zip(boxes, maps, strict=True):
        resized = cell_map.resize((w, h), Image.Resampling.LANCZOS)
        grid[y : y + h, x : x + w] = np.asarray(resized, np.float32) / 255
    names = [
        Setting(
            cell.name,
            LABELS.px,
            anchor=(x + w / 2, y - LABELS.col_dy),
            align="middle",
            backing_wash=False,
        )
        for cell, (x, y, w, _) in zip(chosen.cells, boxes, strict=True)
    ]
    lettered = label_grid(grid, [boxes], ("",) * len(boxes), ("",), LABELS, extra=names)
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"theme-{figure}.png"
    save_image(lettered, path, seed=SEED)
    logger.info("wrote %s", path)
    return path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Paint the theme page's themes side by side.")
    parser.add_argument("track", type=Path, help="the GPX file of the route")
    parser.add_argument("cache_dir", type=Path, help="the fetch cache directory")
    parser.add_argument("out_dir", type=Path, help="where the picture is written")
    parser.add_argument(
        "contact", help="how the public servers' operators can reach you, such as a project URL"
    )
    parser.add_argument("--figure", choices=tuple(FIGURES), default="first", help="the picture")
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
