# Letter a name

![The name Ambleside written by hand in dark ink on a gently curving line, its letters each a little different in size and slant](../../images/tutorials/lettering.webp)

*Painted by `examples/lettering.py`, seed 7. The name is Ambleside.*

You write "Ambleside" by hand along a gently curving line. Run the script:

```console
$ uv run python examples/lettering.py out/
INFO:__main__:wrote out/lettering.png
```

A `Hand` writes a `Setting`, which is a text at a size set along a line. It writes the
text as a list of `Mark`, the strokes the nib will run along. You give it a face
(`FaceStyle`) and a style (`HandStyle`). `letter_over` then strokes the marks with
the nib onto a plate, a layer that carries its own transparency, twice the size of the
picture. It brings the plate down to the picture's size and lays it over the paper by its
alpha, instead of multiplying it, and returns the lettered picture. `gran_px` is the
grain of the paper under the lettering, the sheet's own. Left alone, the nib takes its
default style; `NibGroups(nib=NibStyle(...))`, passed as the third argument, changes it.
Here is `main`:

<!-- from examples/lettering.py -->
```python
def main(out_dir: Path) -> Path:
    """Write a hand-lettered name over the paper and return the finished image's path.

    Args:
        out_dir: The directory the finished image is written into.

    Returns:
        The path of the finished image, `lettering.png`.
    """
    out_dir.mkdir(parents=True, exist_ok=True)
    sheet = Sheet(w=W, h=H, gran_px=GRAN_PX, seed=SEED)
    canvas = Canvas.pixels(w=W, h=H)
    paper = paper_plate(sheet, canvas, PaperStyle())

    hand = Hand(FaceStyle(), HandStyle())
    marks: list[Mark] = hand.write(Setting(NAME, NAME_PX, path=_line()), hand.generator(SEED))

    out = letter_over(paper, marks, gran_px=GRAN_PX)

    path = out_dir / "lettering.png"
    save_image(out, path, seed=SEED)
    logger.info("wrote %s", path)
    return path
```

## What to notice

- The hand writes each letter afresh, so the two e's of "Ambleside" are alike but not
  copies.
- The name follows the gentle curve of its line. The word tilts up to the right, with
  the letters turned to the line beneath them.
- The ink sits on the paper and does not multiply into it. The letters are plain dark
  ink.

## Vary it

![The name Keswick written nine times in three rows of three. Every copy is the same word and no two are quite alike: the letters differ slightly in lean, height and size.](../../images/tutorials/grid-lettering.webp)

*Painted by `examples/tutorial_grids.py`, `figure="lettering"`. The name is Keswick; the nine copies are nine hand seeds, 1 to 9.*

Every wobble follows from one generator, so one seed writes a name one way. The pen's tilt
and a seed for the glyphs come from it, and each glyph draws its own wobble from that seed.
`hand.generator(seed)` makes the generator, and the loop gives each cell its own.

<!-- from examples/tutorial_grids.py -->
```python
def _lettering_grid() -> np.ndarray:
    """Letter a name nine times, once for each of nine hand seeds, three by three."""
    boxes, h = _layout(3, 3, 96, PAD, PAD)
    out = _paper(W, h)
    for r, row in enumerate(boxes):
        for c, (x, y, w, ch) in enumerate(row):
            setting = Setting(
                NAME, 56.0, anchor=(w / 2, 0.7 * ch), align="middle", backing_wash=False
            )
            nib = NibStyle(label_pen_width_px=1.8)
            seed = 3 * r + c + 1
            cell = out[y : y + ch, x : x + w]
            out[y : y + ch, x : x + w] = _letter(cell, [setting], nib, seed)
    return out
```

Try changing the `seed` to `7` in every cell. The nine copies become one name, written
the same way nine times.

[The painter's order](../../explanation/the-painters-order.md#hand) explains why the hand writes marks and the nib strokes
them, and [The hand and the nib](../../explanation/the-hand-and-the-nib.md) goes through
both.

Next: [Compose the painting](compose-the-painting.md), the wash, the stroke and the name in one picture.
