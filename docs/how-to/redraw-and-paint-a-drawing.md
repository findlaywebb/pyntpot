# Redraw and paint a drawing

Turn an SVG into a picture that looks drawn with a pen and coloured by hand: every line drawn again, no two copies
alike, and each kind of part painted its own way. You say how in a recipe, a TOML file beside the drawing.

**Before you start:** have a drawing that `read_svg` reads. [Paint an SVG drawing](paint-an-svg-drawing.md) covers that,
and the plain way to paint one.

![A small tortoiseshell with its wings spread, in pen and watercolour on cream paper. The orange of the upper wings runs from ochre to red, with black, yellow and white patches along the front edge, small blue moons in a dark border and pale hairs near the body. The colour misses its ink outline here and there. The lower left wing is only drawn, in pencil.](../images/how-to/drawing-recipe-tortoiseshell.webp)

*Painted by `examples/how_to_drawing_recipe.py` (figure tortoiseshell) from [`tortoiseshell.svg`](https://github.com/findlaywebb/pyntpot/blob/main/examples/drawings/tortoiseshell.svg) and [`tortoiseshell.toml`](https://github.com/findlaywebb/pyntpot/blob/main/examples/drawings/tortoiseshell.toml).*

## Prepare the drawing

1. Give every kind of part a `class`: `wing`, `vein`, `petal`. The recipe finds parts by it, or by their `id`.
2. Put each whole thing, such as a leaf with its veins, in a `g` with a class of its own, so that it moves as one.
3. Order the shapes from back to front. What is in front hides the fills and the lines behind it, unless its own fill is
   translucent.

A copy made with `use` can have a class of its own as well. The butterfly's left side is its right side turned over, and
the lower left wing has the class `unfinished`.

## Write the recipe

1. Say what is true of every part first, under `"*"`:

    <!-- from examples/drawings/tortoiseshell.toml -->
    ```toml
    [part."*"]
    ink = "#33211a"
    width = 0.9
    pool = 0.35
    loose_line = { tremor_px = 0.3, sway_px = 1.1, sway_cell_px = 70, ends_px = 3, pull_px = 170, pull_gap_px = 2.5, again = 0.12, again_px = 1.3 }
    loose_colour = { tremor_px = 0.5, sway_px = 1.8, sway_cell_px = 45, corner_px = 4, shift_px = 1.2 }
    ```

    `loose_line` is for the pen and `loose_colour` for the edge of the colour. Keep them different: colour that misses
    its outline by a pixel or two is what makes the picture look coloured by hand.

2. Add a table for each kind of part. A later one wins, setting by setting, so it says only what differs:

    <!-- from examples/drawings/tortoiseshell.toml -->
    ```toml
    [part.".wing"]
    pigment = { raw_sienna = [0.95, 0.8], quinacridone_rose = [0.03, 0.2] }
    body = [0.62, 0.95]
    body_varies = 0.1
    toward_deg = 20
    gap_px = -2              # it runs in under the spots, which were painted over it
    ```

    A pair of strengths runs from one side of the part to the other, the way `toward_deg` points: 0 is to the right and
    90 is down. Name no `pigment` and the part takes the drawing's own colours, each as a thin wash.

3. Make the copies differ. `vary` changes the shape of each thing with the class, and `body_varies` how strongly each part
   is painted:

    <!-- from examples/drawings/dog-rose.toml -->
    ```toml
    [part.".leaflet"]        # a leaflet with its veins
    vary = { turn_deg = 7, bend_deg = 14, scale = 0.08, stretch = 0.07, form = 0.02 }
    ```

    `vary` pulls apart things that touch. To bend a whole drawing without that, set `warp_px` at the top of the file:

    <!-- from examples/drawings/tortoiseshell.toml -->
    ```toml
    warp_px = 8              # the two sides are one drawing turned over: bent together, they differ
    warp_cell_px = 300
    ```

4. Leave something unfinished. A `body` of 0 is bare paper that still hides what is behind it:

    <!-- from examples/drawings/dog-rose.toml -->
    ```toml
    [part.".unfinished"]
    body = 0
    brush = "pencil"
    ink = "#5f5750"
    width = 1.6
    open_width = 0.6
    ```

| To get | Set |
| --- | --- |
| Pale lines on a dark fill | `ink` to a pigment that covers, such as `naples_yellow` |
| Veins finer than their outline | `open_width` under 1 |
| A thread of white paper between two fills | `gap_px` to 0.5 or more; it starts at -1, so that fills meet |
| A soft edge | `damp` to 1 or more |
| The colours of one thing to run together | `fill` to `"wet"` on each of its parts, as below |
| Pen strokes for the tone | `fill = "hatch"`, and `follow = ".vein"` for strokes that run with the veins |
| Nothing painted, and nothing hidden | `leave_out = true` |

To let the colours of one thing run together, as wet paint does, set `fill = "wet"` on each of its parts. For the butterfly that is an entry
for `.wing,.dark,.black,.yellow` after the others; its recipe as it stands has none. A thing is the innermost `g` that the parts are in, or a `use` of it. Its parts are laid in one sheet of water, from the back to the front, and
the edge of them all stays hard. `wait` says how long the first has been drying when a part is dropped in:

| `wait` | What becomes of a dark spot on a wing |
| --- | --- |
| 0.2 | It runs far into the wing and loses its shape |
| 0.9, where it starts | It keeps its shape and has a soft edge |
| 1.2 or more | The wing is dry, and the spot's edge is as crisp as any |

Leave what must stay clean, such as a blue spot in a dark border, to the plain `"wash"`: the wet colours go round it. The paper is then cold-pressed
paper with a tooth, and the picture takes about half as long again to paint. Its look comes from the water, not
from `pool`, `grain` or `damp`.

Every setting is a field of [`Handling`](../reference/ink.md#painting-it-by-a-recipe), under the same name.

## Paint it

From the command line, where the drawing gets a slightly wider margin than below:

```bash
pyntpot drawing examples/drawings/dog-rose.svg --recipe examples/drawings/dog-rose.toml \
    -o out/dog-rose.png --width 768 --height 960
```

From a script, where `scale` paints a small proof of the same picture:

<!-- from examples/how_to_drawing_recipe.py -->
```python
    drawing = DRAWINGS / f"{figure}.svg"
    shapes = read_svg(drawing, w=w, h=h, margin=MARGIN * scale, tolerance=TOLERANCE * scale)
    recipe = read_recipe(DRAWINGS / f"{figure}.toml")
    out = paint_by_recipe(shapes, recipe, w=w, h=h, seed=SEED, scale=scale)
```

Lengths in a recipe are in full-size pixels, so a proof needs no other recipe. For it to be the same picture, each leaf
bent the same way, multiply the size, the margin and the tolerance by `scale` as well, and choose a size that comes out
whole. Another `seed` is another hand and another sheet of paper.

![A dog rose in pen and watercolour on cream paper: one open flower of five notched pink petals, paler toward a ring of yellow stamens, a bud in green sepals, a thorned stem and two leaves of toothed leaflets, each a slightly different green. Two of the leaflets are only drawn, in pencil.](../images/how-to/drawing-recipe-dog-rose.webp)

*Painted by `examples/how_to_drawing_recipe.py` (figure dog-rose) from [`dog-rose.svg`](https://github.com/findlaywebb/pyntpot/blob/main/examples/drawings/dog-rose.svg) and [`dog-rose.toml`](https://github.com/findlaywebb/pyntpot/blob/main/examples/drawings/dog-rose.toml).*

## When it goes wrong

- `there is no 'widht'; did you mean width?`: the message names the file and the part before this.
- A line or a far shape shows through a near one: the near fill is translucent in the drawing. Make its colours opaque; pale
  ones are still laid thin.
- A white line has gone: white is bare paper. Give it a pigment that covers, such as `chinese_white`.
- Small parts are wrecked: looseness is in pixels and does not know how big a part is. Give small parts a `loose_line` and a
  `loose_colour` of their own, with a `sway_px` of about 0.5.
- A leaf has left its stalk: lower `shift_px` and `turn_deg` in its `vary`, or start its midrib a little way down the stalk.
- A whole side moves the same way as the other: `vary` copies what is in the drawing, and `warp_px` bends it. Use both.
