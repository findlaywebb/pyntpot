# Paint an SVG drawing

Turn a drawing made in Inkscape, Illustrator or by hand into a painting: its filled shapes
laid as washes, its strokes inked with a brush. `read_svg` reads the file and hands you each
shape as points, colours and a mask.

**Before you start:** have the drawing as an SVG file. For the script, work
through [Paint a watercolour](../tutorials/paint-a-watercolour/index.md) first.

![The drawing in flat colour on white: a pale ochre sun, a blue-grey fell behind a green fell, a pale blue tarn, two green banks, a wall of small stones, a brown track, a blue beck, two round trees and two birds, all with hard clean edges.](../images/painting-with-python/svg-flat.webp)

*Painted by `examples/svg_drawing.py` (figure flat). This is `examples/drawings/fell.svg` as a browser shows it.*

![The same drawing painted: soft washes on warm paper, a pen line on the fell's skyline, a pen-ruled wall, and a track and a beck in brush strokes.](../images/painting-with-python/svg-drawing.webp)

*Painted by `examples/svg_drawing.py`, which lays each part itself. `paint_drawing` and the command below make the same kind of picture in one call.*

## From the command line

```bash
pyntpot drawing tarn.svg -o out/tarn.png --brush beck=RIV1-a --brush track=TRK4-d
```

Each fill is laid as a wash in the nearest of the 25 pigments that do not cover, round the shapes in front of
it. Each stroke is inked with a brush: the one `--brush` names for its `class`, else a pen.
Give a path `class="beck"` in the file and it takes the brush you name for `beck`.
A translucent fill is a paler wash over what is behind it, a gradient is a wash of each of its colours
that fades into the next, and dashes and dots are laid one by one.
`pyntpot sheet brushes -o brushes.png` paints every brush id to choose from.

The picture is 720 by 480 pixels, and the drawing is centred in it. Change that with `--width`
and `--height`. With `--recipe` each class is painted as a file says.
[The command line reference](../reference/cli.md) lists every option.

## From a script

1. Read the drawing, fitted to your canvas. `margin` is the bare paper kept round it, in
    pixels:

    <!-- from examples/how_to_svg_drawing.py -->
    ```python
        shapes = read_svg(drawing, w=W, h=H, margin=MARGIN)
    ```

    The shapes come in the file's order, which is back to front. Each has its `lines`, its
    `fill` and `stroke`, its `classes` and its `name`, which is its `id`.

2. Paint them. `brushes` is what `--brush` gives: a brush id for each `class`:

    <!-- from examples/how_to_svg_drawing.py -->
    ```python
        out = paint_drawing(shapes, w=W, h=H, brushes=BRUSHES, seed=SEED)
    ```

    `paint_drawing` returns an array, so you can letter over it with `letter_over` or save it
    with `save_image`. It takes any list of shapes: leave some out, or use
    `dataclasses.replace` to give one another colour, before you pass them.

3. Run the whole script on your drawing:

    ```bash
    uv run python examples/how_to_svg_drawing.py out/ --drawing tarn.svg
    ```

    It writes `out/drawing.png`. Without `--drawing` it paints
    [`examples/drawings/fell.svg`](https://github.com/findlaywebb/pyntpot/blob/main/examples/drawings/fell.svg).

`paint_drawing` lays every wash at one strength. To paint each kind of part its own way, and to have the lines
drawn again by hand, write a recipe: [Redraw and paint a drawing](redraw-and-paint-a-drawing.md). To choose the strength, the pooled edge or the
brush shape by shape, lay the parts yourself: a shape's `mask` is the coverage mask `wash`
takes, and its `lines` are the paths `stamp` takes.
[Vector drawing](../tutorials/painting-with-python/vector-drawing.md) does that one step at a
time.

## When it goes wrong

`read_svg` stops at the first thing it cannot paint faithfully, with a `ValueError` that
names the file, the line and the cause. The command line prints the same words after
`pyntpot drawing: error: `.

- `<text> inside <svg> is not supported`, or `<image>`: convert the text to a path in your editor
  (in Inkscape, **Path > Object to Path**), and take the image out.
- `the selector '.leaf path' is not read`: a rule in a `<style>` may name a tag, a class, an id or
  these run together, and nothing that stands round the shape. Give the paths a class of their own, or
  save the file with its colours on each shape: in Illustrator, choose **Presentation Attributes** for
  the styling when you export.
- `an @ rule in a <style> is not read`: take the `@import`, `@media` or `@font-face` out.
- `a fill of <pattern> is not supported`, or `a gradient on a stroke is not supported`: give the shape or
  the stroke one flat colour.
- `a document type with declarations of its own is not read`: delete the `<!DOCTYPE ...>`
  at the top of the file. If the file uses the names it declares, save it again as plain SVG.
- `'210mm' is not a length in plain numbers or px`: the drawing has no `viewBox`. Set the
  document's units to px, or add a `viewBox`.
- `the drawing's dashes need more than 1000000 points`, or `the drawing's strokes are more than … pixels
  long`: the drawing asks for more than anybody could draw, by a mistake in its scale or by design. The
  message says which part of it. Make the dashes longer, or take the lines out that lie over one another.
- A line is filled in black: SVG fills a path that names no fill, even an open one. Give it
  `fill="none"`.
- Curves look faceted when you paint very large: lower `tolerance`, the furthest a curve may
  stand off its line, from 0.1 pixels.
- A shape runs off its drawing's edge: `read_svg` does not cut shapes at the drawing's box.
  Multiply the mask by one of your own.

The [`ink` reference](../reference/ink.md#drawings) lists what the reader takes, passes over
and refuses.
