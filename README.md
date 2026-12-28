<h1 align="center">
  <img src="https://raw.githubusercontent.com/findlaywebb/pyntpot/v0.4.0/docs/images/word.webp" alt="pyntpot, lettered by hand in dark ink on a washed blue disc with a green wash overlapping it" width="360">
</h1>

Watercolour and pen-and-ink painting in Python: pictures, charts, maps and lettering that look made by hand.

**[Documentation](https://findlaywebb.github.io/pyntpot/)** · [Gallery](https://findlaywebb.github.io/pyntpot/pictures/) · [Tutorials](https://findlaywebb.github.io/pyntpot/tutorials/) · [How-to guides](https://findlaywebb.github.io/pyntpot/how-to/) · [What's new in 0.4.0](https://findlaywebb.github.io/pyntpot/releases/0.4.0/)

<p align="center">
  <a href="https://findlaywebb.github.io/pyntpot/pictures/showpieces/#murmuration"><img src="https://raw.githubusercontent.com/findlaywebb/pyntpot/v0.4.0/docs/pictures/showpieces/thumbnails/murmuration.webp" alt="Thousands of small dark birds in a twisting ribbon over a marsh at dusk" height="150"></a>
  <a href="https://findlaywebb.github.io/pyntpot/pictures/astronomy/#the-total-eclipse-of-1878"><img src="https://raw.githubusercontent.com/findlaywebb/pyntpot/v0.4.0/docs/pictures/astronomy/thumbnails/eclipse-1878.webp" alt="A total eclipse in chalk on blue-black paper, with two long pale wings of light" height="150"></a>
  <a href="https://findlaywebb.github.io/pyntpot/pictures/showpieces/#koi"><img src="https://raw.githubusercontent.com/findlaywebb/pyntpot/v0.4.0/docs/pictures/showpieces/thumbnails/koi.webp" alt="Five koi turning among lily pads in dark jade water, seen from above" height="150"></a>
  <a href="https://findlaywebb.github.io/pyntpot/pictures/atlas/#iceland-wet-in-wet"><img src="https://raw.githubusercontent.com/findlaywebb/pyntpot/v0.4.0/docs/pictures/atlas/thumbnails/iceland-wet.webp" alt="Iceland in loose watercolour, green, ochre and rust, its glaciers bare paper" height="150"></a>
</p>

<p align="center">
  <a href="https://findlaywebb.github.io/pyntpot/pictures/data-by-hand/#the-march-on-moscow"><img src="https://raw.githubusercontent.com/findlaywebb/pyntpot/v0.4.0/docs/pictures/data-by-hand/thumbnails/march-on-moscow.webp" alt="Minard's map of the march on Moscow: a broad pink band going east, a thin black one coming home" height="150"></a>
  <a href="https://findlaywebb.github.io/pyntpot/pictures/natural-history/#the-dog-rose"><img src="https://raw.githubusercontent.com/findlaywebb/pyntpot/v0.4.0/docs/pictures/natural-history/thumbnails/dog-rose.webp" alt="A botanical plate of the dog rose, with its flower, hip and seed drawn apart" height="150"></a>
  <a href="https://findlaywebb.github.io/pyntpot/pictures/east-asian-ink/#fine-wind-clear-morning-after-hokusai"><img src="https://raw.githubusercontent.com/findlaywebb/pyntpot/v0.4.0/docs/pictures/east-asian-ink/thumbnails/clear-morning.webp" alt="A woodblock print of a red mountain under a blue sky full of thin bands of cloud" height="150"></a>
  <a href="https://findlaywebb.github.io/pyntpot/pictures/astronomy/#the-moon-at-first-quarter"><img src="https://raw.githubusercontent.com/findlaywebb/pyntpot/v0.4.0/docs/pictures/astronomy/thumbnails/moon-quarter.webp" alt="A half-lit Moon in brown ink wash, with craters along the line of shadow" height="150"></a>
</p>

<p align="center">
  <a href="https://findlaywebb.github.io/pyntpot/pictures/data-by-hand/#the-price-of-wheat-and-wages-1565-to-1821"><img src="https://raw.githubusercontent.com/findlaywebb/pyntpot/v0.4.0/docs/pictures/data-by-hand/thumbnails/wheat-and-wages.webp" alt="An engraved chart of the price of wheat in yellow bars, with a line of wages under them" height="150"></a>
  <a href="https://findlaywebb.github.io/pyntpot/pictures/atlas/#the-godwits-year"><img src="https://raw.githubusercontent.com/findlaywebb/pyntpot/v0.4.0/docs/pictures/atlas/thumbnails/godwits-year.webp" alt="The Pacific in pale blue wash, crossed by the flights of godwits, with the bird in a corner" height="150"></a>
  <a href="https://findlaywebb.github.io/pyntpot/pictures/east-asian-ink/#enso"><img src="https://raw.githubusercontent.com/findlaywebb/pyntpot/v0.4.0/docs/pictures/east-asian-ink/thumbnails/enso.webp" alt="One circle in black ink, drawn in a single stroke" height="150"></a>
  <a href="https://findlaywebb.github.io/pyntpot/pictures/abstracts/#marbled-endpaper"><img src="https://raw.githubusercontent.com/findlaywebb/pyntpot/v0.4.0/docs/pictures/abstracts/thumbnails/marbled-endpaper.webp" alt="Marbled paper in red, blue, ochre and cream, combed and curled" height="150"></a>
</p>

*Twelve of the 76 finished pictures in the [gallery](https://findlaywebb.github.io/pyntpot/pictures/). Each is painted by a script you can run. Choose one to see how.*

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

- `pyntpot.ink` paints: paper, washes left to dry or worked wet, brushes, pens and pigments.
- `pyntpot.letters` writes: hand lettering with a nib, in six typefaces.
- `pyntpot.charts` draws charts by hand from a table of figures.
- `pyntpot.atlas` paints countries, continents and the whole Earth.
- `pyntpot.maps` turns a GPX track into a painted map, from OpenStreetMap and elevation data.

All but the last work offline. A route map fetches its data the first time and paints
from a local cache after that.

## What you can paint

| To paint | Start with |
| --- | --- |
| Your first washes, up to a whole picture | [Paint a watercolour](https://findlaywebb.github.io/pyntpot/tutorials/paint-a-watercolour/), seven short scripts |
| A chart from a table of figures, as if engraved, printed from stone or painted on board | [Draw a chart by hand](https://findlaywebb.github.io/pyntpot/how-to/draw-a-chart-by-hand/) |
| A country, a continent or the whole Earth, for its looks or for its figures | [Paint a map of countries](https://findlaywebb.github.io/pyntpot/how-to/paint-a-map-of-countries/) |
| A walk, a run or a ride from a GPX track | [First map](https://findlaywebb.github.io/pyntpot/tutorials/first-map/) |
| A sky or a pond, with colour let into the wash while it is wet | [Work a wash while it is wet](https://findlaywebb.github.io/pyntpot/how-to/work-a-wash-while-it-is-wet/) |
| An SVG drawing, drawn again so that it looks drawn | [Redraw and paint a drawing](https://findlaywebb.github.io/pyntpot/how-to/redraw-and-paint-a-drawing/) |
| A title, a label or a note in a period hand | [Letter in a period face](https://findlaywebb.github.io/pyntpot/how-to/letter-in-a-period-face/) |

For more to start from, every picture in the [gallery](https://findlaywebb.github.io/pyntpot/pictures/) says how it was painted.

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

Paint in Python, with no network. This is `examples/wash.py`, which lays one wash over the
paper; the [tutorial](https://findlaywebb.github.io/pyntpot/tutorials/paint-a-watercolour/lay-a-wash/) walks through it line by line:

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

Or use the command line. Two commands write a word and paint an SVG drawing:

```bash
pyntpot letter "Rydal Water" -o rydal.png
pyntpot drawing tarn.svg -o tarn.png
```

A third paints a map from a GPX file:

```bash
pyntpot map route.gpx -o map.png \
  --cache cache/ \
  --contact you@example.org
```

`--contact` is how the operators of the public map servers can reach you. Add `--style bold`,
or `pen-and-ink`, `sepia` or `winter`, for another look, or
[write a theme](https://findlaywebb.github.io/pyntpot/how-to/write-a-theme/) of your own. The
[command line how-to](https://findlaywebb.github.io/pyntpot/how-to/map-from-the-command-line/) has the rest.

![A hand-painted map of Ambleside and Rydal Water: tawny fell and green wood washes, two blue lakes, the river Rothay in dark blue, and a maroon route looping from Ambleside out to Loughrigg Terrace and back, with the names written by hand](https://raw.githubusercontent.com/findlaywebb/pyntpot/v0.4.0/docs/images/hero.webp)

*A fell walk from Ambleside round Loughrigg, painted by `examples/place_card.py`.*

## Crediting the data

A map shows OpenStreetMap data, which is under the Open Database Licence, and
elevations from NASA SRTM, served by OpenTopoData. pyntpot letters the credit on the
card for you, and a map you publish needs it. Turning it off moves the duty to you. See
[Credit the map data](https://findlaywebb.github.io/pyntpot/how-to/credit-the-map-data/) and the
[data policy](https://findlaywebb.github.io/pyntpot/explanation/data-policy/).

## Documentation

All of it is on **[the documentation site](https://findlaywebb.github.io/pyntpot/)**, with search:

- [Tutorials](https://findlaywebb.github.io/pyntpot/tutorials/): paint a watercolour, then a first map, then pictures that are not maps.
- [How-to guides](https://findlaywebb.github.io/pyntpot/how-to/): one task each, such as drawing a chart, writing a theme or working offline.
- [Reference](https://findlaywebb.github.io/pyntpot/reference/): the command line, every style field, every function, the pigment and brush sheets.
- [Explanation](https://findlaywebb.github.io/pyntpot/explanation/): how the wash works, the hand and the nib, the data policy.
- [Gallery](https://findlaywebb.github.io/pyntpot/pictures/): 76 finished pictures, each with its script.
- [What's new in 0.4.0](https://findlaywebb.github.io/pyntpot/releases/0.4.0/): the new features, with pictures, and how to upgrade.

In this repository are the [examples](https://github.com/findlaywebb/pyntpot/blob/main/examples/README.md), the [changelog](https://github.com/findlaywebb/pyntpot/blob/main/CHANGELOG.md) and how to [contribute](https://github.com/findlaywebb/pyntpot/blob/main/CONTRIBUTING.md).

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
