# Paint your own shapes

Wash an outline of your own, ink its edge and letter a name along a line, with no map
involved. The outline can be a polygon you drew, a silhouette, or an image's alpha channel.

**Before you start:** work through [Paint a watercolour](../tutorials/paint-a-watercolour/index.md).
This guide shows where your own shapes go in; it does not teach `Sheet`, `wash`, `stamp`
or `Hand` again.

## Steps

1. Put your outline in a mask. A mask is a `float32` array shaped `(height, width)`, the
    size of your canvas. It is 1.0 where the wash goes and 0.0 where it does not. Pillow
    rasterises a polygon of your own points. Coordinates are pixels, with y down:

    ```python
    image = Image.new("L", (W, H), 0)
    ImageDraw.Draw(image).polygon(corners, fill=255)
    mask = np.asarray(image, np.float32) / 255
    ```

    For a picture's own silhouette, take its alpha channel and size it to the canvas:
    `np.asarray(Image.open("fell.png").convert("RGBA").resize((W, H)))[..., 3] / 255`.
    Any way of making such an array works: a drawing, a threshold of a photograph, a
    function of `numpy.mgrid`. `filled` makes one from several outlines at once, with smooth
    edges and holes.

    To shade a shape from its edge inward, `edge_distance(mask)` gives how far each pixel is
    from the edge, and `ramp` turns that into a tone. It works on every pixel of the array it is given. For a small
    shape on a large sheet, cut the mask down to the shape and a margin, and put the answer back.

2. Lay the wash and ink the edge. `wash` turns the mask into pigment density on the
    paper's noise. A pen brush `stamp`s your own points as a line:

    ```python
    density = wash(mask, sheet, body=0.6, pool=0.3)

    brush, ink_hex = brush_from_id("MAJ6-e", 3.0)
    acc = np.zeros((H, W), np.float32)
    swell = 0.65 + 0.35 * np.sin(np.linspace(0.0, 4.5 * np.pi, 24) + 0.5)
    stamp(acc, line, brush, np.random.default_rng(SEED), wprof=swell)
    line_density = ink_density(acc, brush, sheet)
    painted = composite(
        [(density, rgb(PIGMENTS["water"])), (line_density, rgb(ink_hex))], paper, PaperStyle()
    )
    ```

    `wprof` multiplies the brush's width along the line, so this one swells and thins. Leave it
    out for an even line.

    `line` is an `(n, 2)` array of x, y points in canvas pixels. It need not follow the
    outline's edge. Any path is inked the same way. Before you stamp a polygon, cut its
    corners to round them, as the script does three times. Otherwise the line shows every
    vertex.

    To let the line run paler or change colour as it goes, stamp it with `stamp_along`. An
    `Along` holds what changes, each profile sampled evenly from the line's start to its end.
    This one keeps the swell, falls to half its ink, and blends from ultramarine to sap green:

    ```python
    keys = ("ultramarine", "sap_green")
    acc = np.zeros((H, W), np.float32)
    aux = ink_aux((H, W), brush, pigments=2)
    along = Along(width=swell, density=np.array([1.0, 0.5]), mix=np.array([[1.0, 0.0], [0.0, 1.0]]))
    stamp_along(acc, line, brush, np.random.default_rng(SEED), along, aux)
    line_density = ink_density(acc, brush, sheet, aux)
    layers = [
        (part, rgb(PAINTERS_PIGMENTS[key]))
        for part, key in zip(pigment_densities(line_density, aux, brush), keys, strict=True)
    ]
    ```

    Hand `composite` those layers in place of the one the plain line made.

    A smoothed stroke starts a little after its first point and stops a little before its last. To
    make it reach both, as a closed curve needs, pass `style=BrushStyle(stroke_hold_ends=True)`
    to `brush_from_id`.

    A wash can also bloom, where water runs back into it as it dries. A bloom may sit on the
    mask's edge and be cut by it. `edge_clear` keeps each one that many bloom radii inside, and
    at 1.6 none is cut:

    ```python
    blooms = Blooms(seed=1, count=3, radius_frac=0.12, lift=0.5, warp=0.35, edge_clear=1.6)
    density = wash(mask, sheet, body=0.6, pool=0.3, options=WashOptions(blooms=blooms))
    ```

    ![The same fell four times. At the top left a black line follows its skyline over an even blue-grey wash. At the top right the line turns from blue at the left to green at the right. At the bottom left the wash has three pale round blooms. At the bottom right it has both.](../images/how-to/own-shapes-more.webp)

    *Painted by `examples/how_to_own_shapes.py` (figure more), with the guide's values.*

3. Set a name along a path of your own. Give a `Setting` a `path` of at least two `(x, y)`
    points. The hand writes the name along it from the first point to the last, each letter
    on the line's tangent:

    ```python
    marks = hand.write(Setting(NAME, 38.0, path=path), hand.generator(SEED))
    ```

    Then lay the marks over the painting with `letter_over`, as the tutorial's lettering
    step does:

    ```python
    out = letter_over(painted, marks, gran_px=GRAN_PX)
    ```

    The letters sit on the path, so
    leave room for it below or above the shapes. Run it left to right to read left to right.

4. Run the whole script. It holds these steps with the polygon, the line and the path
    filled in:

    ```bash
    uv run python examples/how_to_own_shapes.py out/
    ```

    It writes `out/own-shapes.png`.

## Try it small first

A picture 3,000 pixels wide takes a while to paint, and most of what you change can be judged at a
quarter of the size. Give the sheet a `scale` and it is a proof: the same grain, stains and
fibres, in the same places, at a quarter of the width.

```python
SCALE = 0.25
sheet = Sheet(w=round(W * SCALE), h=round(H * SCALE), gran_px=4.0, seed=SEED, scale=SCALE)
```

Multiply your own points by `SCALE`, and leave every length you give a function as it is. A function
that takes the sheet reads the scale from it. Check the edges and the grain at full size before
you call it finished: a proof is too small to show them.

## Result

![A hill-shaped fell washed in pale blue-grey that fades out toward its foot. A black pen line, heavier in places, follows its smooth skyline. The name Skiddaw is lettered by hand, centred beneath it on clean paper.](../images/how-to/own-shapes.webp)

*Painted by `examples/how_to_own_shapes.py`, seed 5.* The skyline is nine points in
`SKYLINE` near the top of the script. Replace them and the picture follows.

## When it goes wrong

- `ValueError: operands could not be broadcast together with shapes (100,100) (320,480)`:
  `wash` is refusing a mask that is not the size of the canvas. The mask's shape is
  `(height, width)`, the reverse of the `(width, height)` that Pillow's `Image.new` takes.
  It must equal the `Sheet`'s. Resize the mask, or build the `Sheet` from the mask's shape.
- The wash is heavier than you expect: the mask runs from 0 to 255 or some other range.
  Divide by 255 so that it runs from 0 to 1.
- `ValueError: a path to write along needs at least two points`: the `Setting`'s path has
  one point or none.
- The name is upside down or reads backwards: the hand writes from the path's first point
  to its last. Reverse the path.
- The picture has no name on it: the hand wrote no marks, so `letter_over` returned the
  painting as it was. Check that the name is not empty.
- `ValueError: the mix has 3 pigments and aux keeps 2`: open the `aux` with
  as many `pigments` as the mix has columns.
- `KeyError: 'watr'`, or `ValueError: no such brush 'MAJ9-z'`: a pigment key or a brush id
  that does not exist. [Pigments](../reference/pigments.md) and
  [Brushes](../reference/brushes.md) list every one.
