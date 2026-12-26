"""How-to: what your own names, notes and marked stretches do to a map, close up.

Each figure is a window, or a pair or a grid of labelled windows, on one map whose lettering
changes from cell to cell. The annotations are the ones the guides quote from their own scripts,
so a picture shows what its guide's snippet letters. `FIGURES` lists the figures by name:

- `"stretch"`: the two stretches of `how_to_mark_a_stretch.py`;
- `"intents"`: one stretch in each of the four inks an `intent` can pick;
- `"wrap"`: the Y Fenni map before and after a dearer `wrap_cost`;
- `"places"`: the map's own names, and the places and road of `how_to_places_and_roads.py`;
- `"chosen"`: the map's own landmarks, and the summits `how_to_choose_names.py` picks;
- `"notes"`: the two notes of `how_to_journal_notes.py`.

Only the lettering differs between the cells, so each figure paints its map once. The `"wrap"`
figure is painted on the Y Fenni fixture, with its theme and landmarks, and the rest on
Ambleside in the default theme. It writes `out_dir / "names-<figure>.png"`. It does not check
that a cell differs from its neighbour.

Public names it uses: from `pyntpot.maps`, `Annotations`, `Cache`, `JournalNote`, `Landmark`,
`OpenTopoData`, `OverpassFeatures`, `PlacementStyle`, `SpanRequest`, `Style`, `Track`,
`candidate_export`, `compose`, `fetch`, `letter` and `paint`; from `pyntpot.ink`, `Sheet` and
`save_image`; from `pyntpot.letters`, `Setting` and `label_grid`; `LABELS` and `grid_paper`
from the sibling `labelled_grid.py`. It introduces none.

Run it with a track, a cache directory, an output directory and a contact::

    uv run python examples/how_to_names_on_the_map.py route.gpx cache/ out/ https://example.org/your-project
"""

import argparse
import logging
import tomllib
from pathlib import Path
from typing import Any, Literal, NamedTuple

import numpy as np
from labelled_grid import LABELS, grid_paper
from PIL import Image

from pyntpot.ink import Sheet, save_image
from pyntpot.letters import Setting, label_grid
from pyntpot.maps import (
    Annotations,
    Cache,
    JournalNote,
    Landmark,
    OpenTopoData,
    OverpassFeatures,
    PlacementStyle,
    SpanRequest,
    Style,
    Track,
    candidate_export,
    compose,
    fetch,
    letter,
    paint,
)

logger = logging.getLogger(__name__)

EXAMPLES = Path(__file__).resolve().parent

Window = tuple[float, float, float, float]


class Cell(NamedTuple):
    """One window on the map: the label over it, its annotations, and the price of a broken name.

    An empty `label` leaves the room over the cell out. `wrap_cost` of `None` keeps the theme's.
    """

    label: str
    annotations: Annotations | None = None
    wrap_cost: float | None = None


class Figure(NamedTuple):
    """One figure: its columns, and the part of the map each cell shows.

    `window` is the left, top, right and bottom of that part, as shares of the map's width and
    height. `theme` is a packaged theme's name or a file beside this script.
    """

    cols: int
    window: Window
    theme: str = "default"


#: The figures `main` paints.
FIGURES: dict[str, Figure] = {
    "stretch": Figure(1, (0.13, 0.2, 0.79, 0.77)),
    "intents": Figure(2, (0.36, 0.25, 0.64, 0.5)),
    "wrap": Figure(2, (0.28, 0.39, 0.572, 0.755), "themes/y-fenni.yaml"),
    "places": Figure(1, (0.14, 0.51, 0.95, 0.97)),
    "chosen": Figure(1, (0.12, 0.16, 0.92, 0.84)),
    "notes": Figure(1, (0.03, 0.15, 0.93, 0.84)),
}
#: The stretches of `how_to_mark_a_stretch.py`.
STRETCHES: tuple[SpanRequest, ...] = (
    SpanRequest(name="Up Loughrigg Fell", kind="climb", from_km=2.2, to_km=4.2),
    SpanRequest(name="Rydal Water", kind="shore", intent="good", from_km=5.4, to_km=6.9),
)
#: The places and the road of `how_to_places_and_roads.py`.
PLACES = Annotations(places=("Clappersgate", "Waterhead"), roads=("A593",))
#: The summits `how_to_choose_names.py` chooses, nearest first.
SUMMITS = ("Todd Crag", "Loughrigg Fell", "Fox How", "Lanty Scar")
#: The notes of `how_to_journal_notes.py`.
NOTES: tuple[JournalNote, ...] = (
    JournalNote(text="Lunch with a view", lat=54.442324, lng=-3.015681),
    JournalNote(text="Feet in the Rothay", lat=54.445164, lng=-2.978826),
)
#: The stretch the `"intents"` figure marks in every cell, in kilometres: the shore of Rydal Water.
SHORE_KM = (5.4, 6.9)
#: What the `"wrap"` figure charges for each line a name is broken over after its first.
WRAP_COST = 60.0
#: The figure's width in pixels, the margin round it, and the room between two columns.
GRID_W, PAD, GAP = 720, 12, 12
#: The room above each row of labelled cells.
LABEL_H = 40
#: The seed of the paper's noise and of the dither the file is written with.
SEED = 7


def _intent(intent: Literal["note", "good", "warning", "celebration"]) -> Cell:
    """Return the cell that marks the Rydal Water shore in one intent's ink."""
    start, end = SHORE_KM
    span = SpanRequest(name="Rydal Water", intent=intent, from_km=start, to_km=end)
    return Cell(intent, Annotations(spans=(span,)))


def _summits(candidates: list[dict[str, Any]]) -> Annotations:
    """Return the annotations that ask for `SUMMITS`, each at its candidate's own point."""
    points = {candidate["name"]: candidate for candidate in candidates}
    return Annotations(
        landmarks=tuple(
            Landmark(name=name, lat=points[name]["lat"], lng=points[name]["lng"])
            for name in SUMMITS
            if name in points
        )
    )


def _cells(figure: str, candidates: list[dict[str, Any]]) -> tuple[Cell, ...]:
    """Return a figure's cells in reading order, given the map's landmark candidates."""
    places = tomllib.loads((EXAMPLES / "places.toml").read_text())
    y_fenni = Annotations.model_validate(places["y-fenni"])
    default = PlacementStyle().wrap_cost
    return {
        "stretch": (Cell("", Annotations(spans=STRETCHES)),),
        "intents": (
            _intent("note"),
            _intent("good"),
            _intent("warning"),
            _intent("celebration"),
        ),
        "wrap": (
            Cell(f"wrap_cost {default:g}", y_fenni),
            Cell(f"wrap_cost {WRAP_COST:g}", y_fenni, WRAP_COST),
        ),
        "places": (Cell("the map's own names"), Cell("two places and the A593", PLACES)),
        "chosen": (
            Cell("the map's own landmarks"),
            Cell("the nearest summits", _summits(candidates)),
        ),
        "notes": (Cell("", Annotations(notes=NOTES)),),
    }[figure]


def _crop(route_map: Image.Image, window: Window) -> Image.Image:
    """Return the part of a map a window names."""
    width, height = route_map.size
    left, top, right, bottom = window
    return route_map.convert("RGB").crop(
        (round(left * width), round(top * height), round(right * width), round(bottom * height))
    )


def _grid(labels: list[str], pictures: list[Image.Image], cols: int) -> np.ndarray:
    """Lay the pictures on paper in rows, each with its label over it."""
    room = LABEL_H if any(labels) else PAD
    cell_w = (GRID_W - 2 * PAD - GAP * (cols - 1)) // cols
    cell_h = round(pictures[0].height * cell_w / pictures[0].width)
    boxes = [
        (PAD + i % cols * (cell_w + GAP), room + i // cols * (cell_h + room), cell_w, cell_h)
        for i in range(len(pictures))
    ]
    height = boxes[-1][1] + cell_h + PAD
    grid = grid_paper(Sheet(w=GRID_W, h=height, gran_px=6.0, seed=SEED))
    for (x, y, w, h), picture in zip(boxes, pictures, strict=True):
        resized = picture.resize((w, h), Image.Resampling.LANCZOS)
        grid[y : y + h, x : x + w] = np.asarray(resized, np.float32) / 255
    if not any(labels):
        return grid
    names = [
        Setting(
            label,
            LABELS.px,
            anchor=(x + w / 2, y - LABELS.col_dy),
            align="middle",
            backing_wash=False,
        )
        for label, (x, y, w, _) in zip(labels, boxes, strict=True)
    ]
    return label_grid(grid, [boxes], ("",) * len(boxes), ("",), LABELS, extra=names)


def main(
    out_dir: Path,
    *,
    track: Path,
    cache_dir: Path,
    features: OverpassFeatures,
    elevation: OpenTopoData,
    figure: str = "stretch",
) -> Path:
    """Paint one map, letter it once for each cell of a figure, and save the windows on it.

    Args:
        out_dir: Where the picture is written; created when missing.
        track: The GPX file of the route.
        cache_dir: The fetch cache: provider payloads, and the plates painted from them.
        features: The map feature and land cover provider.
        elevation: The elevation provider.
        figure: The picture, a key of `FIGURES`.

    Returns:
        The path of the saved picture, `out_dir / "names-<figure>.png"`.

    Raises:
        ValueError: When `figure` is not a key of `FIGURES`.
    """
    if figure not in FIGURES:
        raise ValueError(f"no such figure {figure!r}; the figures are {', '.join(FIGURES)}")
    chosen = FIGURES[figure]
    style = Style.from_theme(chosen.theme, relative_to=EXAMPLES)
    gps_track, cache = Track.from_gpx(track), Cache(cache_dir)
    basemap = fetch(gps_track, cache, features, elevation, style)
    plates = paint(basemap, style, cache.plates_dir(basemap.key))
    cells = _cells(figure, candidate_export(gps_track, cache, basemap.key)["candidates"])
    windows = []
    for cell in cells:
        priced = style
        if cell.wrap_cost is not None:
            placement = PlacementStyle(wrap_cost=cell.wrap_cost)
            priced = style.with_fields(lettering={"placement": placement})
        lettering = letter(plates, basemap, cell.annotations, priced)
        logger.info("%s: %s", cell.label or figure, [label.name for label in lettering.labels])
        route_map = compose(plates, lettering, basemap, priced, attribution=False)
        windows.append(_crop(route_map, chosen.window))

    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"names-{figure}.png"
    save_image(_grid([cell.label for cell in cells], windows, chosen.cols), path, seed=SEED)
    logger.info("wrote %s", path)
    return path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Letter one map several ways, close up.")
    parser.add_argument("track", type=Path, help="the GPX file of the route")
    parser.add_argument("cache_dir", type=Path, help="the fetch cache directory")
    parser.add_argument("out_dir", type=Path, help="where the picture is written")
    parser.add_argument(
        "contact", help="how the public servers' operators can reach you, such as a project URL"
    )
    parser.add_argument("--figure", choices=tuple(FIGURES), default="stretch", help="the picture")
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
