<h1 align="center">
  <img src="https://raw.githubusercontent.com/findlaywebb/pyntpot/v0.4.0/docs/images/word.webp" alt="pyntpot, lettered by hand in dark ink on a washed blue disc with a green wash overlapping it" width="360">
</h1>

Watercolour and ink painting in Python, from a single wash to a hand-painted route map.

![A hand-painted map of Ambleside and Rydal Water: tawny fell and green wood washes, two blue lakes, the river Rothay in dark blue, and a maroon route looping from Ambleside out to Loughrigg Terrace and back, with the names written by hand](https://raw.githubusercontent.com/findlaywebb/pyntpot/v0.4.0/docs/images/hero.webp)

*A fell walk from Ambleside round Loughrigg, painted by `examples/place_card.py`.*

![Five washes of hill in blue-grey, grey-brown and green recede above a streaked blue lake that mirrors them; a small wooded island sits on the water and "Derwentwater" is written below](https://raw.githubusercontent.com/findlaywebb/pyntpot/v0.4.0/docs/images/painting-with-python/derwentwater.webp)

*No map this time: Derwentwater, from the same paper, washes and nib. Painted by `examples/derwentwater.py`.*

Stretch the paper, lay a wash, pull a brush, letter a name.

[![PyPI](https://img.shields.io/pypi/v/pyntpot)](https://pypi.org/project/pyntpot/)
[![Python](https://img.shields.io/pypi/pyversions/pyntpot)](https://pypi.org/project/pyntpot/)
[![CI](https://github.com/findlaywebb/pyntpot/actions/workflows/ci.yml/badge.svg)](https://github.com/findlaywebb/pyntpot/actions/workflows/ci.yml)
[![Licence](https://img.shields.io/pypi/l/pyntpot)](https://github.com/findlaywebb/pyntpot/blob/main/LICENSE)
[![CodSpeed](https://img.shields.io/endpoint?url=https://codspeed.io/badge.json)](https://codspeed.io/findlaywebb/pyntpot)

## What it is

pyntpot is a Python library that paints. It works the way a watercolourist does: paper
with a tooth to it, washes that dry darker at their edges, brushes that run dry and
need reloading, pigments glazed one over another, and names lettered with a nib.

It comes in five packages; use as much as you need:

- `pyntpot.ink` paints: paper, washes, brushes and pigments.
- `pyntpot.letters` writes: hand lettering with a nib.
- `pyntpot.charts` draws charts by hand from a table of figures.
- `pyntpot.atlas` paints countries, continents and the whole Earth.
- `pyntpot.maps` turns a GPX track into a painted map, from OpenStreetMap and elevation data.

All but the last work offline. A route map fetches its data the first time and paints
from a local cache after that.

## Gallery

The first seven pictures are the rungs of the watercolour tutorial and the eighth is the first map; each links to its page.

| | | | |
| --- | --- | --- | --- |
| [![A piece of cream paper with a soft grain, a narrow brown edge that wanders a little, and a few small rust specks of foxing](https://raw.githubusercontent.com/findlaywebb/pyntpot/v0.4.0/docs/images/gallery/paper.webp)](https://github.com/findlaywebb/pyntpot/blob/main/docs/tutorials/paint-a-watercolour/stretch-the-paper.md)<br>`examples/paper.py` | [![A soft blue disc on cream paper, its edge a little darker than its middle](https://raw.githubusercontent.com/findlaywebb/pyntpot/v0.4.0/docs/images/gallery/wash.webp)](https://github.com/findlaywebb/pyntpot/blob/main/docs/tutorials/paint-a-watercolour/lay-a-wash.md)<br>`examples/wash.py` | [![Two strokes on cream paper: a wet blue one above a drier olive one that breaks into flecks](https://raw.githubusercontent.com/findlaywebb/pyntpot/v0.4.0/docs/images/gallery/brush-stroke.webp)](https://github.com/findlaywebb/pyntpot/blob/main/docs/tutorials/paint-a-watercolour/pull-a-brush.md)<br>`examples/brush_stroke.py` | [![Two panels, each with a blue disc overlapping a yellow-ochre one, the overlap a different green in each](https://raw.githubusercontent.com/findlaywebb/pyntpot/v0.4.0/docs/images/gallery/pigments.webp)](https://github.com/findlaywebb/pyntpot/blob/main/docs/tutorials/paint-a-watercolour/mix-two-pigments.md)<br>`examples/pigments.py` |
| [![A dark ink spiral of three turns drawn with a pen nib](https://raw.githubusercontent.com/findlaywebb/pyntpot/v0.4.0/docs/images/gallery/nib-line.webp)](https://github.com/findlaywebb/pyntpot/blob/main/docs/tutorials/paint-a-watercolour/take-up-the-pen.md)<br>`examples/nib_line.py` | [![The name Ambleside written by hand in dark ink along a gentle wave](https://raw.githubusercontent.com/findlaywebb/pyntpot/v0.4.0/docs/images/gallery/lettering.webp)](https://github.com/findlaywebb/pyntpot/blob/main/docs/tutorials/paint-a-watercolour/letter-a-name.md)<br>`examples/lettering.py` | [![A blue wash disc with the name Keswick written by hand across it and a wet sienna brush stroke curving under it](https://raw.githubusercontent.com/findlaywebb/pyntpot/v0.4.0/docs/images/gallery/composition.webp)](https://github.com/findlaywebb/pyntpot/blob/main/docs/tutorials/paint-a-watercolour/compose-the-painting.md)<br>`examples/composition.py` | [![A hand-painted map of Ambleside and Rydal Water with a maroon route looping out to Loughrigg Terrace](https://raw.githubusercontent.com/findlaywebb/pyntpot/v0.4.0/docs/images/gallery/route-map.webp)](https://github.com/findlaywebb/pyntpot/blob/main/docs/tutorials/first-map.md)<br>`examples/place_card.py` |

Seventy-six finished pictures, each with its script, are in the [gallery](https://github.com/findlaywebb/pyntpot/blob/main/docs/pictures/index.md), and
those of the guides are on [a page of their own](https://github.com/findlaywebb/pyntpot/blob/main/docs/gallery.md).

## Install

```bash
pip install pyntpot
```

or, in a project managed by uv:

```bash
uv add pyntpot
```

pyntpot needs Python 3.13 or later.

## Quick start

Paint a map from a GPX file with the command line, in three lines:

```bash
pyntpot map route.gpx -o map.png \
  --cache cache/ \
  --contact you@example.org
```

`--contact` is how the operators of the public servers can reach you. The
[command line how-to](https://github.com/findlaywebb/pyntpot/blob/main/docs/how-to/map-from-the-command-line.md) shows the output.

Add `--style bold`, or `pen-and-ink`, `sepia` or `winter`, for another look, or
[write a theme](https://github.com/findlaywebb/pyntpot/blob/main/docs/how-to/write-a-theme.md) of your own.

The command line also writes a word and paints an SVG drawing, with no network and no track:

```bash
pyntpot letter "Rydal Water" -o rydal.png
pyntpot drawing tarn.svg -o tarn.png
```

Or paint in Python, no network needed. This is `examples/wash.py`, which lays one wash
over the paper; the [tutorial](https://github.com/findlaywebb/pyntpot/blob/main/docs/tutorials/paint-a-watercolour/lay-a-wash.md) walks through it line by line:

<!-- from examples/wash.py -->
```python
import logging
from pathlib import Path

import numpy as np

from pyntpot.ink import (
    PIGMENTS,
    Canvas,
    PaperStyle,
    Sheet,
    composite,
    paper_plate,
    rgb,
    save_image,
    wash,
)

logger = logging.getLogger(__name__)

#: The image's width and height, in pixels.
W, H = 360, 240
#: The size of the paper's granulation noise, in pixels.
GRAN_PX = 8.0
#: The seed of the paper's noise and of the dither the file is written with.
SEED = 11


def main(out_dir: Path) -> Path:
    """Lay a disc of water over the paper, write it into `out_dir` as `wash.png` and return that path."""
    sheet = Sheet(w=W, h=H, gran_px=GRAN_PX, seed=SEED)
    canvas = Canvas.pixels(w=W, h=H)
    paper = paper_plate(sheet, canvas, PaperStyle())

    yy, xx = np.mgrid[0:H, 0:W]
    disc = ((xx - W / 2) ** 2 + (yy - H / 2) ** 2 <= (0.3 * min(W, H)) ** 2).astype(np.float32)
    density = wash(disc, sheet, body=0.6, pool=0.3)

    out = composite([(density, rgb(PIGMENTS["water"]))], paper, PaperStyle())
    path = out_dir / "wash.png"
    save_image(out, path, seed=SEED)
    logger.info("wrote %s", path)
    return path
```

Then call it. It writes `out/wash.png`:

```python
main(Path("out"))
```

![A soft blue disc on cream paper, its edge a little darker than its middle and its body lightly granular](https://raw.githubusercontent.com/findlaywebb/pyntpot/v0.4.0/docs/images/tutorials/wash.webp)

*Painted by `examples/wash.py`, seed 11.*

## Crediting the data

A map shows OpenStreetMap data, which is under the Open Database Licence, and
elevations from NASA SRTM, served by OpenTopoData. pyntpot letters the credit on the
card for you, and a map you publish needs it. Turning it off moves the duty to you. See
[Credit the map data](https://github.com/findlaywebb/pyntpot/blob/main/docs/how-to/credit-the-map-data.md) and the
[data policy](https://github.com/findlaywebb/pyntpot/blob/main/docs/explanation/data-policy.md).

## Documentation

- [Start here](https://github.com/findlaywebb/pyntpot/blob/main/docs/index.md): the landing page.
- [Tutorials](https://github.com/findlaywebb/pyntpot/blob/main/docs/tutorials/index.md): paint a watercolour, then a first map, then pictures that are not maps.
- [How-to guides](https://github.com/findlaywebb/pyntpot/blob/main/docs/how-to/index.md): write a theme, work offline, credit the data.
- [Reference](https://github.com/findlaywebb/pyntpot/blob/main/docs/reference/index.md): the command line, every style field, the pigment and brush sheets.
- [Explanation](https://github.com/findlaywebb/pyntpot/blob/main/docs/explanation/index.md): how the wash works, the hand and the nib, the data policy.
- [Gallery](https://github.com/findlaywebb/pyntpot/blob/main/docs/pictures/index.md): 76 finished pictures, each with its script.
- [What's new in 0.4.0](https://github.com/findlaywebb/pyntpot/blob/main/docs/releases/0.4.0.md): the new features, with pictures, and how to upgrade.
- [Changelog](https://github.com/findlaywebb/pyntpot/blob/main/CHANGELOG.md) and [contributing](https://github.com/findlaywebb/pyntpot/blob/main/CONTRIBUTING.md).

## Status

pyntpot is on 0.x. A minor release may break the API, and a patch release never does.
Painted pixels may change between minor releases, so pin a version if you need the
same picture later.

## Licence

MIT. The six typefaces the package carries have licences of their own, whose texts are in the
repository and in the package:

| Face | Typeface | Licence |
| --- | --- | --- |
| `print-hand` | Patrick Hand | SIL Open Font License 1.1, [`LICENSE-FONT`](https://github.com/findlaywebb/pyntpot/blob/main/LICENSE-FONT) |
| `engraver-roman`, `engraver-italic` | Old Standard, subset | SIL Open Font License 1.1, [`LICENSE-FONT-OLD-STANDARD`](https://github.com/findlaywebb/pyntpot/blob/main/LICENSE-FONT-OLD-STANDARD) |
| `copperplate` | Pinyon Script, subset | SIL Open Font License 1.1, [`LICENSE-FONT-PINYON-SCRIPT`](https://github.com/findlaywebb/pyntpot/blob/main/LICENSE-FONT-PINYON-SCRIPT) |
| `quick-cursive` | Herr Von Muellerhoff | SIL Open Font License 1.1, [`LICENSE-FONT-HERR-VON-MUELLERHOFF`](https://github.com/findlaywebb/pyntpot/blob/main/LICENSE-FONT-HERR-VON-MUELLERHOFF) |
| `notebook-cursive` | Homemade Apple | Apache License 2.0, [`LICENSE-FONT-HOMEMADE-APPLE`](https://github.com/findlaywebb/pyntpot/blob/main/LICENSE-FONT-HOMEMADE-APPLE) |
