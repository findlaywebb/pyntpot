"""Change a wash colour in your own painting: three discs, each laid in a pigment named another way.

A wash is a density, how much pigment lies at each pixel, and `composite` lays a density in a
colour. The colour is the second member of a layer. `layer` makes it from `pigment`, the one
lookup, which takes a pigment's key (`"sap_green"`), a `#rrggbb` of your own, or a `Pigment` such
as the one `PIGMENT_REGISTRY.nearest` finds for any colour. A pigment that knows its
transparency passes it on as a third member, which Kubelka-Munk glazing reads.

Run it with `uv run python examples/how_to_wash_colour.py out/`; it writes `out/wash_colours.png`.
`figure="named"` lays the same discs wider apart, each over what names it, with a flat chip of
`WANTED` beside the third to show how near the nearest is, and writes `out/wash_colours_named.png`.
It does not mix pigments (`examples/pigments.py`), and it does not change a map's colours, which
a theme sets.
"""

import argparse
import logging
from pathlib import Path

import numpy as np

from pyntpot.ink import (
    PIGMENT_REGISTRY,
    Canvas,
    PaperStyle,
    Pigment,
    PigmentLayer,
    Sheet,
    composite,
    paper_plate,
    pigment,
    save_image,
    wash,
)
from pyntpot.letters import LabelStyle, Setting, write_over

logger = logging.getLogger(__name__)

W, H = 480, 200
GRAN_PX = 8.0
SEED = 11
STEM = "wash_colours"
#: The centre of each disc, and the radius they share.
CENTRES: tuple[tuple[int, int], ...] = ((80, 100), (240, 100), (400, 100))
RADIUS = 60
#: What names each disc's pigment: a key, a colour of your own, and the pigment nearest a colour.
REFS = ("sap_green", "#b8215e", PIGMENT_REGISTRY.nearest("#c4572a"))

#: The pictures `main` paints.
FIGURES: tuple[str, ...] = ("plain", "named")
#: The colour the third disc's pigment is nearest to.
WANTED = "#c4572a"
#: The named picture's size, its discs' centres, and the baseline of the first line under them.
NAMED_W, NAMED_H, NAMED_CENTRES, NAME_Y = 720, 226, ((120, 82), (360, 82), (600, 82)), 180
#: What is lettered under each disc, a line to an entry.
NAMES: tuple[tuple[str, ...], ...] = (
    ("sap_green",),
    ("#b8215e",),
    ("raw_sienna,", f"nearest to {WANTED}"),
)
#: How the names are lettered, and where the chip of `WANTED` lies: left, top, width and height.
LABELS, CHIP = LabelStyle(px=20.0), (676, 60, 36, 44)


def layer(density: np.ndarray, ref: str | Pigment) -> PigmentLayer:
    """Return a density laid in the pigment `ref` names: a key, a `#rrggbb` or a `Pigment`."""
    chosen = pigment(ref)
    if chosen.transparency is None:
        return density, chosen.colour.rgb
    return density, chosen.colour.rgb, chosen.transparency


def _named(painted: np.ndarray) -> np.ndarray:
    """Return the discs with the chip of `WANTED` beside the last and every disc's name under it."""
    out = painted.copy()
    x, y, w, h = CHIP
    out[y : y + h, x : x + w] = pigment(WANTED).colour.rgb
    settings = [
        Setting(text, LABELS.px, anchor=(cx, NAME_Y + 26 * line), align="middle")
        for (cx, _), lines in zip(NAMED_CENTRES, NAMES, strict=True)
        for line, text in enumerate(lines)
    ]
    return write_over(out, settings, gran_px=GRAN_PX, seed=SEED)


def main(out_dir: Path, *, figure: str = "plain") -> Path:
    """Lay three discs in three pigments over the paper, write them and return the image's path.

    Args:
        out_dir: The directory the finished image is written into; created when missing.
        figure: `"plain"`, or `"named"` for the discs with their names under them.

    Returns:
        The path of the finished image, `wash_colours.png` or `wash_colours_named.png`.

    Raises:
        ValueError: When `figure` is not one of `FIGURES`.
    """
    if figure not in FIGURES:
        raise ValueError(f"no such figure {figure!r}; the figures are {', '.join(FIGURES)}")
    named = figure == "named"
    w, h, centres = (NAMED_W, NAMED_H, NAMED_CENTRES) if named else (W, H, CENTRES)
    out_dir.mkdir(parents=True, exist_ok=True)
    sheet = Sheet(w=w, h=h, gran_px=GRAN_PX, seed=SEED)
    paper = paper_plate(sheet, Canvas.pixels(w=w, h=h), PaperStyle())
    yy, xx = np.mgrid[0:h, 0:w]
    layers: list[PigmentLayer] = []
    for (cx, cy), ref in zip(centres, REFS, strict=True):
        disc = (((xx - cx) ** 2 + (yy - cy) ** 2) <= RADIUS**2).astype(np.float32)
        layers.append(layer(wash(disc, sheet, body=0.6, pool=0.3), ref))
    out = composite(layers, paper, PaperStyle())
    if named:
        out = _named(out)
    path = out_dir / (f"{STEM}_named.png" if named else f"{STEM}.png")
    save_image(out, path, seed=SEED)
    logger.info("wrote %s", path)
    return path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Lay one wash in three pigments.")
    parser.add_argument("out_dir", type=Path, help="where wash_colours.png is written")
    parser.add_argument("--figure", choices=FIGURES, default="plain", help="the picture")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO)
    main(args.out_dir, figure=args.figure)
