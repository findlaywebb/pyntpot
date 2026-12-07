# Compose the painting

![A pale blue wash disc on cream paper with the name Keswick written by hand across its middle, and a wet burnt sienna brush stroke curving under the name and across the disc's foot](../../images/tutorials/composition.webp)

*Painted by `examples/composition.py`, seed 7. The name is Keswick.*

You put the earlier pages together in one picture: paper, a wash, a wet brush stroke
and a name. Run the script:

```console
$ uv run python examples/composition.py out/
INFO:__main__:wrote out/composition.png
```

The paper goes down first. The wash and the wet brush stroke are composited over it.
Then the hand sets "Keswick" along a nearly level line, centred on the disc and above
the stroke. `_line` measures the word with `hand.measure`, so the line is exactly as
long as the word is wide. The nib strokes its marks onto a plate, and the plate is laid
over everything by its alpha.

<!-- from examples/composition.py -->
```python
def main(out_dir: Path) -> Path:
    """Paint a wash and a stroke, write a name over them, and return the finished image's path.

    Args:
        out_dir: The directory the nib plate and the finished image are written into.

    Returns:
        The path of the finished image, `composition.png`.

    Raises:
        RuntimeError: When the hand wrote no marks, so there is no plate to lay.
    """
    out_dir.mkdir(parents=True, exist_ok=True)
    sheet = Sheet(w=W, h=H, gran_px=GRAN_PX, seed=SEED)
    canvas = Canvas(0, 0, W, H, W, H)
    paper = paper_plate(sheet, canvas, PaperStyle(), W)

    wash_density, stroke_density, stroke_hex = _wash_and_stroke(sheet)
    paper = composite(
        [(wash_density, rgb(PIGMENTS["water"])), (stroke_density, rgb(stroke_hex))],
        paper,
        PaperStyle(),
    )

    face, hand_style = FaceStyle(), HandStyle()
    hand = Hand(face, hand_style)
    marks: list[Mark] = hand.write(Setting(NAME, NAME_PX, path=_line()), hand.generator(SEED))

    canvas2 = Canvas(0, 0, NIB_SCALE * W, NIB_SCALE * H, NIB_SCALE * W, NIB_SCALE * H)
    dark2 = np.zeros((NIB_SCALE * H, NIB_SCALE * W), np.float32)
    surface = NibSurface(canvas2, NIB_SCALE, dark2, GRAN_PX * NIB_SCALE)
    groups = NibGroups(NibStyle(), face, hand_style, BrushStyle(), PaperStyle())
    plate_path = nib_plate(marks, surface, groups, out_dir / f"{STEM}-plate.webp")
    if plate_path is None:
        raise RuntimeError("the hand wrote no marks")

    with Image.open(plate_path) as big:
        small = big.convert("RGBA").resize((W, H), Image.Resampling.LANCZOS)
    rgba = np.asarray(small, np.float32) / 255
    alpha = rgba[..., 3:]
    out = paper * (1 - alpha) + rgba[..., :3] * alpha

    path = out_dir / f"{STEM}.png"
    save_image(out, path, seed=SEED)
    logger.info("wrote %s", path)
    return path
```

The helpers `_line` and `_wash_and_stroke`, defined above `main` in the script, hold the
line the name follows and the disc and the brush stroke from the earlier pages. The
stroke is laid in burnt sienna, one of the painter's pigments from
[Mix two pigments](mix-two-pigments.md).

## What to notice

- Each layer stays distinct where it meets the others. The brown stroke crosses the
  foot of the disc, and the lettering sits crisp on the blue.
- The name is on top of the paint because it was laid last.

- Each earlier page painted a whole picture. Here they are ingredients.

## Vary it

![Six small copies of the painting in two rows of three, each a blue disc with the name Keswick centred on it and a dark blue brush stroke under the name. The three columns differ only in the hand's seed, so the name is written three slightly different ways. In the top row the name sits straight on the paint. In the bottom row a pale band shows behind the letters.](../../images/tutorials/grid-composition.webp)

*Painted by `examples/tutorial_grids.py`, `figure="composition"`. The name is Keswick. The labels read seed 1, seed 2 and seed 3 across, and off and on down.*

Two things change here. The hand's seed rewrites the name. `Setting.backing_wash` turns
the backing wash off or on: a soft, paper-coloured patch under the name. The script
above gives the nib no `ground`, so it never lifts a patch. The grid gives it the
density of the wash and the stroke, which is why the patch shows.

<!-- from examples/tutorial_grids.py -->
```python
def _composition_grid() -> np.ndarray:
    """Paint the composition for three hand seeds across, the name's backing wash off and on down."""
    seeds, backings = (1, 2, 3), (False, True)
    boxes, h = _layout(len(seeds), len(backings), 150, 92, 46)
    out = _desk(h)
    for r, backing in enumerate(backings):
        for c, seed in enumerate(seeds):
            x, y, w, ch = boxes[r][c]
            out[y : y + ch, x : x + w] = _composition_cell(w, ch, seed, backing=backing)
    return _labels(out, boxes, [f"seed {seed}" for seed in seeds], ["off", "on"])
```

Try changing `seeds` to `(4, 5, 6)`, and the name is written three other ways.

## Where next

You have painted each layer: paper, wash, brush, pigment, pen and hand. Next you put
them to work on real country. In [First map](../first-map.md) you paint a route round
Ambleside from recorded data, with no network, and then from a track of your own.

[The painter's order](../../explanation/the-painters-order.md#composition) explains the order the layers go down in and
when the nib lifts a backing wash.

Next: [First map](../first-map.md), a route map of Ambleside from recorded data.
