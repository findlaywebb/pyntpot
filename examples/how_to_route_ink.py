"""How-to: paint the route map with the route in another colour, width and treatment.

The map is the one `examples/route_map.py` paints, with changes to the route's ink only.
`Style.default()` gives the theme's look (or the theme, a name or a .yaml file, you name with `theme`);
`Style.with_route_ink` returns a copy whose route is inked in the colour and width you feed.
Only the route's ink changes, so the paper, the washes and the pen plates are the ones a plain
run painted: `paint` finds them current in the cache and repaints nothing, and `compose` draws
the route in the new ink.

`figure` picks the picture. `"violet"`, the default, is the map with the route in a deep violet
`#6a2c91` at 6.5 display pixels. `"pair"` is two windows on the east of the loop side by side, the
default theme's own route and the violet one, over one set of plates. `"grid"` is six small cards painted by a `for` loop: two pens down
(a wet pen, brush `MAJ1-e`; a dry pen, brush `MAJ3-e`) by three colours across (maroon, indigo and
burnt sienna). Each map is cropped to the loop, the route is drawn in the normal blend so that it
keeps its colour over water, and the rows and the columns are named in the hand. The pen's brush is
part of what `paint` draws, so the grid paints its plates twice, once per brush, each in its own
directory, and the six cells are six composes over them. The cells carry no names of places: the
hand's sizes are set in display pixels and would swamp a cell 200 pixels wide.

Public names it uses: from `pyntpot.maps`, `Cache`, `Lettering`, `OpenTopoData`,
`OverpassFeatures`, `Style`, `Track`, `compose`, `fetch`, `letter` and `paint`; from
`pyntpot.ink`, `PAINTERS_PIGMENTS`, `BrushStyle`, `Canvas`, `PaperStyle`, `Sheet`, `paper_plate`
and `save_image`; from `pyntpot.letters`, `LabelStyle` and `label_grid`, which letters the grid's
names; `GridSpec` and `grid_paper` from the sibling `labelled_grid.py`, which lay it out; it introduces none beyond
`Style.with_route_ink`. It writes `out_dir / "route-ink.png"` (`out_dir / "route-ink-pair.png"` for the pair and
`out_dir / "route-ink-grid.png"` for the grid).

Run it with a track, a cache directory, an output directory and a contact::

    uv run python examples/how_to_route_ink.py route.gpx cache/ out/ https://example.org/your-project

`main` takes the providers as arguments, as `route_map.py` does; it does not annotate the
route.
"""

import argparse
import logging
from pathlib import Path

import numpy as np
from labelled_grid import GridSpec, grid_paper
from PIL import Image

from pyntpot.ink import (
    PAINTERS_PIGMENTS,
    Canvas,
    Colour,
    PaperStyle,
    Sheet,
    paper_plate,
    save_image,
)
from pyntpot.letters import LabelStyle, label_grid
from pyntpot.maps import (
    Cache,
    Lettering,
    OpenTopoData,
    OverpassFeatures,
    Style,
    Track,
    compose,
    fetch,
    letter,
    paint,
)

logger = logging.getLogger(__name__)

#: The pictures `main` paints.
FIGURES: tuple[str, ...] = ("violet", "pair", "grid")
#: The route's colour, a `#` and six hexadecimal digits.
ROUTE_COLOUR = "#6a2c91"
#: The route's width, in display pixels.
ROUTE_WIDTH_PX = 6.5
#: What the pair shows of the map, the left, top, right and bottom as shares of its width and
#: height, and the names over its two cells.
PAIR_WINDOW = (0.49, 0.13, 0.95, 0.84)
PAIR_NAMES = ("the default", "#6a2c91, 6.5 pixels")
#: The grid's width in pixels, the room left of the cells for the rows' names, above them for the
#: columns' names, round them, and between them.
GRID_W, LEFT, TOP, PAD, GAP = 720, 104, 44, 12, 10
#: How many times a cell's size its map is painted before it is brought down with Lanczos: the
#: brushes' widths are set in display pixels, so a map painted at cell size would be all brush.
PAINT_SCALE = 2
#: How much of the route's width a cell draws; the cell is small, so the route is a little heavier.
CELL_ROUTE_SCALE = 1.5
#: The pen brushes, one row each: a wet brush and a dry one, named for the row.
ROWS: tuple[tuple[str, str], ...] = (("wet pen", "MAJ1-e"), ("dry pen", "MAJ3-e"))
#: The grid's colours across, named for the column: the maroon, indigo and burnt sienna.
COLOURS: tuple[tuple[str, str], ...] = (
    ("maroon", "#7b2335"),
    ("indigo", PAINTERS_PIGMENTS["indigo"]),
    ("burnt sienna", PAINTERS_PIGMENTS["burnt_sienna"]),
)
#: The ribbon fields that crop a cell to the loop: a small fitted ribbon and little growth round
#: the track, with the wash still wide enough to reach every edge.
CROP: dict[str, float] = {
    "ribbon_k": 4.0,
    "ribbon_c": 60.0,
    "ribbon_min_m": 260.0,
    "card_grow_mult": 0.9,
}
#: The size of the names on the grid, in pixels, the ink they are lettered in and the hand's seed.
LABEL_PX, LABEL_INK, SEED = 21.0, Colour("#4a3a2a"), 7
#: How the grid's names are lettered.
LABELS = LabelStyle(px=LABEL_PX, ink=LABEL_INK, pen_px=1.5, gran_px=6.0, seed=SEED)


def _base(theme: str | Path | None) -> Style:
    """The style of a theme name or a .yaml file read from the working directory, or `Style()`."""
    return Style.from_theme(theme) if theme is not None and theme != "" else Style()


def _violet(
    out_dir: Path,
    track: Track,
    cache: Cache,
    providers: tuple[OverpassFeatures, OpenTopoData],
    theme: str | Path | None,
    size: int | None,
) -> Path:
    """Paint the map with the route in `ROUTE_COLOUR` and save it as `route-ink.png`."""
    features, elevation = providers
    style = _base(theme).with_route_ink(colour=ROUTE_COLOUR, width_px=ROUTE_WIDTH_PX)
    if size is not None:
        style = style.with_fields(card={"display_px": size})
    basemap = fetch(track, cache, features, elevation, style)
    plates = paint(basemap, style, cache.plates_dir(basemap.key))
    lettering = letter(plates, basemap, None, style)
    route_map = compose(plates, lettering, basemap, style)
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / "route-ink.png"
    route_map.save(path)
    return path


def _pair(
    out_dir: Path,
    track: Track,
    cache: Cache,
    providers: tuple[OverpassFeatures, OpenTopoData],
    theme: str | Path | None,
    size: int | None,
) -> Path:
    """Paint one window of the map in the theme's own route ink and in the violet, side by side."""
    base = _base(theme)
    if size is not None:
        base = base.with_fields(card={"display_px": size})
    basemap = fetch(track, cache, *providers, base)
    cells: list[Image.Image] = []
    for style in (base, base.with_route_ink(colour=ROUTE_COLOUR, width_px=ROUTE_WIDTH_PX)):
        plates = paint(basemap, style, cache.plates_dir(basemap.key))
        lettering = letter(plates, basemap, None, style)
        route_map = compose(plates, lettering, basemap, style, attribution=False)
        width, height = route_map.size
        left, top, right, bottom = PAIR_WINDOW
        cells.append(
            route_map.crop(
                (
                    round(left * width),
                    round(top * height),
                    round(right * width),
                    round(bottom * height),
                )
            )
        )
    cell_w = (GRID_W - 3 * PAD) // 2
    cell_h = round(cells[0].height * cell_w / cells[0].width)
    spec = GridSpec(GRID_W, 2, 1, cell_h, PAD, TOP, PAD, PAD, PAD)
    grid = grid_paper(Sheet(w=GRID_W, h=spec.height, gran_px=6.0, seed=SEED))
    for (x, y, w, h), cell in zip(spec.boxes()[0], cells, strict=True):
        resized = cell.resize((w, h), Image.Resampling.LANCZOS)
        grid[y : y + h, x : x + w] = np.asarray(resized, np.float32) / 255
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / "route-ink-pair.png"
    save_image(label_grid(grid, spec.boxes(), PAIR_NAMES, ("",), LABELS), path, seed=SEED)
    return path


def _row_style(small: Style, brush: str) -> Style:
    """The style of one row: the map at cell size, a wet pen with the row's brush."""
    return small.with_fields(route={"route_pen_brush": brush}, route_ink={"drawn_as": "pen"})


def _grid(
    out_dir: Path,
    track: Track,
    cache: Cache,
    providers: tuple[OverpassFeatures, OpenTopoData],
    theme: str | Path | None,
    size: int | None = None,
) -> Path:
    """Paint the six cells, two pens by three colours, name them and save `route-ink-grid.png`."""
    features, elevation = providers
    base = _base(theme)
    cell_w = (GRID_W - LEFT - PAD - GAP * (len(COLOURS) - 1)) // len(COLOURS)
    small = base.with_fields(
        card={"display_px": cell_w * PAINT_SCALE},
        ribbon=CROP,
        route={"route_pen_width_px": base.route.route_pen_width_px * CELL_ROUTE_SCALE},
        route_ink={"px": base.route_ink.px * CELL_ROUTE_SCALE},
    )
    basemap = fetch(track, cache, features, elevation, small)
    key_dir = cache.plates_dir(basemap.key)
    unlettered = Lettering((), (), None)
    cells: list[list[Image.Image]] = []
    for _, brush in ROWS:
        row = _row_style(small, brush)
        plates = paint(basemap, row, key_dir / brush)
        cells.append(
            [
                compose(
                    plates,
                    unlettered,
                    basemap,
                    row.with_route_ink(colour=colour),
                    attribution=False,
                )
                for _, colour in COLOURS
            ]
        )
    cell_h = round(cells[0][0].height * cell_w / cells[0][0].width)
    spec = GridSpec(GRID_W, len(COLOURS), len(ROWS), cell_h, LEFT, TOP, GAP, PAD, PAD)
    boxes = spec.boxes()
    sheet = Sheet(w=GRID_W, h=spec.height, gran_px=6.0, seed=SEED)
    canvas = Canvas.pixels(w=GRID_W, h=spec.height)
    grid = paper_plate(sheet, canvas, PaperStyle(paper_foxing=0.0))
    for row_boxes, row_cells in zip(boxes, cells, strict=True):
        for (x, y, _, _), cell in zip(row_boxes, row_cells, strict=True):
            resized = cell.resize((cell_w, cell_h), Image.Resampling.LANCZOS)
            grid[y : y + cell_h, x : x + cell_w] = np.asarray(resized, np.float32) / 255
    columns = [name for name, _ in COLOURS]
    rows = [name for name, _ in ROWS]
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / "route-ink-grid.png"
    save_image(label_grid(grid, boxes, columns, rows, LABELS), path, seed=SEED)
    return path


def main(  # noqa: PLR0913 (the script contract fixes these keywords)
    out_dir: Path,
    *,
    track: Path,
    cache_dir: Path,
    features: OverpassFeatures,
    elevation: OpenTopoData,
    figure: str = "violet",
    theme: str | Path | None = None,
    size: int | None = None,
) -> Path:
    """Paint the violet map, the pair or the grid of route inks and save it.

    Args:
        out_dir: Where the picture is written; created when missing.
        track: The GPX file of the route.
        cache_dir: The fetch cache: provider payloads, and the plates painted from them.
        features: The map feature and land cover provider.
        elevation: The elevation provider.
        figure: The picture, one of `FIGURES`.
        theme: A theme name or a .yaml file, read from the working directory with
            `Style.from_theme`; `Style()` when absent.
        size: The violet card's or the pair's display width in pixels, the theme's own when absent; the
            grid is always `GRID_W` wide.

    Returns:
        The path of the saved picture: `out_dir / "route-ink.png"`,
        `out_dir / "route-ink-pair.png"` or `out_dir / "route-ink-grid.png"`.

    Raises:
        ValueError: When `figure` is not one of `FIGURES`.
    """
    if figure not in FIGURES:
        raise ValueError(f"no such figure {figure!r}; the figures are {', '.join(FIGURES)}")
    gps_track = Track.from_gpx(track)
    cache = Cache(cache_dir)
    paint_figure = {"violet": _violet, "pair": _pair, "grid": _grid}[figure]
    path = paint_figure(out_dir, gps_track, cache, (features, elevation), theme, size)
    logger.info("wrote %s", path)
    return path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Paint a route map with a recoloured route.")
    parser.add_argument("track", type=Path, help="the GPX file of the route")
    parser.add_argument("cache_dir", type=Path, help="the fetch cache directory")
    parser.add_argument("out_dir", type=Path, help="where the picture is written")
    parser.add_argument(
        "contact", help="how the public servers' operators can reach you, such as a project URL"
    )
    parser.add_argument("--figure", choices=FIGURES, default="violet", help="the picture")
    parser.add_argument(
        "--theme", help="a theme name or a .yaml file; the default style when absent"
    )
    parser.add_argument(
        "--size", type=int, default=None, help="the violet card's display width in pixels"
    )
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO)
    main(
        args.out_dir,
        track=args.track,
        cache_dir=args.cache_dir,
        features=OverpassFeatures(args.contact),
        elevation=OpenTopoData(args.contact),
        figure=args.figure,
        theme=args.theme,
        size=args.size,
    )
