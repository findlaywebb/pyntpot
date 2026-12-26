# Pictures: layered hill washes and a lettered Derwentwater

You paint a Lake District view in one script: five washes of hill receding into mist, a
lake with a faint reflection of them, a wooded island, and the name written by hand
beneath. Nothing here is a map. Every shape is a numpy mask, and `wash` turns each one
into pigment.

![Hills in blue-grey, grey-brown and green recede above a streaked blue lake that faintly mirrors them. A small wooded island sits on the water, with tree crowns along both shores, and "Derwentwater" is written below.](../../images/painting-with-python/derwentwater.webp)

*Painted by `examples/derwentwater.py`, seed 21.*

The picture reads "Derwentwater". Run the script:

```bash
uv run python examples/derwentwater.py out/
```

It writes `out/derwentwater.png` and the nib plate `out/derwentwater-plate.webp`. Every
seed is fixed, so you get the same picture each time. `--size` sets the width in pixels,
and the height is two thirds of it.

## Start with a short program

This program paints the page's idea and nothing else. It washes three hills far to near, each a numpy mask, and writes a name under them. Copy it into a file of
your own, or run `uv run python examples/opening_pictures.py out/`. It writes
`out/opening-pictures.png`.

<!-- from examples/opening_pictures.py -->
```python
"""The Pictures page's opening program: three hills washed far to near, and a name beneath.

Run it with `uv run python examples/opening_pictures.py out/`; it writes
`out/opening-pictures.png`.
"""

import sys
from pathlib import Path

import numpy as np

from pyntpot.ink import (
    PIGMENTS,
    Canvas,
    PaperStyle,
    PigmentLayer,
    Sheet,
    composite,
    paper_plate,
    rgb,
    save_image,
    wash,
)
from pyntpot.letters import FaceStyle, Hand, HandStyle, Setting, letter_over

#: The picture's width and height in pixels, the paper's grain in pixels, and the seed.
W, H, GRAN_PX, SEED = 420, 280, 8.0, 21
#: The hills, far to near: a pigment, the row of the ridge and how many crests it has.
HILLS: tuple[tuple[str, float, float], ...] = (
    ("wetland", 70.0, 1.5),
    ("rock", 105.0, 2.5),
    ("heath", 140.0, 4.0),
)
#: The row the hills stand on, and the bare margin at each side, in pixels.
SHORE, MARGIN = 200, 30


def main(out_dir: Path) -> Path:
    """Wash three hills, write "Derwentwater" under them and return the picture's path."""
    sheet = Sheet(w=W, h=H, gran_px=GRAN_PX, seed=SEED)
    paper = paper_plate(sheet, Canvas.pixels(w=W, h=H), PaperStyle())

    # Every hill is a mask: the ground under a ridge line, down to the shore.
    yy, xx = np.mgrid[0:H, 0:W]
    layers: list[PigmentLayer] = []
    for key, top, crests in HILLS:
        ridge = top + 18 * np.sin(crests * 2 * np.pi * xx / W + top)
        cover = ((yy >= ridge) & (yy < SHORE) & (xx > MARGIN) & (xx < W - MARGIN)).astype(
            np.float32
        )
        layers.append((wash(cover, sheet, body=0.5, pool=0.25), rgb(PIGMENTS[key])))
    painted = composite(layers, paper, PaperStyle())

    # The name is written by the hand and laid over the paint.
    hand = Hand(FaceStyle(), HandStyle())
    name = Setting("Derwentwater", 30.0, anchor=(W / 2, 248.0), align="middle")
    out = letter_over(painted, hand.write(name, hand.generator(SEED)), gran_px=GRAN_PX)

    path = out_dir / "opening-pictures.png"
    save_image(out, path, seed=SEED)
    return path


if __name__ == "__main__":
    main(Path(sys.argv[1]))
```

![Three bands of hill on cream paper, blue-grey, grey and brown, each lower and with more crests than the one behind it, with "Derwentwater" written beneath.](../../images/painting-with-python/opening-pictures.webp)

*Painted by `examples/opening_pictures.py`.*

The rest of this page works through `examples/derwentwater.py`, which adds the lake, its reflection, the island and the trees.

## Paint far to near

![One view four times. First three fells under a pale sky, blue-grey behind and brown in front. Then a green bank at the left and a rust one at the right. Then a streaked blue lake below them. Then dark green trees along the shore, a wooded island and the name Derwentwater.](../../images/painting-with-python/derwentwater-stages.webp)

*Painted by `examples/derwentwater.py`, seed 21, `figure="stages"`. The names are three fells, two banks, the lake, and trees and the name.*

The stages above follow the sections of this page, but for the pale sky, which is in all four.
A ridge is a line, not a shape. The script draws each one from a few seeded sines for the
broad fells, plus some fast, small ones for the crags. The mask is the ground below the
line, down to the shore:

<!-- from examples/derwentwater.py -->
```python
        cover = ((yy >= ridge[None, :]) & (yy < shore + 2) & scene.inside).astype(np.float32)
        dens = wash(cover, scene.sheet, body=body, pool=0.25)
```

`scene.inside` is the picture less its side margins, so no wash reaches the left or right edge.
`body` is the density of the flat body of the wash. `0.25` is the extra pigment that
pools at its edge.

The three fells and two banks are painted in order, far to near. Each has its own
pigment from `PIGMENTS`: `wetland`, `rock` and `relief` for the fells, and `scrub` and
`heath` for the banks that frame the lake. The default `PaperStyle` glazes the washes
over each other by Kubelka-Munk, and each lets only part of the light through, so a pixel
under two washes is darker than under one. The far fell has only
its own wash and is pale. The near banks sit on the washes before them and are darker.
Nothing darkens a hill by hand.

Two touches finish each hill. The density fades towards its foot, where mist lies:

<!-- from examples/derwentwater.py -->
```python
mist = 0.62 + 0.38 * np.exp(-np.clip(yy - ridge[None, :], 0, None) / (0.14 * h))
```

The nearer hills also granulate. `wash` has its own granulation. The script adds more by
scaling the density with the sheet's `gran` field, which is the paper's noise, so the
pigment follows the same grain wherever it is laid. The far fell takes none of it and the
banks take the most.

## The lake and what it holds

The water is the `water` pigment under a streaked density. The streaks are random noise,
a cell for every few rows, stretched across the width, so they run level as a calm lake
does.

The reflection is not painted again. Each hill's density is already an array. The script
turns it over about the shore line and shifts each row a pixel or two sideways so the
edge ripples. It then softens the result, fades it with depth and lays it back in its own
pigment. The tree crowns, the island and both shores, are reflected the same way.

## The name

The last step is [Letter a name](../paint-a-watercolour/letter-a-name.md) again. A
`Hand` writes "Derwentwater" at a `Setting` centred on the bottom margin. `letter_over`
strokes its marks with the nib and lays them over the painting by their alpha, not
multiplied, so the ink stays dark whatever lies beneath.

## Try it

- Change `HILLS` or `BANKS`. Add a sixth hill, or swap `rock` for `heath` and the middle
  fell turns warmer.
- Change `SEED`, and the ridges, ripples and paper all change with it.
- Set `MARGIN` to `0.0`, and the washes reach the left and right edges.

## Where next

- [Paint your own shapes](../../how-to/paint-your-own-shapes.md) turns a mask of your own
  into a wash.
- [How the wash works](../../explanation/how-the-wash-works.md) explains the flat body,
  the pooled edge and the granulation each hill is laid with.

Next: [Vector drawing](vector-drawing.md), a picture someone else drew, washed and inked.
