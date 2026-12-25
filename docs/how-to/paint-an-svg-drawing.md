# Paint an SVG drawing

Turn a drawing made in Inkscape, Illustrator or by hand into a painting: its filled shapes
laid as washes, its strokes inked with a brush. `read_svg` reads the file and hands you each
shape as points, colours and a mask.

**Before you start:** work through [Paint a watercolour](../tutorials/paint-a-watercolour/index.md).
This guide does not teach `Sheet`, `wash` or `stamp` again. The command line cannot paint a
drawing; you need a script.

## Steps

1. Read the drawing, fitted to your canvas. `margin` is the bare paper kept round it, in
   pixels. The drawing keeps its proportions and is centred:

   <!-- from examples/how_to_svg_drawing.py -->
   ```python
       shapes = read_svg(drawing, w=W, h=H, margin=MARGIN)
   ```

   The shapes come in the file's order, which is back to front.

2. Match the drawing's colours to pigments. `PIGMENT_REGISTRY.nearest` finds the closest of
   the 25 shipped ones:

   <!-- from examples/how_to_svg_drawing.py -->
   ```python
   def layer(density: np.ndarray, colour: str) -> PigmentLayer:
       """Return a density in the pigment nearest to one of the drawing's colours."""
       pigment = PIGMENT_REGISTRY.nearest(colour)
       if pigment.transparency is None:
           return density, pigment.colour.rgb
       return density, pigment.colour.rgb, pigment.transparency
   ```

   To keep the drawing's own colour, lay `(density, colour.rgb)` instead.

3. Lay a wash for each filled shape. A shape's `mask` is the coverage mask `wash` takes.
   Washes are transparent, so this paints each shape round the ones in front of it, starting
   from the front:

   <!-- from examples/how_to_svg_drawing.py -->
   ```python
       for shape in reversed(shapes):
           if shape.fill is None:
               continue
           mask = shape.mask(w=W, h=H)
           density = wash(np.clip(mask - in_front, 0, 1), sheet, body=0.85, pool=0.35)
           layers.append(layer(density, shape.fill))
           in_front = np.maximum(in_front, mask)
   ```

4. Ink each stroked shape. Its `lines` are the paths `stamp` takes, and its `stroke_width`
   is in canvas pixels. A brush spreads past its nominal width, so the script gives it half:

   <!-- from examples/how_to_svg_drawing.py -->
   ```python
           brush_id = next((BRUSHES[name] for name in shape.classes if name in BRUSHES), PEN)
           brush, _ = brush_from_id(brush_id, shape.stroke_width / 2)
           acc = np.zeros((H, W), np.float32)
           for line in shape.lines:
               stamp(acc, np.array(line), brush, rng)
           layers.append(layer(ink_density(acc, brush, sheet), shape.stroke))
   ```

   The brush comes from the shape's `class`. Give a path `class="beck"` in the file and it
   takes the brush `BRUSHES` names for `beck`. A shape's `name` is its `id`, if you would
   rather choose by that.

5. Run the whole script on your drawing:

   ```bash
   uv run python examples/how_to_svg_drawing.py out/ --drawing tarn.svg
   ```

   It writes `out/drawing.png`. Without `--drawing` it paints
   [`examples/drawings/fell.svg`](https://github.com/findlaywebb/pyntpot/blob/main/examples/drawings/fell.svg).

[Vector drawing](../tutorials/painting-with-python/vector-drawing.md) shows that drawing
flat, washed and inked, one step at a time.

## When it goes wrong

`read_svg` stops at the first thing it cannot paint faithfully, with a `ValueError` that
names the file, the line and the cause.

- `<text> inside <svg> is not supported`, or `<use>`, or `<image>`: convert the text or the
  clone to a path in your editor (in Inkscape, **Path > Object to Path**, and
  **Edit > Clone > Unlink Clone**), and take the image out.
- `a <style> element is not read`: save the file with its colours on each shape. In
  Illustrator, choose **Presentation Attributes** for the styling when you export. In
  Inkscape, save as **Plain SVG**.
- `fill is not one colour (a gradient or a pattern)`: give the shape one flat colour. The
  wash brings its own variation.
- `opacity below 1 is not supported`: set the opacity to full, and make the wash paler with
  a lower `body`.
- `a document type with declarations of its own is not read`: delete the `<!DOCTYPE ...>`
  at the top of the file. If the file uses the names it declares, save it again as plain SVG.
- `'210mm' is not a length in plain numbers or px`: the drawing has no `viewBox`. Set the
  document's units to px, or add a `viewBox`.
- A line is filled in black: SVG fills a path that names no fill, even an open one. Give it
  `fill="none"`.
- Curves look faceted when you paint very large: lower `tolerance`, the furthest a curve may
  stand off its line, from 0.1 pixels.
- A shape runs off its drawing's edge: `read_svg` does not cut shapes at the drawing's box.
  Multiply the mask by one of your own.

The [`ink` reference](../reference/ink.md#drawings) lists what the reader takes, passes over
and refuses.
