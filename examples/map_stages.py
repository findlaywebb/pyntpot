"""One route map taken apart: the card as each stage is added, and the plates it is made of.

Two figures, picked by `figure`, each a grid of four labelled cells of the default theme's map.

- `"stages"`, the default, builds the card up: the bare paper; the washes with the rivers and
  roads, which `paint` lays on one plate; the route; then the names and the credit, which make
  the finished map.
- `"plates"` shows each plate alone, as the files in `cache/plates/<key>/` hold it: `paper.webp`,
  `wash.webp`, `pen.webp` and the nib plate `labels-centreline.webp`. The pen and nib plates are
  transparent, so each is laid on a flat tint; the pen plate's white is shown as dark ink.

Run it with a track, a cache directory, an output directory and a contact::

    uv run python examples/map_stages.py route.gpx cache/ out/ https://example.org/your-project

It does not change a plate or write one, beyond what `paint` and `letter` leave in the cache. It
writes `out_dir / "map-stages.png"` or `out_dir / "map-plates.png"`.

Public names it uses: from `pyntpot.maps`, `Cache`, `Lettering`, `OpenTopoData`,
`OverpassFeatures`, `Style`, `Track`, `compose`, `fetch`, `letter` and `paint`; from
`pyntpot.ink`, `Sheet` and `save_image`; from `pyntpot.letters`, `Setting` and `label_grid`;
`LABELS` and `grid_paper` from the sibling `labelled_grid.py`. It introduces none.
"""

import argparse
import logging
from pathlib import Path

import numpy as np
from labelled_grid import LABELS, grid_paper
from PIL import Image, ImageChops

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
    letter,
    paint,
)

logger = logging.getLogger(__name__)

#: The figures, each with the names of its four cells.
FIGURES: dict[str, tuple[str, str, str, str]] = {
    "stages": ("paper", "washes, rivers and roads", "the route", "names and credit"),
    "plates": ("paper.webp", "wash.webp", "pen.webp", "labels-centreline.webp"),
}
#: The display width the map is painted at, in pixels.
DISPLAY_PX = 600
#: The figure's width in pixels, the margin round it and between its columns, and the room over
#: each row of cells for their names.
GRID_W, PAD, NAME_H = 720, 12, 40
#: The tint a transparent plate is laid on, and the ink the white pen plate is shown in.
TINT, INK = (222, 211, 186), (58, 42, 32)
#: The seed of the paper's noise and of the dither the file is written with.
SEED = 7


def _plate(path: Path) -> Image.Image:
    """Read a plate whole and close its file."""
    with Image.open(path) as opened:
        return opened.copy()


def _on_tint(plate: Image.Image, ink: tuple[int, int, int] | None = None) -> Image.Image:
    """Lay a transparent plate over `TINT`, in its own colours or all in `ink`."""
    rgba = plate.convert("RGBA")
    ground = Image.new("RGB", rgba.size, TINT)
    colour = rgba.convert("RGB") if ink is None else Image.new("RGB", rgba.size, ink)
    ground.paste(colour, mask=rgba.getchannel("A"))
    return ground


def main(
    out_dir: Path,
    *,
    track: Path,
    cache_dir: Path,
    features: OverpassFeatures,
    elevation: OpenTopoData,
    figure: str = "stages",
) -> Path:
    """Paint the map, take it apart, and save one figure of the parts.

    Args:
        out_dir: Where the picture is written; created when missing.
        track: The GPX file of the route.
        cache_dir: The fetch cache: provider payloads, and the plates painted from them.
        features: The map feature and land cover provider.
        elevation: The elevation provider.
        figure: The picture, a key of `FIGURES`.

    Returns:
        The path of the saved picture, `out_dir / "map-<figure>.png"`.

    Raises:
        ValueError: When `figure` is not a key of `FIGURES`.
    """
    if figure not in FIGURES:
        raise ValueError(f"no such figure {figure!r}; the figures are {', '.join(FIGURES)}")
    style = Style.default().with_fields(card={"display_px": DISPLAY_PX})
    cache = Cache(cache_dir)
    basemap = fetch(Track.from_gpx(track), cache, features, elevation, style)
    plates_dir = cache.plates_dir(basemap.key)
    plates = paint(basemap, style, plates_dir)
    lettering = letter(plates, basemap, None, style)
    files = [_plate(plates_dir / name) for name in FIGURES["plates"]]
    paper, wash = (plate.convert("RGB") for plate in files[:2])
    if figure == "plates":
        cells = [paper, wash, _on_tint(files[2], INK), _on_tint(files[3])]
    else:
        wash = wash.resize(paper.size, Image.Resampling.LANCZOS)
        bare = compose(plates, Lettering((), (), None), basemap, style, attribution=False)
        whole = compose(plates, lettering, basemap, style)
        cells = [paper, ImageChops.multiply(paper, wash), bare, whole]

    cell_w = (GRID_W - 3 * PAD) // 2
    cell_h = round(paper.height * cell_w / paper.width)
    boxes = [
        (PAD + i % 2 * (cell_w + PAD), NAME_H + i // 2 * (cell_h + NAME_H), cell_w, cell_h)
        for i in range(len(cells))
    ]
    height = boxes[-1][1] + cell_h + PAD
    grid = grid_paper(Sheet(w=GRID_W, h=height, gran_px=6.0, seed=SEED))
    for (x, y, w, h), cell in zip(boxes, cells, strict=True):
        resized = cell.convert("RGB").resize((w, h), Image.Resampling.LANCZOS)
        grid[y : y + h, x : x + w] = np.asarray(resized, np.float32) / 255
    names = [
        Setting(
            name,
            LABELS.px,
            anchor=(x + w / 2, y - LABELS.col_dy),
            align="middle",
            backing_wash=False,
        )
        for name, (x, y, w, _) in zip(FIGURES[figure], boxes, strict=True)
    ]
    lettered = label_grid(grid, [boxes], ("",) * len(boxes), ("",), LABELS, extra=names)
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"map-{figure}.png"
    save_image(lettered, path, seed=SEED)
    logger.info("wrote %s", path)
    return path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Paint a map's stages or its plates.")
    parser.add_argument("track", type=Path, help="the GPX file of the route")
    parser.add_argument("cache_dir", type=Path, help="the fetch cache directory")
    parser.add_argument("out_dir", type=Path, help="where the picture is written")
    parser.add_argument(
        "contact", help="how the public servers' operators can reach you, such as a project URL"
    )
    parser.add_argument("--figure", choices=tuple(FIGURES), default="stages", help="the picture")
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
