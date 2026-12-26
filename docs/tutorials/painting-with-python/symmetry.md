# Symmetry: one motif, repeated by mirror and rotation

![A twelve-petalled blue rosette with pale green leaves between the petals, green diamonds and tan discs, all outlined in ink inside a ring](../../images/curves/kaleidoscope.webp)

*Painted by `examples/kaleidoscope.py` (seed 9).*

A kaleidoscope draws something small once and repeats it. This page paints a rosette
that way. A petal, a leaf, a diamond, a disc and a spoke are each listed once, then
repeated by two moves. The shapes are washed in pigment and the lines are inked with the
pen.

Run it with `uv run python examples/kaleidoscope.py out/`. It writes
`out/kaleidoscope.png`.

## Start with a short program

This program paints the page's idea and nothing else. It lists half a petal once, mirrors it, turns the pair six times round and washes the rosette. Copy it into a file of
your own, or run `uv run python examples/opening_symmetry.py out/`. It writes
`out/opening-symmetry.png`.

<!-- from examples/opening_symmetry.py -->
```python
"""The Symmetry page's opening program: half a petal, mirrored, then turned six times.

Run it with `uv run python examples/opening_symmetry.py out/`; it writes
`out/opening-symmetry.png`.
"""

import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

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

#: The picture's side in pixels, and the seed of the paper.
SIDE, SEED = 360, 9
#: Half a petal, drawn once: each point a radius, as a share of the reach, and an angle in degrees.
HALF_PETAL: list[tuple[float, float]] = [(0.15, 0.0), (0.45, 13.0), (0.75, 9.0), (0.95, 0.0)]


def main(out_dir: Path) -> Path:
    """Wash a six-petalled rosette and return the path of `opening-symmetry.png`."""
    sheet = Sheet(w=SIDE, h=SIDE, gran_px=8.0, seed=SEED)
    paper = paper_plate(sheet, Canvas.pixels(w=SIDE, h=SIDE), PaperStyle())

    # Mirror: the same points with the angle negated close the petal.
    petal = HALF_PETAL + [(r, -a) for r, a in reversed(HALF_PETAL)]
    mask = Image.new("L", (SIDE, SIDE), 0)
    # Rotation: add 60 degrees to every angle, six times round.
    for turn in range(0, 360, 60):
        angles = np.radians([a + turn for _, a in petal])
        radii = 0.45 * SIDE * np.array([r for r, _ in petal])
        xs, ys = SIDE / 2 + radii * np.cos(angles), SIDE / 2 + radii * np.sin(angles)
        ImageDraw.Draw(mask).polygon(list(zip(xs, ys, strict=True)), fill=255)

    density = wash(np.asarray(mask, np.float32) / 255, sheet, body=0.6, pool=0.4)
    out = composite([(density, rgb(PIGMENTS["water"]))], paper, PaperStyle())

    path = out_dir / "opening-symmetry.png"
    save_image(out, path, seed=SEED)
    return path


if __name__ == "__main__":
    main(Path(sys.argv[1]))
```

![Six pale blue petals washed on cream paper, turned evenly round an empty centre like the points of a star.](../../images/painting-with-python/opening-symmetry.webp)

*Painted by `examples/opening_symmetry.py`.*

The rest of this page works through `examples/kaleidoscope.py`, whose motif has more shapes and is inked as well as washed.

## The motif

Each point of the motif is a pair: a radius, as a fraction of the figure's reach, and an
angle in degrees. The wash shapes are listed by pigment. The inked lines are the shapes'
outlines plus the spokes.

<!-- from examples/kaleidoscope.py -->
```python
#: The shapes washed, by pigment: a water petal, a wetland leaf, a wood diamond and heath shapes.
SHAPES: dict[str, list[list[Polar]]] = {
    "water": [_petal(0.12, 0.58, 14.0, 11.0)],
    "wetland": [_petal(0.20, 0.56, 30.0, 4.5)],
    "wood": [[(0.60, 30.0), (0.78, 21.0), (0.94, 30.0), (0.78, 39.0)]],
    "heath": [_circle(0.76, 0.0, 0.07), [(0.11, 30.0), (0.11, 90.0), (0.11, 150.0)]],
}

#: The lines inked: the shapes' outlines and the spokes between the petals.
LINES: list[list[Polar]] = [
    *(shape + shape[:1] for shapes in SHAPES.values() for shape in shapes),
    [(0.11, 0.0), (0.69, 0.0)],
    [(0.85, 0.0), (0.97, 0.0)],
]
```

## The two moves

![One figure in three cells, each inside the same inked ring. First the motif alone, to the right of the centre: a blue petal, a pale green leaf, a green diamond, a tan disc and a spoke. Then the motif with its reflection above the spoke. Then the pair turned six times round, which makes the whole rosette.](../../images/curves/kaleidoscope-moves.webp)

*Painted by `examples/kaleidoscope.py` (figure moves). The names are the motif, mirrored and turned six times.*

- **Mirror.** Turn the angle `a` into `-a`. The motif meets its own reflection along the
  horizontal line through the centre.
- **Rotation.** Add 60 degrees to every angle, six times round. The pair repeats with
  six-fold symmetry.

Together they make twelve copies of every shape. The code writes one copy as a pair,
mirrored or not and a turn from 0 to 5, and `EVERY` lists all twelve. `_to_xy` then turns
each polar point into a pixel. The picture above passes one pair, then two, then `EVERY`.

<!-- from examples/kaleidoscope.py -->
```python
#: The twelve copies: the mirror pair, turned six times round.
EVERY: tuple[Move, ...] = tuple((mirror, turn) for mirror in (False, True) for turn in range(FOLD))
```

<!-- from examples/kaleidoscope.py -->
```python
def _to_xy(shape: list[Polar], turn: int, size: int, *, mirror: bool) -> np.ndarray:
    """Return a shape's points in pixels, mirrored about the horizontal axis or not, turned `turn` times."""
    angles = np.radians([(-a if mirror else a) + turn * 360.0 / FOLD for _r, a in shape])
    radii = np.array([r for r, _a in shape]) * REACH * size
    return np.column_stack([size / 2 + radii * np.cos(angles), size / 2 + radii * np.sin(angles)])


def _copies(shape: list[Polar], size: int, moves: tuple[Move, ...]) -> list[np.ndarray]:
    """Return one copy of a shape for each of `moves`."""
    return [_to_xy(shape, turn, size, mirror=mirror) for mirror, turn in moves]
```

## Wash the shapes

Every copy of every shape of one pigment is filled into one coverage mask, so each wash
is laid once per pigment, not once per copy. Where two copies overlap, the mask is
simply 1, and the wash stays even.

<!-- from examples/kaleidoscope.py -->
```python
def _cover(shapes: list[list[Polar]], size: int, moves: tuple[Move, ...]) -> np.ndarray:
    """Return a 0 to 1 mask of every copy of every shape in `shapes`."""
    mask = Image.new("L", (size, size), 0)
    draw = ImageDraw.Draw(mask)
    for shape in shapes:
        for points in _copies(shape, size, moves):
            draw.polygon([(float(x), float(y)) for x, y in points], fill=255)
    return np.asarray(mask, np.float32) / 255
```

## Ink the lines

The copies of each line are stamped with the narrow nib, the way the
[curves](curves.md) page draws its figures. One outer ring at the figure's reach is
stamped with them. The ring marks the edge of the figure and leaves a margin of bare
paper round it.

<!-- from examples/kaleidoscope.py -->
```python
    ring = _to_xy([(1.0, a) for a in np.linspace(0.0, 360.0, 361)], 0, size, mirror=False)
    for points in [ring, *(copy for line in LINES for copy in _copies(line, size, moves))]:
        stamp(acc, points, brush, rng)
```

A line of the motif is only its corners, two points for a spoke and four for a diamond.
`stamp` resamples a path evenly along its length before it lays the bristles, so the
points may be any distance apart.

## What to notice

- The blue petals come in mirrored pairs on either side of each horizontal spoke. The
  pale green leaves sit on the other mirror lines, between the pairs.
- The wash is laid first and the ink over it, so the lines stay crisp over the colour.
- Every seed is fixed, so one run writes the same file again.

## Try changing

Change `FOLD` from 6 to 8 for eight-fold symmetry. Change the angles in the motif that
mention 30 degrees to 22.5, so the diamonds still sit midway between two petals. Move
the petal's angle from 14 to 5, and the mirrored pairs fuse.

## Where next

- [How the wash works](../../explanation/how-the-wash-works.md) explains why each washed
  shape is darker at its edge than in its middle.

Next: [Fractals](fractals.md), a Barnsley fern, a family of ferns and a recursive tree.
