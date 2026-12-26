# Vector drawing: a small drawing, its filled shapes washed and its strokes inked

You hand the engine a drawing that is not yours: a small SVG of a fell, a tarn, a
dry-stone wall and two trees. This page shows the file, then the drawing flat, then each
step the script takes towards a painting. You see what each step adds and what it
changes.

The engine paints masks and point lists. This script reads one file by hand, with the
standard library, so that you see how a drawing becomes them. To paint a drawing of your
own, let `read_svg` do the reading: [Paint an SVG drawing](../../how-to/paint-an-svg-drawing.md)
shows how.

![A pale ochre sun, a blue-grey far fell and a green main fell with a dark pen line along its top. Two green banks lie in front. A tarn sits on the main fell, with a blue beck running down from it and a mottled brown track beside the beck. A dry-stone wall crosses the left bank. Two round dark green trees and two birds complete the scene.](../../images/painting-with-python/svg-drawing.webp)

*Painted by `examples/svg_drawing.py`, seed 5.*

Run the script:

```bash
uv run python examples/svg_drawing.py out/ --figure washes
```

It reads [`examples/drawings/fell.svg`](https://github.com/findlaywebb/pyntpot/blob/main/examples/drawings/fell.svg), a drawing
made for this repository and released under its MIT licence. `--figure` picks the picture:
`flat`, `washes`, `ink` or `painting` (the default). Each run writes one image into
`out/`. It is `svg_drawing-<figure>.png`, or `svg-drawing.png` for the painting.

## Start with a short program

This program paints the page's idea and nothing else. It holds a drawing of two paths, washes the filled one and inks the stroked one. Copy it into a file of
your own, or run `uv run python examples/opening_vector_drawing.py out/`. It writes
`out/opening-vector-drawing.png`.

<!-- from examples/opening_vector_drawing.py -->
```python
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
```

![Two joined green peaks washed on cream paper, with one dark pen line running level below their foot.](../../images/painting-with-python/opening-vector-drawing.webp)

*Painted by `examples/opening_vector_drawing.py`.*

The rest of this page works through `examples/svg_drawing.py`, which reads a larger drawing from a file, curves included.

## The raw SVG

Open [`examples/drawings/fell.svg`](https://github.com/findlaywebb/pyntpot/blob/main/examples/drawings/fell.svg)
alongside this page; it is short. The drawing is a handful of `<path>` elements, listed
back to front. The filled shapes come first, each with a `fill` colour and a `d`
attribute of path data. The strokes follow, each with a `stroke` colour, a `stroke-width`
and a `class` that names a pen: the skyline along the top of the main fell, the wall as a
base line with a row of stones on it, then the track, the beck, the two trunks and the
birds.

## What the script reads

The script reads only four commands, all absolute:

| Command | Meaning | Numbers |
| --- | --- | --- |
| `M` | start a new subpath | x y |
| `L` | a straight line | x y |
| `C` | a cubic Bezier curve | x1 y1 x2 y2 x y |
| `Z` | close the subpath | none |

A curve is flattened into `CURVE_SEGMENTS` (twelve) straight segments, so every shape is
a list of points. Any other command, a lowercase one included, raises `ValueError`. This
is deliberate. A drawing outside the subset fails at once instead of painting half of
itself. The file is written by hand with this subset in mind.

The drawing's `viewBox` is 600 by 400. The script scales it to fill 88 per cent of the
paper's width and centres it, so the picture keeps a margin of bare paper. That is the
only transform. The file has no `transform` attributes, and the script ignores any it
meets.

## The drawing flat

![The drawing in flat colour on white: a pale ochre sun, a blue-grey fell behind a green fell, a pale blue tarn, two green banks, a wall of small stones, a brown track, a blue beck, two round trees and two birds, all with hard clean edges.](../../images/painting-with-python/svg-flat.webp)

*Painted by `examples/svg_drawing.py`, figure flat.*

This is what a browser shows. Pillow fills each shape in its own `fill` colour and draws
each stroke in its own `stroke` colour, on white. Every edge is hard, every colour is
uniform and the near fell sits cleanly over the far one. Nothing here is pyntpot yet. It
is the drawing you are about to paint.

## Fills become washes

![The same drawing as washes on warm paper: the sun, the far fell, the main fell, the banks and the tarn are soft-edged washes of pigment, with two round trees in darker green. There are no lines.](../../images/painting-with-python/svg-washes.webp)

*Painted by `examples/svg_drawing.py`, figure washes.*

A filled path is a mask. The script draws its points with Pillow's `ImageDraw.polygon`
onto a greyscale image and hands that array to `wash`, as
[Lay a wash](../paint-a-watercolour/lay-a-wash.md) handed it a disc. The
`fill` colour picks the pigment. The script takes the nearest colour in `PIGMENTS` and
`PAINTERS_PIGMENTS`, so `#bfd2cd` is `wetland`, `#9ec4de` is `water` and `#4f7d36` is
`sap_green`.

This adds paper, soft edges that pool a little pigment, and grain in the body of each
wash. It also changes how shapes overlap. A shape is washed around the shapes in front of
it, so the paper is left bare under the tarn, and the far fell does not show through the
near one. The washes are glazed with Kubelka-Munk, so where two do overlap, at the wet
edges, they keep their hue. The two trees are the darkest washes.

## Strokes become ink

![The same drawing as pen lines alone on warm paper: a dark skyline along the top of the main fell, a wall of small stones, a mottled orange-brown track, a blue beck, two short tree trunks and two birds. There are no washes.](../../images/painting-with-python/svg-ink.webp)

*Painted by `examples/svg_drawing.py`, figure ink.*

A stroked path is a list of points, which is what `stamp` lays a brush along. The path's
`class` names the pen. `pen` is a fine nib for the skyline, the wall, the trunks and the
birds. `track` is a mottled one for a footpath. `beck` is a wet blue one for the stream.
The `stroke-width` sets the brush's width. `ink_density` turns what the stamps laid into
ink. The `stroke` colour picks its pigment from the same two tables, so `#3a3a46` is
`indigo`, a dark blue-black.

This adds lines with soft edges and a track whose ink gathers in dark flecks. A stroke is a stamp of a brush, not a stripe of constant width, so the lines are
not as clean as the flat ones.

## The painting

![A pale ochre sun, a blue-grey far fell and a green main fell with a dark pen line along its top. Two green banks lie in front. A tarn sits on the main fell, with a blue beck running down from it and a mottled brown track beside the beck. A dry-stone wall crosses the left bank. Two round dark green trees and two birds complete the scene.](../../images/painting-with-python/svg-drawing.webp)

*Painted by `examples/svg_drawing.py`, seed 5.*

`composite` lays the washes first and the inks over them, in the order the file lists
them. That is the whole script: the washes figure and the ink figure on one sheet of
paper. The lines sit on the pigment.

## Try it

- Add a path to `fell.svg`: a second wall, or a sheep as a short `C` curve with a fill.
- Change a `fill` to `#dcd6c6` and the shape takes `rock`.
- Change the oak's `fill` to `#2b3d8f` and it takes `ultramarine`, which makes a blue tree.
- Give a stroke a new `class` and add a pen to `PENS`.

## Where next

- [Paint an SVG drawing](../../how-to/paint-an-svg-drawing.md) paints a file of your own,
  with every path command, the basic shapes and transforms.
- [Paint your own shapes](../../how-to/paint-your-own-shapes.md) turns shapes of your own
  into washes and ink.
- [Pigments](../../reference/pigments.md) lists the keys of `PIGMENTS`, one of the two tables a
  `fill` colour is matched against.

Next: [Cased strokes](cased-strokes.md), one stroke cased, lit and shadowed with the primitives.
