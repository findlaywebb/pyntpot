# Mix two pigments

![Two panels, each with a blue disc overlapping a yellow-ochre one; the overlap is a different green in the two panels](../../images/tutorials/pigments.webp)

*Painted by `examples/pigments.py`, seed 11.*

You lay one wash across another, and composite the pair two ways. Run the script:

```console
$ uv run python examples/pigments.py out/
INFO:__main__:wrote out/pigments.png
```

Each `PigmentLayer` is a density, a colour from `PAINTERS_PIGMENTS` and that pigment's
`PAINTERS_TRANSPARENCY`. These are a painter's tubes, here cerulean and yellow ochre.
`composite` stacks the layers the way the `PaperStyle` asks. With `km_glazing=False` it
multiplies them. With `km_glazing=True` it glazes them by Kubelka-Munk, which reads each
layer's transparency. The script paints both and sets them side by side, multiplied on
the left and glazed on the right.

<!-- from examples/pigments.py -->
```python
def _disc(centre_x: float) -> np.ndarray:
    """A disc mask on one panel, centred at `centre_x` across and halfway down."""
    yy, xx = np.mgrid[0:H, 0:W]
    return ((xx - centre_x) ** 2 + (yy - H / 2) ** 2 <= (0.3 * min(W, H)) ** 2).astype(np.float32)


def main(out_dir: Path) -> Path:
    """Composite two overlapping washes both ways, write `pigments.png` into `out_dir` and return its path."""
    sheet = Sheet(w=W, h=H, gran_px=GRAN_PX, seed=SEED)
    canvas = Canvas(0, 0, W, H, W, H)
    paper = paper_plate(sheet, canvas, PaperStyle(), W)

    layers: list[PigmentLayer] = [
        (
            wash(_disc(centre_x), sheet, body=0.6, pool=0.3),
            rgb(PAINTERS_PIGMENTS[key]),
            PAINTERS_TRANSPARENCY[key],
        )
        for key, centre_x in (("cerulean", 0.38 * W), ("yellow_ochre", 0.62 * W))
    ]
    multiplied = composite(layers, paper, PaperStyle(km_glazing=False))
    glazed = composite(layers, paper, PaperStyle(km_glazing=True))

    out = np.concatenate([multiplied, glazed], axis=1)
    path = out_dir / "pigments.png"
    save_image(out, path, seed=SEED)
    logger.info("wrote %s", path)
    return path
```

## What to notice

- Look at the lens where the two discs overlap. It is a darker, duller green in the left
  panel and a clearer green in the right, though the discs are identical.
- Nothing recolours the overlap. It is what happens when the two pigments meet.
- Both panels share one paper, so the grain falls in the same places.

## Vary it

![Eight pairs of overlapping discs in two rows of four. The pairs are blue and ochre, which make green; rose and blue, which make violet; ochre and rose, which make red-orange; and sienna and blue, which make a dark grey-green. The top row is multiplied and the bottom row glazed. The glazed overlaps are a little clearer and lighter, most plainly in the first and last pairs.](../../images/tutorials/grid-pigments.webp)

*Painted by `examples/tutorial_grids.py`, `figure="pigments"`. The labels read 1 to 4 across, and multiply and glazed down.*

The grid uses four of the painter's tubes: cerulean, yellow ochre, quinacridone rose and
burnt sienna. It glazes them over each other in four pairs. The loop lays each pair
twice, once multiplied and once glazed.

<!-- from examples/tutorial_grids.py -->
```python
def _pigment_grid() -> np.ndarray:
    """Paint four pigment pairs across, multiplied above and glazed by Kubelka-Munk below."""
    pairs = (
        ("cerulean", "yellow_ochre"),
        ("quinacridone_rose", "cerulean"),
        ("yellow_ochre", "quinacridone_rose"),
        ("burnt_sienna", "cerulean"),
    )
    boxes, h = _layout(len(pairs), 2, 150, 92, 46)
    sheet = Sheet(w=W, h=h, gran_px=GRAN_PX, seed=SEED)
    out = paper_plate(sheet, Canvas(0, 0, W, h, W, h), PaperStyle(paper_foxing=0.0), W)
    for r, glazed in enumerate((False, True)):
        for c, pair in enumerate(pairs):
            x, y, w, ch = boxes[r][c]
            layers: list[PigmentLayer] = [
                (
                    wash(_disc(W, h, x + w * cx, y + ch / 2, 0.36 * ch), sheet, body=0.7, pool=0.4),
                    rgb(PAINTERS_PIGMENTS[key]),
                    PAINTERS_TRANSPARENCY[key],
                )
                for key, cx in zip(pair, (0.36, 0.64), strict=True)
            ]
            out = composite(layers, out, PaperStyle(km_glazing=glazed))
    return _labels(out, boxes, range(1, len(pairs) + 1), ["multiply", "glazed"])
```

Try changing a pair to `("ultramarine", "yellow_ochre")`, and look at the overlap it makes.

[The painter's order](../../explanation/the-painters-order.md#pigments) explains what a pigment's transparency is and why
the map's own pigments are paler than these. [Pigments](../../reference/pigments.md)
lists every key.

Next: [Take up the pen](take-up-the-pen.md), a spiral drawn with a nib.
