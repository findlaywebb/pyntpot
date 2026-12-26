"""How-to: paint a drawing from an SVG file, its fills as washes and its strokes as ink.

`read_svg` reads the file and fits it to the canvas: each `Shape` it returns has its
outline as points in canvas pixels, its fill and stroke colours and the names in its
`class`. `paint_drawing` lays each fill as a wash in the nearest pigment, painted around the
shapes in front of it so that a far one does not show through, and inks each stroke with the
brush its `class` names in `BRUSHES`. `pyntpot drawing` makes the same two calls.

Public names it uses: from `pyntpot.ink`, `read_svg`, `paint_drawing` and `save_image`.

It writes one file into the directory it is given, `drawing.png`. Every seed is fixed.

Run it with the drawing in `examples/drawings/`, or name your own:

    uv run python examples/how_to_svg_drawing.py out/ --drawing tarn.svg
"""

import argparse
import logging
from pathlib import Path

from pyntpot.ink import paint_drawing, read_svg, save_image

logger = logging.getLogger(__name__)

#: The picture's width and height, and the bare paper kept round the drawing, in pixels.
W, H, MARGIN = 720, 480, 40
SEED = 5
#: The drawing painted when none is named.
DRAWING = Path(__file__).parent / "drawings" / "fell.svg"
#: The brush each `class` in the drawing stands for. Any other stroke takes the default pen.
BRUSHES = {"track": "TRK4-d", "beck": "RIV1-a"}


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
    out = paint_drawing(shapes, w=W, h=H, brushes=BRUSHES, seed=SEED)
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
