# Pull a brush

![Two strokes on cream paper: a steady, wet blue stroke above a drier olive stroke that breaks into flecks towards its end](../../images/tutorials/brush-stroke.webp)

*Painted by `examples/brush_stroke.py`, seed 11.*

You pull two brushes across the paper, a wet one and a dry one. Run the script:

```console
$ uv run python examples/brush_stroke.py out/
INFO:__main__:wrote out/brush_stroke.png
```

`brush_from_id` reads a brush from the brush sheet by its id and gives back the brush
and the colour of its ink as hex. `RIV1-a` is a wet brush and `TRK4-d` is a dry one.
`stamp` lays the bristles down along a path into an accumulator. `ink_density` turns
what has gathered there into density on the paper's tooth, ready for `composite` as
before.

<!-- from examples/brush_stroke.py -->
```python
def _stroke(
    brush_id: str, width_px: float, line: np.ndarray, sheet: Sheet
) -> tuple[np.ndarray, str]:
    """Stamp one stroke of a brush sheet cell along a line; return its density and ink hex."""
    brush, ink_hex = brush_from_id(brush_id, width_px)
    acc = np.zeros((H, W), np.float32)
    stamp(acc, line, brush, np.random.default_rng(SEED))
    return ink_density(acc, brush, sheet), ink_hex


def main(out_dir: Path) -> Path:
    """Paint a wet and a dry stroke on the paper, write `brush_stroke.png` into `out_dir` and return its path."""
    sheet = Sheet(w=W, h=H, gran_px=GRAN_PX, seed=SEED)
    canvas = Canvas(0, 0, W, H, W, H)
    paper = paper_plate(sheet, canvas, PaperStyle(), W)

    x = np.linspace(0.1 * W, 0.9 * W, 200)
    wet_line = np.column_stack([x, H / 2 + 0.12 * H * np.sin(2 * np.pi * x / W)])
    dry_line = np.column_stack([x, 0.78 * H + 0.08 * H * np.sin(2 * np.pi * x / W + np.pi)])
    wet, wet_hex = _stroke("RIV1-a", 6.0, wet_line, sheet)
    dry, dry_hex = _stroke("TRK4-d", 4.0, dry_line, sheet)

    out = composite([(wet, rgb(wet_hex)), (dry, rgb(dry_hex))], paper, PaperStyle())
    path = out_dir / "brush_stroke.png"
    save_image(out, path, seed=SEED)
    logger.info("wrote %s", path)
    return path
```

## What to notice

- The blue stroke is wet. It lies down steadily, with soft ends and a smooth edge.
- The olive stroke is dry. It starts solid, and from about halfway along the bristles
  run short of paint. The line thins and breaks into flecks on the paper's grain.
- The wet stroke keeps an even width and tapers at both ends.

## Vary it

![Twelve strokes in three rows of four, each a wave across its cell. The columns are a wet blue brush, a brown one with ragged ends, a dry olive one that breaks into flecks and a scratchy dark one. The rows get wider from the top to the bottom, and the differences between the brushes grow.](../../images/tutorials/grid-brush.webp)

*Painted by `examples/tutorial_grids.py`, `figure="brush"`. The labels read RIV1-a, MAJ3-b, TRK4-d and MAJ7-e across, and 3 px, 6 px and 12 px down.*

The four brushes differ at every width. At 3 pixels the blue one is smooth and solid.
The brown one has a few gaps, the olive one is flecked along its right half, and the
dark one is a pale line with black specks. At 12 pixels the differences grow. The blue
stroke stays solid with soft edges. The brown one has ragged ends. The olive one breaks
into heavy flecks. The dark one is a band of grey and black streaks. The width is the
second argument of `brush_from_id`, and the loop steps it.

<!-- from examples/tutorial_grids.py -->
```python
def _brush_grid() -> np.ndarray:
    """Paint four brushes across, each at three widths down, on one sheet of paper."""
    brushes, widths = ("RIV1-a", "MAJ3-b", "TRK4-d", "MAJ7-e"), (3.0, 6.0, 12.0)
    boxes, h = _layout(len(brushes), len(widths), 80, 92, 46)
    sheet = Sheet(w=W, h=h, gran_px=GRAN_PX, seed=SEED)
    out = paper_plate(sheet, Canvas(0, 0, W, h, W, h), PaperStyle(paper_foxing=0.0), W)
    t = np.linspace(0.0, 1.0, 120)
    for r, width in enumerate(widths):
        for c, brush_id in enumerate(brushes):
            x, y, w, ch = boxes[r][c]
            brush, ink_hex = brush_from_id(brush_id, width)
            acc = np.zeros((h, W), np.float32)
            wave = y + ch / 2 + 0.26 * ch * np.sin(2 * np.pi * t)
            stamp(
                acc,
                np.column_stack([x + 12 + t * (w - 24), wave]),
                brush,
                np.random.default_rng(SEED),
            )
            out = composite([(ink_density(acc, brush, sheet), rgb(ink_hex))], out, PaperStyle())
    return _labels(out, boxes, brushes, [f"{width:g} px" for width in widths])
```

Try changing `"MAJ7-e"` to `"RIV1-a"`, and a second wet brush replaces the scratchy one.

[The painter's order](../../explanation/the-painters-order.md#brush) explains what a brush holds, and
[Brushes](../../reference/brushes.md) lists every brush on the brush sheet, by id.

Next: [Mix two pigments](mix-two-pigments.md), one wash glazed over another.
