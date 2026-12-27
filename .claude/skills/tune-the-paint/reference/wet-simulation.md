# The wet simulation: numbers and limits

`pyntpot.ink.WetWash`, on a sheet with a `kind` (ADR 0110). Times are in drying times: 1 dries a full wash. The numbers are for the package at `7efddaca`; its tests are in `tests/unit/ink/test_wet_wash_looks.py`.

## How to handle it

| To get | Do |
| --- | --- |
| A full wash; a quick dark stroke; a hanging drop | `water` of 1; about 0.5; 5 or 6 |
| A soft edge | `fill` with clean water, `wait(0.05)`, then the colour. It runs over five times as wide as on dry paper |
| Two strokes that mingle | `wait` 0.02 to 0.05 between them |
| Two that cross with a crisp edge | `wait` 6, or `dry` and lay a second wash |
| A backrun | `wait` 0.4 to 0.7, then clean water of 5. The later the drop, the steeper its ring. A drop of 0.5 hardly shows |
| A light lifted out | `wait` 0.6, then `lift`. More of a stain is left than of ultramarine |
| A graded wash | `tilt` of 0.1 to 0.15: the foot is 1.5 to 1.8 times the head |
| A bead at the foot, and runs below it | `tilt` of 0.25 to 0.4: the edge gives way, and the foot is 2.4 to 3 times the head |
| Paper kept white | `masked`, when the wash is made. Water seeps through a line of it under 5 px wide, or 9 on rough paper |

`fill_paths` gives the strokes a hand would fill an area with; `brush_mark` gives a stroke's water and ink for `lay`.

## What it costs

A sheet of 660 by 540 with one pigment takes 1.5 seconds of processor time, and with four 6.5, most of it in `dry`. The same at a `scale` of 1/3 takes as long: the film always runs at full size. A `wait` costs by the area that is wet, `dry` by the sheet and the number of pigments. So put in one wash only the pigments that meet.

## What it does not do

- **A backrun's front is broad and soft**, a ring and not a thin feathered line.
- **On xuan and silk a narrow stroke loses its shape.** Strokes 14 to 34 px wide came out as felt on xuan and knobbled on silk. Lay strokes with `pyntpot.ink.lay_strokes`, and keep the film for washes.
- **Silk and washi dry with a dotted edge**, and the edge of a loaded brush is jagged too evenly on every kind.
- **A drop let into a wet wash is a soft lobed cloud**, not fine fingers.
- **Granulation is strong, and of one size**: ultramarine at a density over about 0.5 looks like leather from close by.
- **A side of a mask that is level or upright dries dead straight in places.** Draw the outline by hand.
- It feels nothing another function painted: a `wash` under it neither wets it nor bleeds.

## What real sheets show

From six scans of watercolours at 3,400 px across, to tune toward:

- An edge is broken by the paper's bumps, 5 to 12 px across: clean where the brush was loaded, lacy where it was dragged.
- A drying line is 1 to 2 px wide, low in contrast, and comes and goes along the edge.
- Staining pigments lie almost flat. Only the granulating ones mottle, at 3 to 6 px.
- Tone changes over the width of a brush, and not of a pixel.
