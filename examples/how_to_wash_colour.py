"""Change a wash colour in your own painting: three discs, each laid in a pigment named another way.

A wash is a density, how much pigment lies at each pixel, and `composite` lays a density in a
colour. The colour is the second member of a layer. `layer` makes it from `pigment`, the one
lookup, which takes a pigment's key (`"sap_green"`), a `#rrggbb` of your own, or a `Pigment` such
as the one `PIGMENT_REGISTRY.nearest` finds for any colour. A pigment that knows its
transparency passes it on as a third member, which Kubelka-Munk glazing reads.

Run it with `uv run python examples/how_to_wash_colour.py out/`; it writes `out/wash_colours.png`.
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


def layer(density: np.ndarray, ref: str | Pigment) -> PigmentLayer:
    """Return a density laid in the pigment `ref` names: a key, a `#rrggbb` or a `Pigment`."""
    chosen = pigment(ref)
    if chosen.transparency is None:
        return density, chosen.colour.rgb
    return density, chosen.colour.rgb, chosen.transparency


def main(out_dir: Path) -> Path:
    """Lay three discs in three pigments over the paper, write them and return the image's path.

    Args:
        out_dir: The directory the finished image is written into; created when missing.

    Returns:
        The path of the finished image, `wash_colours.png`.
    """
    out_dir.mkdir(parents=True, exist_ok=True)
    sheet = Sheet(w=W, h=H, gran_px=GRAN_PX, seed=SEED)
    paper = paper_plate(sheet, Canvas.pixels(w=W, h=H), PaperStyle())
    yy, xx = np.mgrid[0:H, 0:W]
    layers: list[PigmentLayer] = []
    for (cx, cy), ref in zip(CENTRES, REFS, strict=True):
        disc = (((xx - cx) ** 2 + (yy - cy) ** 2) <= RADIUS**2).astype(np.float32)
        layers.append(layer(wash(disc, sheet, body=0.6, pool=0.3), ref))
    out = composite(layers, paper, PaperStyle())
    path = out_dir / f"{STEM}.png"
    save_image(out, path, seed=SEED)
    logger.info("wrote %s", path)
    return path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Lay one wash in three pigments.")
    parser.add_argument("out_dir", type=Path, help="where wash_colours.png is written")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO)
    main(args.out_dir)
