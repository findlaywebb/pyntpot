# Take up the pen

![A dark ink spiral of three turns drawn with a pen nib on cream paper, its line narrow, smooth and even](../../images/tutorials/nib-line.webp)

*Painted by `examples/nib_line.py`, seed 11.*

You draw a spiral of three turns with a pen. Run the script:

```console
$ uv run python examples/nib_line.py out/
INFO:__main__:wrote out/nib_line.png
```

The pen is a brush too. Row 6 of the brush sheet is a pen, so
`brush_from_id("MAJ6-e", ...)` gives a narrow nib. The steps are the ones from
[Pull a brush](pull-a-brush.md). `stamp` the line into an accumulator. `ink_density` it
on the paper's tooth. `composite` it over the paper in the ink colour the brush came
with.

<!-- from examples/nib_line.py -->
```python
def main(out_dir: Path) -> Path:
    """Draw a spiral with a pen nib, write `nib_line.png` into `out_dir` and return its path."""
    sheet = Sheet(w=W, h=H, gran_px=GRAN_PX, seed=SEED)
    canvas = Canvas(0, 0, W, H, W, H)
    paper = paper_plate(sheet, canvas, PaperStyle(), W)

    theta = np.linspace(0.0, TURNS * 2 * np.pi, 600)
    radius = 0.42 * min(W, H) * (0.1 + 0.9 * theta / theta[-1])
    line = np.column_stack([W / 2 + radius * np.cos(theta), H / 2 + radius * np.sin(theta)])

    brush, ink_hex = brush_from_id("MAJ6-e", 3.0)
    acc = np.zeros((H, W), np.float32)
    stamp(acc, line, brush, np.random.default_rng(SEED))
    density = ink_density(acc, brush, sheet)

    out = composite([(density, rgb(ink_hex))], paper, PaperStyle())
    path = out_dir / "nib_line.png"
    save_image(out, path, seed=SEED)
    logger.info("wrote %s", path)
    return path
```

## What to notice

- The line is narrow, dark and steady, and its edge is slightly soft where the ink
  meets the paper.
- The width barely changes along the spiral. A spiral turns through every direction, so
  the nib's angle makes no visible difference here. The grid below shows it.

- The code is the brush page's, with a different brush id and size.

## Vary it

![The name Ambleside written six times in two rows of three. The columns turn the nib through three angles, and the rows thin the strokes along the nib by about half and by most. The top row keeps more weight in its strokes. In the bottom row the upright stems of the right-hand cell, where the nib is turned to 90 degrees, are hairlines.](../../images/tutorials/grid-nib.webp)

*Painted by `examples/tutorial_grids.py`, `figure="nib"`. The name is Ambleside. The labels read -38, 0 and 90 across, and 0.5 and 0.85 down.*

This grid writes a name, because a name has strokes in known directions. It uses the
hand from [the next page](letter-a-name.md) early. A `NibStyle` sets two things.
`label_pen_angle_deg` is the nib's angle in degrees from the page's horizontal.
`label_pen_thin` is how much of its width a stroke along the nib loses. The grid uses
0.5 and 0.85. Turning the nib changes which strokes thin: the rising ones at -38, the
level ones at 0 and the upright ones at 90. The change is clearest at 0.85 and 90,
where the stems of "Ambleside" become hairlines. The labels in every grid of this
tutorial are written the same way.

<!-- from examples/tutorial_grids.py -->
```python
def _nib_grid() -> np.ndarray:
    """Letter a name with the nib at three angles across and two `label_pen_thin`s down."""
    angles, thins = (-38, 0, 90), (0.5, 0.85)
    boxes, h = _layout(len(angles), len(thins), 100, 92, 46)
    out = _paper(W, h)
    for r, thin in enumerate(thins):
        for c, angle in enumerate(angles):
            x, y, w, ch = boxes[r][c]
            nib = NibStyle(label_pen_angle_deg=angle, label_pen_thin=thin, label_pen_width_px=2.0)
            setting = Setting(
                NIB_NAME, 50.0, anchor=(w / 2, 0.68 * ch), align="middle", backing_wash=False
            )
            cell = out[y : y + ch, x : x + w]
            out[y : y + ch, x : x + w] = _letter(cell, [setting], nib)
    return _labels(out, boxes, angles, thins)
```

Try changing `thins` to `(0.0, 0.3)`, and the strokes keep a more even width.

[The painter's order](../../explanation/the-painters-order.md#pen) explains why a nib's line swells and thins.

Next: [Letter a name](letter-a-name.md), a name written by hand along a line.
