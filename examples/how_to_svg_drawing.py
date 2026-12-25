"""How-to: paint a drawing from an SVG file, its fills as washes and its strokes as ink.

`read_svg` reads the file and fits it to the canvas: each `Shape` it returns has its
outline as points in canvas pixels, its fill and stroke colours and the names in its
`class`. A filled shape's `mask` is laid as a wash in the nearest pigment, painted around
the shapes in front of it so that a far one does not show through. A stroked shape's
`lines` are stamped with the brush its `class` names in `BRUSHES`.

Public names it uses: from `pyntpot.ink`, `read_svg`, `Shape`, `PIGMENT_REGISTRY` and its
`nearest`, `Sheet`, `Canvas`, `PaperStyle`, `PigmentLayer`, `brush_from_id`, `composite`,
`ink_density`, `paper_plate`, `save_image`, `stamp` and `wash`.

It writes one file into the directory it is given, `drawing.png`. Every seed is fixed.

Run it with the drawing in `examples/drawings/`, or name your own:

    uv run python examples/how_to_svg_drawing.py out/ --drawing tarn.svg
"""

import argparse
import logging
from pathlib import Path

import numpy as np

from pyntpot.ink import (
    PIGMENT_REGISTRY,
    Canvas,
    PaperStyle,
    PigmentLayer,
    Shape,
    Sheet,
    brush_from_id,
    composite,
    ink_density,
    paper_plate,
    read_svg,
    save_image,
    stamp,
    wash,
)

logger = logging.getLogger(__name__)

#: The picture's width and height, and the bare paper kept round the drawing, in pixels.
W, H, MARGIN = 720, 480, 40
SEED = 5
#: The drawing painted when none is named.
DRAWING = Path(__file__).parent / "drawings" / "fell.svg"
#: The brush each `class` in the drawing names, and the one for a stroke with no such class.
BRUSHES = {"track": "TRK4-d", "beck": "RIV1-a"}
PEN = "MAJ6-e"


def layer(density: np.ndarray, colour: str) -> PigmentLayer:
    """Return a density in the pigment nearest to one of the drawing's colours."""
    pigment = PIGMENT_REGISTRY.nearest(colour)
    if pigment.transparency is None:
        return density, pigment.colour.rgb
    return density, pigment.colour.rgb, pigment.transparency


def washes(shapes: list[Shape], sheet: Sheet) -> list[PigmentLayer]:
    """Return a wash for each filled shape, painted around the shapes in front of it."""
    layers: list[PigmentLayer] = []
    in_front = np.zeros((H, W), np.float32)
    for shape in reversed(shapes):
        if shape.fill is None:
            continue
        mask = shape.mask(w=W, h=H)
        density = wash(np.clip(mask - in_front, 0, 1), sheet, body=0.85, pool=0.35)
        layers.append(layer(density, shape.fill))
        in_front = np.maximum(in_front, mask)
    return layers[::-1]


def inks(shapes: list[Shape], sheet: Sheet) -> list[PigmentLayer]:
    """Return an ink layer for each stroked shape, in the brush its class names."""
    layers: list[PigmentLayer] = []
    rng = np.random.default_rng(SEED)
    for shape in shapes:
        if shape.stroke is None:
            continue
        brush_id = next((BRUSHES[name] for name in shape.classes if name in BRUSHES), PEN)
        brush, _ = brush_from_id(brush_id, shape.stroke_width / 2)
        acc = np.zeros((H, W), np.float32)
        for line in shape.lines:
            stamp(acc, np.array(line), brush, rng)
        layers.append(layer(ink_density(acc, brush, sheet), shape.stroke))
    return layers


def main(out_dir: Path, drawing: Path = DRAWING) -> Path:
    """Paint a drawing, write it into `out_dir` and return its path.

    Args:
        out_dir: The directory the image is written into.
        drawing: The SVG file to paint.

    Returns:
        The path of the finished image, `drawing.png`.
    """
    out_dir.mkdir(parents=True, exist_ok=True)
    shapes = read_svg(drawing, w=W, h=H, margin=MARGIN)
    logger.info("read %d shapes from %s", len(shapes), drawing)
    sheet = Sheet(w=W, h=H, gran_px=6.0, seed=SEED)
    style = PaperStyle(km_glazing=True)
    paper = paper_plate(sheet, Canvas.pixels(w=W, h=H), style)
    out = composite([*washes(shapes, sheet), *inks(shapes, sheet)], paper, style)
    path = out_dir / "drawing.png"
    save_image(out, path, seed=SEED)
    logger.info("wrote %s", path)
    return path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Paint an SVG drawing and write a PNG.")
    parser.add_argument("out_dir", type=Path, help="the directory to write the image into")
    parser.add_argument("--drawing", type=Path, default=DRAWING, help="the SVG file to paint")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO)
    main(args.out_dir, args.drawing)
