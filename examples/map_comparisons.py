"""How-to: one part of a map painted several times, with one setting changed each time.

Each figure is a grid of cells, one value to a cell, with the value lettered above it. Every cell
shows the same window of the same map, so what differs is what the setting does. `FIGURES` lists
the painted figures by name:

- `"seeds"`, the default: `paper.sheet_seed` and `hand.label_seed` moved together to 1, 2 and 3.
- `"relief"`: `cover.relief_strength` at 0, 1, 2 and 4, on Loughrigg Fell, with no route or names.
- `"card-sizes"`: `card.display_px` at 450, 900 and 1350, each brought to one width.

`"contours"` is not painted by the library: a painted map never shows a contour. It draws the lines
`vector_layers` returns at 100 m and at 25 m, with the route.

Every figure is made for the Ambleside fixture. A style is read when the basemap is fetched,
painted and lettered, so each painted cell runs every stage. It writes
`out_dir / "map-<figure>.png"`. It does not check that a cell differs from its neighbour.

Public names it uses: from `pyntpot.maps`, `Cache`, `OpenTopoData`,
`OverpassFeatures`, `Style`, `Track`, `VectorLine`, `compose`, `fetch`, `letter`, `paint` and
`vector_layers`; from `pyntpot.ink`, `Sheet` and `save_image`; from `pyntpot.letters`, `Setting` and
`label_grid`; `LABELS` and `grid_paper` from the sibling `labelled_grid.py`. It introduces none.

Run it with a track, a cache directory, an output directory and a contact::

    uv run python examples/map_comparisons.py route.gpx cache/ out/ https://example.org/your-project
"""

import argparse
import logging
from pathlib import Path
from typing import NamedTuple

import numpy as np
from labelled_grid import LABELS, grid_paper
from PIL import Image, ImageChops, ImageDraw

from pyntpot.ink import Sheet, save_image
from pyntpot.letters import Setting, label_grid
from pyntpot.maps import (
    Cache,
    OpenTopoData,
    OverpassFeatures,
    Style,
    Track,
    VectorLine,
    compose,
    fetch,
    letter,
    paint,
    vector_layers,
)

logger = logging.getLogger(__name__)

Window = tuple[float, float, float, float]
Providers = tuple[OverpassFeatures, OpenTopoData]


class Cell(NamedTuple):
    """One map: the name lettered above it, and the style fields it sets, by group."""

    name: str
    fields: dict[str, dict[str, object]]


class Figure(NamedTuple):
    """One painted figure: its cells in reading order, its columns, and what a cell shows.

    `card` is the card's own size where the figure does not change it. `window` is the left, top,
    right and bottom of the part of the map a cell shows, as shares of its width and height.
    `bare` leaves out the route and the names.
    """

    cells: tuple[Cell, ...]
    cols: int
    card: dict[str, object]
    window: Window
    bare: bool = False


#: The painted pictures.
FIGURES: dict[str, Figure] = {
    "seeds": Figure(
        tuple(
            Cell(f"seed {n}", {"paper": {"sheet_seed": n}, "hand": {"label_seed": n}})
            for n in (1, 2, 3)
        ),
        1,
        {"display_px": 780},
        # Rydal Water, Rydal and Pelter Bridge, north of the loop.
        (0.33, 0.15, 0.8, 0.35),
    ),
    "relief": Figure(
        tuple(
            Cell(f"relief_strength {strength:g}", {"cover": {"relief_strength": strength}})
            for strength in (0.0, 1.0, 2.0, 4.0)
        ),
        2,
        {"display_px": 900, "supersample": 1},
        # Loughrigg Fell, inside the loop.
        (0.13, 0.27, 0.58, 0.8),
        bare=True,
    ),
    "card-sizes": Figure(
        tuple(Cell(f"display_px {px}", {"card": {"display_px": px}}) for px in (450, 900, 1350)),
        3,
        {"supersample": 1},
        # The east of the loop, from Pelter Bridge to Ambleside.
        (0.5, 0.18, 0.95, 0.84),
    ),
}
#: The contour lines' intervals in metres, one cell each.
INTERVALS: tuple[float, ...] = (100.0, 25.0)
#: The ground the contours are drawn on, their ink and the route's, and the widths of a minor and a major line and the route, in pixels.
GROUND, CONTOUR_INK, ROUTE_INK = (252, 248, 238), (120, 84, 48), (194, 32, 80)
MINOR_PX, MAJOR_PX, ROUTE_PX = 1, 2, 3
#: The figure's width in pixels, the margin round it and between its columns, and the room over
#: each row of cells for their names.
GRID_W, PAD, NAME_H = 720, 12, 40
#: How many times its size the contours are drawn before they are brought down.
DRAW_SCALE = 3
#: The seed of the paper's noise and of the dither the file is written with.
SEED = 7


def _painted(
    cell: Cell, figure: Figure, track: Track, cache: Cache, providers: Providers
) -> Image.Image:
    """Paint the map with a cell's fields over the default style, and return the figure's window."""
    card = {**figure.card, **cell.fields.get("card", {})}
    style = Style.default().with_fields(**{**cell.fields, "card": card})
    basemap = fetch(track, cache, *providers, style)
    plates_dir = cache.plates_dir(basemap.key)
    plates = paint(basemap, style, plates_dir)
    if figure.bare:
        paper, wash = (
            Image.open(plates_dir / name).convert("RGB") for name in ("paper.webp", "wash.webp")
        )
        card_image = ImageChops.multiply(paper, wash.resize(paper.size, Image.Resampling.LANCZOS))
    else:
        lettering = letter(plates, basemap, None, style)
        card_image = compose(plates, lettering, basemap, style, attribution=False)
    width, height = card_image.size
    left, top, right, bottom = figure.window
    return card_image.convert("RGB").crop(
        (round(left * width), round(top * height), round(right * width), round(bottom * height))
    )


def _points(line: VectorLine) -> list[tuple[float, float]]:
    """Return a contour's points in card metres: its path is `M` and `L` with absolute points."""
    pairs = (pair.lstrip("ML").split(",") for pair in line.path.split())
    return [(float(x), float(y)) for x, y in pairs]


def _contours(track: Track, cache: Cache, providers: Providers, width: int) -> list[Image.Image]:
    """Draw the track's contour lines at each of `INTERVALS`, with the route."""
    cells: list[Image.Image] = []
    for interval in INTERVALS:
        style = Style.default().with_fields(
            basemap={"hillshade_mode": "contours", "contour_interval": interval}
        )
        basemap = fetch(track, cache, *providers, style)
        layers = vector_layers(track, cache, basemap.key, style)
        if layers is None:
            raise LookupError(f"nothing is cached under {basemap.key}")
        west, south, east, north = layers.clip
        scale = width * DRAW_SCALE / (east - west)
        cell = Image.new("RGB", (width * DRAW_SCALE, round((north - south) * scale)), GROUND)
        draw = ImageDraw.Draw(cell)
        lines = [
            (_points(line), CONTOUR_INK, MAJOR_PX if line.cls == "major" else MINOR_PX)
            for line in layers.contours
        ]
        for points, ink, px in [*lines, (list(basemap.track), ROUTE_INK, ROUTE_PX)]:
            path = [((x - west) * scale, (north - y) * scale) for x, y in points]
            draw.line(path, fill=ink, width=px * DRAW_SCALE, joint="curve")
        cells.append(cell)
    return cells


def _grid(cells: list[Image.Image], names: list[str], cols: int) -> np.ndarray:
    """Lay the cells on paper, `cols` across, each named above, and return the picture."""
    cell_w = (GRID_W - PAD * (cols + 1)) // cols
    cell_h = round(cells[0].height * cell_w / cells[0].width)
    boxes = [
        (PAD + i % cols * (cell_w + PAD), NAME_H + i // cols * (cell_h + NAME_H), cell_w, cell_h)
        for i in range(len(cells))
    ]
    grid = grid_paper(Sheet(w=GRID_W, h=boxes[-1][1] + cell_h + PAD, gran_px=6.0, seed=SEED))
    for (x, y, w, h), cell in zip(boxes, cells, strict=True):
        resized = cell.resize((w, h), Image.Resampling.LANCZOS)
        grid[y : y + h, x : x + w] = np.asarray(resized, np.float32) / 255
    settings = [
        Setting(
            name,
            LABELS.px,
            anchor=(x + w / 2, y - LABELS.col_dy),
            align="middle",
            backing_wash=False,
        )
        for name, (x, y, w, _) in zip(names, boxes, strict=True)
    ]
    return label_grid(grid, [boxes], ("",) * len(boxes), ("",), LABELS, extra=settings)


def main(
    out_dir: Path,
    *,
    track: Path,
    cache_dir: Path,
    features: OverpassFeatures,
    elevation: OpenTopoData,
    figure: str = "seeds",
) -> Path:
    """Paint one figure's maps, or draw its contours, side by side, and save the picture.

    Args:
        out_dir: Where the picture is written; created when missing.
        track: The GPX file of the route.
        cache_dir: The fetch cache: provider payloads, and the plates painted from them.
        features: The map feature and land cover provider.
        elevation: The elevation provider.
        figure: The picture, a key of `FIGURES` or `"contours"`.

    Returns:
        The path of the saved picture, `out_dir / "map-<figure>.png"`.

    Raises:
        ValueError: When there is no such `figure`.
        LookupError: When the fetch left nothing in the cache to draw contours from.
    """
    if figure not in (*FIGURES, "contours"):
        known = ", ".join((*FIGURES, "contours"))
        raise ValueError(f"no such figure {figure!r}; the figures are {known}")
    gps_track, cache, providers = Track.from_gpx(track), Cache(cache_dir), (features, elevation)
    if figure == "contours":
        cells = _contours(gps_track, cache, providers, (GRID_W - 3 * PAD) // 2)
        lettered = _grid(cells, [f"every {interval:g} m" for interval in INTERVALS], 2)
    else:
        chosen = FIGURES[figure]
        cells = [_painted(cell, chosen, gps_track, cache, providers) for cell in chosen.cells]
        lettered = _grid(cells, [cell.name for cell in chosen.cells], chosen.cols)
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"map-{figure}.png"
    save_image(lettered, path, seed=SEED)
    logger.info("wrote %s", path)
    return path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Paint a map with one setting changed.")
    parser.add_argument("track", type=Path, help="the GPX file of the route")
    parser.add_argument("cache_dir", type=Path, help="the fetch cache directory")
    parser.add_argument("out_dir", type=Path, help="where the picture is written")
    parser.add_argument(
        "contact", help="how the public servers' operators can reach you, such as a project URL"
    )
    parser.add_argument(
        "--figure", choices=(*FIGURES, "contours"), default="seeds", help="the picture"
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
    )
