# Work a wash while it is wet

Let colour into a wet wash, make a backrun, tilt the board, lift out a light, or let ink creep into
paper that drinks.

**Before you start:** work through [Paint a watercolour](../tutorials/paint-a-watercolour/index.md).
This guide shows what changes when the water moves; it does not teach `Sheet` or `composite` again.

![Six squares of paper with a wash in each. The first is flat and grainy. The second is green with blue and rose spreading softly into it. The third is dark red with a pale middle inside a crinkled dark line. The fourth is pale at its head and dark at its foot, where it breaks out below its edge. The fifth is blue with a pale streak lifted out. The sixth is a brown band that breaks into specks at its right.](../images/how-to/wet-wash-handled.webp)

*Painted by `examples/how_to_wet_wash.py` (figure handled). What was done to each wash is lettered under it.*

## When to use it

`wash` lays a mask with an edge, a rim and grain drawn on it. It is quick, and right for a map or a
flat tint. In a `WetWash` the same marks come of water moving over the paper, so they fall where the
water went. Use it when a wash is what the picture is about: a sky, a leaf, a cloud of ink.

It is slower, and always runs at the full size, so a small proof takes as long as the print. See
[what it costs](#what-it-costs).

## Steps

1. Give the sheet a `kind`. `hot`, `cold` and `rough` are papers for watercolour; `xuan`, `washi` and
    `silk` are for ink. Then lay a wash with `fill`, which takes a mask and an amount of each pigment by
    name:

    <!-- from examples/how_to_wet_wash.py -->
    ```python
        wash = WetWash(sheet)
        wash.fill(leaf(sheet, 0.5, 0.5, 0.40, 0.40), {"sap_green": 0.35})
    ```

    An amount is about the density it dries to, 0 to 1.

2. To let colour in, `wait` a moment and fill again. The second colour spreads into the first:

    <!-- from examples/how_to_wet_wash.py -->
    ```python
        wash.wait(0.03)
        wash.fill(leaf(sheet, 0.38, 0.42, 0.11, 0.09), {"indigo": 0.6}, water=0.5)
        wash.fill(leaf(sheet, 0.66, 0.62, 0.08, 0.08), {"quinacridone_rose": 0.6}, water=0.5)
    ```

    Time is in drying times, and a full wash is dry at about 1.2. Keep `water` low for what goes into a
    wash that is already full, or its edge gives way.

3. To make a backrun, let clean water into a wash that has begun to dry. Clean water is a fill with no
    pigment, and `water=5.0` is a drop that hangs from the brush:

    <!-- from examples/how_to_wet_wash.py -->
    ```python
        wash.wait(1.0)
        wash.fill(leaf(sheet, 0.48, 0.46, 0.09, 0.08), {}, water=5.0)
    ```

    The time decides what you get:

    | `wait` before the drop | What it leaves |
    | --- | --- |
    | 0.3 to 0.4 | A pale bloom with no line |
    | 0.7 to 0.8 | A ring, with a line along part of it |
    | 1.0 | A hard, crinkled line all round |

4. To grade a wash, tilt the board. The two numbers are how steeply it falls to the right and down the
    sheet:

    <!-- from examples/how_to_wet_wash.py -->
    ```python
        wash = WetWash(sheet, tilt=(0.02, 0.25))
    ```

    | Fall | The foot, beside the head | Its edge |
    | --- | --- | --- |
    | 0.1 to 0.15 | 1.2 to 1.4 times as dark | Holds |
    | 0.25 | 1.7 times | Gives way in places |
    | 0.4 | 2 times | Runs below it |

    A little tilt also gives a large wash a direction. On a level board it has none.

5. To take a light out, wait until the wash is half dry and press a thirsty brush on it:

    <!-- from examples/how_to_wet_wash.py -->
    ```python
        wash.wait(0.6)
        wash.lift(leaf(sheet, 0.42, 0.40, 0.06, 0.20))
    ```

    It takes about half, and less of a pigment that stains.

6. Let it dry, and composite the layers over the paper:

    <!-- from examples/how_to_wet_wash.py -->
    ```python
            page[y : y + h, x : x + w] = composite(HANDLED[name](sheet).dry(), paper, COLD)
    ```

    `dry` leaves the paper bare, so what you `fill` next is a new wash. Put its layers after these.

7. Run the whole script:

    ```bash
    uv run python examples/how_to_wet_wash.py out/
    ```

    It writes `out/wet-wash-handled.png`.

## Ink on paper that drinks

`xuan` has no size, so ink creeps out of a stroke in a soft fringe. A brush makes the stroke, and the
wash takes its water and its ink by the stroke's own box:

<!-- from examples/how_to_wet_wash.py -->
```python
        soot = np.where(mark.water > 0, mark.ink, 0)
        wash.lay(water=mark.water, pigments={"pine_soot": soot}, box=mark.box)
```

![Strokes of black ink on pale paper, all with soft feathered edges. At the upper left are two dark strokes, one above the other, with a fine paler line between them. At the upper right is a broad grey stroke with darker ink spread into it in lobes. Below are seven short upright strokes, each paler and narrower in its fringe than the one before.](../images/how-to/wet-wash-ink.webp)

*Painted by `examples/how_to_wet_wash.py` (figure ink), in `pine_soot` on `xuan`.*

- A wetter dip has a wider fringe. The strokes in the lower row go from `wet=1.0` to `wet=0.2`.
- Two wet strokes laid 6 to 12 pixels apart creep toward each other and leave a soft pale line between them. Under
  about 5 pixels they merge, and strokes that touch leave no line.
- Lay the strokes made in one go as a group, and then `wait` once: a wait moves everything that is wet.
- For a dry stroke, with the paper showing through it, use `lay_strokes` and no `WetWash`.

`silk` is sized, so its edges stay crisp. Keep `wet` to 0.8 or under on it, or the edge throws small nibs.

## What it costs

On one core, for the whole wash: under a second for 200 by 200 pixels with one pigment. The table in
[ADR 0110](../decisions/0110-wet-simulation.md) has a large plate. A `wait` costs by the area that is
wet, and `dry` by the sheet and the number of pigments, so put in one wash only the pigments that meet.

## When it goes wrong

- `ValueError: a wet wash needs a sheet with a kind`: pass `kind="cold"` to `Sheet`.
- The edge of the wash bursts in lumps: there is too much water in it. Lower `water` for what you let in, or
  tilt less.
- A backrun has no line: the wash was too wet. Wait longer before the drop.
- A soft passage has a hard edge: the paper was dry. `fill` with no pigment, `wait(0.05)`, and then lay the
  colour.
- Paint seeps under `masked`: a line of masking under 5 pixels wide leaks, or 9 on rough paper.
