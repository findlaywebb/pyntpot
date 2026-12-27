"""How-to: a drawing redrawn by hand and painted a part at a time, by a recipe in a file.

Two drawings are here with their recipes, in `examples/drawings/`: a small tortoiseshell, whose left side is
its right side turned over, and a dog rose. Each SVG has a `class` on every kind of part, and each
TOML file says how a class is drawn and coloured. The script is short because all that is particular to
a picture is in its recipe.

Public names it uses, all from `pyntpot.ink`: `read_svg`, `read_recipe`, `paint_by_recipe` and
`save_image`.

It writes one file into the directory it is given, named for the drawing: `tortoiseshell.png` or
`dog-rose.png`. With `--proof` the picture is a third of the size and takes a fraction of the time.
The seed is fixed.

Run it with:

    uv run python examples/how_to_drawing_recipe.py out/ --figure dog-rose --proof
"""

import argparse
import logging
from pathlib import Path

from pyntpot.ink import paint_by_recipe, read_recipe, read_svg, save_image

logger = logging.getLogger(__name__)

DRAWINGS = Path(__file__).parent / "drawings"
#: Each drawing, with the width and the height of its picture in full-size pixels.
SIZES = {"tortoiseshell": (960, 720), "dog-rose": (768, 960)}
MARGIN = 40
#: How far a curve may stand off the straight pieces it is read as, in the same.
TOLERANCE = 0.1
SEED = 3
#: A proof is this much of the full size, which divides every side above.
PROOF = 1 / 3


def main(out_dir: Path, figure: str = "tortoiseshell", *, scale: float = 1.0) -> Path:
    """Paint one of the two drawings, write it into `out_dir` and return its path.

    Args:
        out_dir: The directory the image is written into.
        figure: Which drawing: `tortoiseshell` or `dog-rose`.
        scale: How large the picture is, 1 being full size.

    Returns:
        The path of the finished image.

    Raises:
        ValueError: When `figure` is not one of `SIZES`.
    """
    if figure not in SIZES:
        raise ValueError(f"no such figure {figure!r}; the figures are {', '.join(SIZES)}")
    out_dir.mkdir(parents=True, exist_ok=True)
    w, h = (round(side * scale) for side in SIZES[figure])
    drawing = DRAWINGS / f"{figure}.svg"
    shapes = read_svg(drawing, w=w, h=h, margin=MARGIN * scale, tolerance=TOLERANCE * scale)
    recipe = read_recipe(DRAWINGS / f"{figure}.toml")
    out = paint_by_recipe(shapes, recipe, w=w, h=h, seed=SEED, scale=scale)
    path = out_dir / f"{figure}.png"
    save_image(out, path, seed=SEED)
    logger.info("wrote %s", path)
    return path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Paint a drawing by its recipe and write a PNG.")
    parser.add_argument("out_dir", type=Path, help="the directory to write the image into")
    parser.add_argument("--figure", choices=SIZES, default="tortoiseshell", help="which drawing")
    parser.add_argument("--proof", action="store_true", help="paint it at a third of the size")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO)
    main(args.out_dir, args.figure, scale=PROOF if args.proof else 1.0)
