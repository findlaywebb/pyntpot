# Stretch the paper

![A piece of cream paper with a soft grain, a faint brown edge and one or two small rust specks of foxing](../../images/tutorials/paper.webp)

*Painted by `examples/paper.py`, seed 11.*

You paint the paper that every later page paints on. Run the script:

```console
$ uv run python examples/paper.py out/
INFO:__main__:wrote out/paper.png
```

`main` makes a `Sheet`, which holds the paper's grain, and a `Canvas`, the pixel grid you
paint on. `paper_plate` paints the cream paper from them as a `PaperStyle` asks, and
`save_image` writes the result to a file. Here is the whole of it:

<!-- from examples/paper.py -->
```python
def main(out_dir: Path) -> Path:
    """Paint the paper, write it into `out_dir` as `paper.png` and return that path."""
    sheet = Sheet(w=W, h=H, gran_px=GRAN_PX, seed=SEED)
    canvas = Canvas(0, 0, W, H, W, H)
    paper = paper_plate(sheet, canvas, PaperStyle(), W)
    path = out_dir / "paper.png"
    save_image(paper, path, seed=SEED)
    logger.info("wrote %s", path)
    return path
```

## What to notice

- The edge is a little browner than the middle. The effect is faint.
- The cream is not one flat colour. Fine grain runs across it, and one or two faint
  rust specks of foxing sit near the top.

- The picture is plain on purpose. Every later page paints onto this paper, and its
  grain shows through the paint.

## Vary it

![Six pieces of paper in two rows of three. The top row has a grey shadow round its edge and the bottom row a narrow warm brown edge. The grain grows stronger from the left column to the right.](../../images/tutorials/grid-paper.webp)

*Painted by `examples/tutorial_grids.py`, `figure="paper"`. The labels read 0.04, 0.085 and 0.16 across, and classic and warm down.*

`paper_tooth` sets how strong the grain is: 0.04 is smooth, 0.085 is the default and
0.16 is rough. `paper_edge` chooses the edge. `"warm"`, the default, browns a narrow
edge. `"classic"` is a grey vignette. The loop paints one piece of paper for each pair.

<!-- from examples/tutorial_grids.py -->
```python
def _paper_grid() -> np.ndarray:
    """Paint `paper_tooth` across and `paper_edge` down, each cell its own piece of paper."""
    teeth = (0.04, 0.085, 0.16)
    edges: tuple[Literal["classic", "warm"], ...] = ("classic", "warm")
    boxes, h = _layout(len(teeth), len(edges), 150, 92, 46)
    out = _desk(h)
    for r, edge in enumerate(edges):
        for c, tooth in enumerate(teeth):
            x, y, w, ch = boxes[r][c]
            style = PaperStyle(paper_tooth=tooth, paper_edge=edge)
            out[y : y + ch, x : x + w] = _paper(w, ch, style, 11)
    return _labels(out, boxes, teeth, edges)
```

Try changing `teeth` to `(0.02, 0.085, 0.3)` for a smoother and a rougher paper.

[The painter's order](../../explanation/the-painters-order.md#paper) explains why the paper is a sheet and a canvas.

Next: [Lay a wash](lay-a-wash.md), a disc of water flooded with pigment.
