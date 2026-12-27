"""The `pyntpot drawing` command: an SVG file painted, its fills as washes and its strokes as ink.

Key names: `add_drawing_arguments`, which gives the `drawing` parser its arguments;
`run_drawing`, which runs it.

It calls `pyntpot.ink.read_svg` and `pyntpot.ink.paint_drawing`, or `pyntpot.ink.paint_by_recipe` where
it is given a recipe, and saves the picture. The readers refuse what they cannot paint faithfully,
naming the file and the place in it; the command passes that on and paints nothing.

Invariants: `run_drawing` returns 0 when the picture was written; 1 when the file cannot be
read as a drawing or the recipe as one, or the picture cannot be written; 2 when an option's value is
refused.
"""

import argparse
from collections.abc import Callable
from pathlib import Path

from pyntpot.ink.drawing import paint_drawing
from pyntpot.ink.recipe_file import read_recipe
from pyntpot.ink.recipe_painting import paint_by_recipe
from pyntpot.ink.svg import read_svg
from pyntpot.maps.cli_support import (
    CommandError,
    add_output,
    pixels,
    reported,
    save_picture,
    seed,
)

#: The help text of the `drawing` command.
DRAWING_HELP = "paint an SVG drawing"
#: The picture's width and height, in pixels, when none is given.
WIDTH, HEIGHT = 720, 480
#: The bare paper kept round the drawing, as a share of the picture's shorter side.
MARGIN = 1 / 12


def add_drawing_arguments(drawing: argparse.ArgumentParser) -> None:
    """Give the `drawing` parser its file, its output and its options."""
    drawing.add_argument("drawing", type=Path, help="the SVG file to paint")
    add_output(drawing)
    for side, default in (("width", WIDTH), ("height", HEIGHT)):
        drawing.add_argument(
            f"--{side}",
            type=pixels,
            default=default,
            metavar="PX",
            help=f"the picture's {side} in pixels (default: {default})",
        )
    drawing.add_argument(
        "--brush",
        type=_class_brush,
        action="append",
        default=[],
        metavar="CLASS=ID",
        help="ink the strokes of a class with a brush id, as beck=RIV1-a; give it once a class",
    )
    drawing.add_argument(
        "--recipe",
        type=Path,
        metavar="FILE",
        help="paint each class as a TOML recipe says; it names the brushes, so it takes no --brush",
    )
    drawing.add_argument(
        "--seed",
        type=seed,
        default=0,
        metavar="N",
        help="another number is another painting of the same drawing (default: 0)",
    )
    drawing.set_defaults(run=run_drawing)


def run_drawing(args: argparse.Namespace) -> int:
    """Paint the drawing to `args.output` and return the exit status."""
    return reported("drawing", lambda: _paint(args))


def _class_brush(text: str) -> tuple[str, str]:
    """Read `--brush`: a class of the drawing, an equals sign and a brush id."""
    name, equals, brush_id = text.partition("=")
    if not (name and equals and brush_id):
        raise argparse.ArgumentTypeError(f"{text!r} is not CLASS=ID, such as beck=RIV1-a")
    return name, brush_id


def _paint(args: argparse.Namespace) -> None:
    """Read the drawing, paint it and save the picture."""
    w, h = args.width, args.height
    if args.recipe is not None and args.brush:
        raise CommandError(2, "a recipe names the brushes, so --recipe takes no --brush")
    shapes = _read(args.drawing, lambda path: read_svg(path, w=w, h=h, margin=MARGIN * min(w, h)))
    if args.recipe is not None:
        recipe = _read(args.recipe, read_recipe)
        image = paint_by_recipe(shapes, recipe, w=w, h=h, seed=args.seed)
    else:
        try:
            image = paint_drawing(shapes, w=w, h=h, brushes=dict(args.brush), seed=args.seed)
        except ValueError as exc:
            raise CommandError(2, str(exc)) from exc
    save_picture(image, args.output, dither=args.seed)


def _read[Read](path: Path, reader: Callable[[Path], Read]) -> Read:
    """What a file holds, or the command's error when it cannot be read as that."""
    try:
        return reader(path)
    except OSError as exc:
        raise CommandError(1, f"{path}: {exc.strerror}") from exc
    except ValueError as exc:
        raise CommandError(1, str(exc)) from exc
