# Lay a wash

![A soft blue disc on cream paper, its edge a little darker than its middle and its body lightly mottled](../../images/tutorials/wash.webp)

*Painted by `examples/wash.py`, seed 11.*

You lay a disc of blue over the paper from the last page. Run the script:

```console
$ uv run python examples/wash.py out/
INFO:__main__:wrote out/wash.png
```

`main` builds a coverage mask with numpy, here a disc, and gives it to `wash`. `wash`
returns a density: how much pigment lies at each pixel, from 0 to 1. `composite` lays
that density over the paper in a pigment's colour. `PIGMENTS` holds each pigment's
`#rrggbb` hex, and `rgb` turns that into the triple `composite` reads.
These pigments are named for what a map washes with them: `water` is a pale blue, made to be
laid at any strength. The colours a painter buys by the tube are stronger, and come in
[Mix two pigments](mix-two-pigments.md).

<!-- from examples/wash.py -->
```python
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

`body=0.6` and `pool=0.3` set the strength of the body and the extra pigment that pools
just inside the edge.

## What to notice

- The edge is soft and slightly irregular, because the wash follows the paper's noise.
- Just inside the edge there is a slightly darker band, where the pigment gathered.
  Painters call this edge darkening. A flat fill does not have it.

- The body is mottled. The pigment has settled into the paper's grain, so the paper
  from [Stretch the paper](stretch-the-paper.md) shows through the colour.

## Vary it

![Six pale blue discs in two rows of three, each on its own piece of paper. The discs deepen from the left column to the right. The two rows differ slightly in the shape of the edge and the pattern of the mottle.](../../images/tutorials/grid-wash.webp)

*Painted by `examples/tutorial_grids.py`, `figure="wash"`. The labels read 0.3, 0.6 and 0.9 across, and seed 11 and seed 23 down.*

The body is how much pigment the wash lays: 0.3 is a pale tint and 0.9 is a strong
wash. The seed belongs to the sheet, so a different seed is a different piece of paper.
The wash is the same, but its edge and its mottle fall in other places. Each cell has
its own sheet, and the loop makes it.

<!-- from examples/tutorial_grids.py -->
```python
def _wash_grid() -> np.ndarray:
    """Paint the wash body across and two `sheet_seed`s down, each cell its own piece of paper."""
    bodies, seeds = (0.3, 0.6, 0.9), (11, 23)
    boxes, h = _layout(len(bodies), len(seeds), 150, 92, 46)
    out = _desk(h)
    for r, seed in enumerate(seeds):
        for c, body in enumerate(bodies):
            x, y, w, ch = boxes[r][c]
            sheet = Sheet(w=w, h=ch, gran_px=GRAN_PX, seed=seed)
            paper = paper_plate(sheet, Canvas.pixels(w=w, h=ch), PaperStyle(sheet_seed=seed))
            density = wash(_disc(w, ch, w / 2, ch / 2, 0.36 * ch), sheet, body=body, pool=0.5)
            out[y : y + ch, x : x + w] = composite(
                [(density, rgb(PIGMENTS["water"]))], paper, PaperStyle()
            )
    return _labels(out, boxes, bodies, [f"seed {seed}" for seed in seeds])
```

`pool=0.5` is the pooled edge. Try changing it to `0.0`, and the dark band inside each edge fades.
This picture does the same with a darker blue, from no pool to a heavy one:

![A blue disc four times, from no darker band to a heavy dark ring just inside the edge, on two sheets with different seeds.](../../images/explanation/wash-pool-sweep.webp)

*Painted by `examples/setting_grids.py` (figure pool). The labels read 0, 0.25, 0.6 and 1.2 across, and seed 11 and seed 29 down.*

[The painter's order](../../explanation/the-painters-order.md#wash) explains why a wash is a density and not a colour, and
[How the wash works](../../explanation/how-the-wash-works.md) explains the body, the pool
and the mottle.

Next: [Pull a brush](pull-a-brush.md), a wet stroke and a dry one.
