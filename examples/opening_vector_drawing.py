"""The Vector drawing page's opening program: a two-path SVG, its fill washed and its stroke inked.

Run it with `uv run python examples/opening_vector_drawing.py out/`; it writes
`out/opening-vector-drawing.png`.
"""

import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from pyntpot.ink import (
    Canvas,
    PaperStyle,
    Sheet,
    brush_from_id,
    composite,
    ink_density,
    paper_plate,
    rgb,
    save_image,
    stamp,
    wash,
)

#: The picture's width and height in pixels, and the seed of the paper and the pen.
W, H, SEED = 360, 240, 5
#: The drawing: a fell as a filled path and a wall as a stroked one, in straight lines only.
DRAWING = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 360 240">
  <path fill="#4f7d36" d="M 30 190 L 110 90 L 170 130 L 240 60 L 330 190 Z"/>
  <path stroke="#3a2c20" d="M 40 205 L 120 198 L 220 208 L 320 200"/>
</svg>"""


def main(out_dir: Path) -> Path:
    """Wash the drawing's fill, ink its stroke and return the picture's path."""
    sheet = Sheet(w=W, h=H, gran_px=8.0, seed=SEED)
    out = paper_plate(sheet, Canvas.pixels(w=W, h=H), PaperStyle())

    for path in ET.fromstring(DRAWING).iter("{http://www.w3.org/2000/svg}path"):
        numbers = [float(word) for word in path.attrib["d"].split() if word not in "MLZ"]
        points = np.array(numbers).reshape(-1, 2)
        if "fill" in path.attrib:
            # A filled path is a mask, and `wash` turns a mask into pigment.
            mask = Image.new("L", (W, H), 0)
            ImageDraw.Draw(mask).polygon([(x, y) for x, y in points], fill=255)
            density = wash(np.asarray(mask, np.float32) / 255, sheet, body=0.6, pool=0.3)
            out = composite([(density, rgb(path.attrib["fill"]))], out, PaperStyle())
        else:
            # A stroked path is a list of points, and `stamp` runs the pen along it.
            pen, _ = brush_from_id("MAJ6-e", 3.0)
            acc = np.zeros((H, W), np.float32)
            stamp(acc, points, pen, np.random.default_rng(SEED))
            ink = (ink_density(acc, pen, sheet), rgb(path.attrib["stroke"]))
            out = composite([ink], out, PaperStyle())

    target = out_dir / "opening-vector-drawing.png"
    save_image(out, target, seed=SEED)
    return target


if __name__ == "__main__":
    main(Path(sys.argv[1]))
