"""The package's sample drawing painted twice from one file: plainly, and by a recipe. 1,200 by 400 pixels.

Left is `paint_drawing`, a vector filled in. Right is the same shapes with the pen, the colour and the two trees each
allowed to stray in its own way.
"""

import argparse
from pathlib import Path

import numpy as np

from pyntpot.ink import (
    Handling,
    Looseness,
    Recipe,
    Shape,
    Variation,
    paint_by_recipe,
    paint_drawing,
    placed,
    read_svg,
    save_image,
)

DRAWING = Path(__file__).resolve().parents[4] / "examples/drawings/fell.svg"
W, H, SEED = 600, 400, 6
#: At 600 pixels the drawing is under half the width the reference table is for, so its lengths are halved.
PEN = Looseness(sway_px=1.0, sway_cell_px=45, tremor_px=0.3, pull_px=80, ends_px=3, again=0.15)
COLOUR = Looseness(sway_px=1.6, sway_cell_px=30, corner_px=5, shift_px=0.8)

RECIPE = Recipe(
    parts={
        "*": Handling(
            loose_line=PEN,
            loose_colour=COLOUR,
            brush="pointed",
            body=(0.75, 0.3),
            toward_deg=90,
            gap_px=1.0,
        ),
        "#far-fell": Handling(pigment="paynes_grey", body=(0.34, 0.1), pool=0.2),
        "#main-fell": Handling(
            pigment={"sap_green": (0.5, 0.18), "raw_sienna": (0.1, 0.4)}, toward_deg=110
        ),
        "#left-rise": Handling(
            fill="hatch",
            pigment="sap_green",
            body=(0.75, 0.2),
            spacing_px=(2.6, 8),
            length_px=26,
            follow="#wall",
        ),
        "#sun": Handling(pigment="yellow_ochre", body=0.4, gap_px=0.0),
        "#skyline": Handling(width=1.3),
        "#wall-stones": Handling(width=1.4, brush="pencil"),
        ".beck": Handling(brush="STR1-a", width=1.6),
        ".tree": Handling(
            fill="stipple",
            pigment="sap_green",
            body=(0.95, 0.45),
            toward_deg=130,
            spacing_px=(2.4, 7),
            outline_px=0.9,
            vary=Variation(turn_deg=20, stretch=0.12, form=0.05, scale=0.1),
        ),
    },
    warp_px=2.5,
    warp_cell_px=160,
)


def with_trees(shapes: list[Shape]) -> list[Shape]:
    """The drawing with its one round crown planted five times more, each a thing that `vary` changes alone."""
    crown = [shape for shape in shapes if shape.name == "oak-crown"]
    spots = [
        (0.62, (420, 316)),
        (0.8, (446, 318)),
        (0.55, (474, 312)),
        (0.7, (532, 306)),
        (0.5, (552, 303)),
    ]
    rest = [shape for shape in shapes if "crown" not in shape.name]
    grown = [tree for size, to in [(1.0, (128, 242)), *spots]
             for tree in placed(crown, to=to, about=(128, 242), scale=size, group="tree")]  # fmt: skip
    return [*rest, *grown]


def main(out_dir: Path) -> Path:
    """Paint both, side by side."""
    shapes = read_svg(DRAWING, w=W, h=H, margin=8)
    plain = paint_drawing(shapes, w=W, h=H, seed=SEED)
    drawn = paint_by_recipe(with_trees(shapes), RECIPE, w=W, h=H, seed=SEED)
    path = out_dir / "fell-by-recipe.png"
    save_image(np.clip(np.hstack([plain, drawn]), 0, 1), path)
    return path


if __name__ == "__main__":
    ask = argparse.ArgumentParser()
    ask.add_argument("out_dir", type=Path)
    main(ask.parse_args().out_dir)
