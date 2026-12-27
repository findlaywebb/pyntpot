# The wet simulation: numbers and limits

`pyntpot.ink.WetWash`, on a sheet with a `kind` (ADR 0110). Times are in drying times: a full wash is dry at about 1.2. Its tests are in `tests/unit/ink/test_wet_wash_looks.py` and `tests/unit/ink/test_wet_fronts.py`; the guide for a painter is `docs/how-to/work-a-wash-while-it-is-wet.md`.

## How to handle it

| To get | Do |
| --- | --- |
| A full wash; a quick dark stroke; a hanging drop | `water` of 1; about 0.5; 5 or 6 |
| A soft edge | `fill` with clean water, `wait(0.05)`, then the colour. It fades over about 19 px, where on dry paper it takes 1 |
| Two strokes that mingle | `wait` 0.02 to 0.05 between them |
| A fine pale line between two wet strokes, on xuan | Lay them 6 to 12 px apart, with no `wait`. Under about 5 px they merge |
| Two that cross with a crisp edge | `wait` 6, or `dry` and lay a second wash |
| A backrun | Clean water of 5 after a `wait`: of 0.35 for a pale bloom with no line, of 0.75 for a ring with a line along part of it, of 1.0 for a hard crinkled line. The wash is dry at about 1.2. A drop of 0.5 hardly shows |
| Colour dropped into a wet wash | `water` of 0.5 in the `fill`. With more its edge bursts |
| A large sky | `tilt=(0.02, 0.07)` and `water` 1.2. At (0.03, 0.12) and 1.5 it went to lumps like cotton wool |
| A light in a wet sky | Thin the paint towards it, then lift only its heart, in four light touches, each followed by clean water at half the lift's strength |
| A light lifted out | `wait` 0.6, then `lift`. More of a stain is left than of ultramarine |
| A graded wash | `tilt` of 0.1 to 0.15: the foot is 1.2 to 1.4 times the head. A large wash on a level board has no direction, so tilt it a little |
| A bead at the foot, and runs below it | `tilt` of 0.25 to 0.4: the edge gives way, and the foot is 1.7 to 2 times the head |
| Paper kept white | `masked`, when the wash is made. Water seeps through a line of it under 5 px wide, or 9 on rough paper |

`fill_paths` gives the strokes a hand would fill an area with; `brush_mark` gives a stroke's water and ink for `lay`.

## What it costs

A 200 by 200 sheet with one pigment takes 0.7 seconds of processor time in all. One of 3,000 by 2,200 with ten marks in five pigments takes 85, a third of it to let it dry and a quarter in `dry`, and peaks at 1.4 GB. Both were taken on a busy machine. The same at a `scale` of 1/3 takes as long: the film always runs at full size. A `wait` costs by the area that is wet, `dry` by the sheet and the number of pigments. So put in one wash only the pigments that meet.

A small sheet makes more of broken lines and spills than the print has. Judge those on a crop at full scale, 25 to 85 seconds each.

## What it does not do

- **Very wet strokes on silk throw small nibs at the edge.** Keep `wet` to 0.8 or under in a `pyntpot.ink.Dip`.
- **No drybrush of a tuft.** For a stroke with the paper showing through it, use `pyntpot.ink.lay_strokes`.
- **No slow drift of tone on a level board.** A large wash has quiet stretches and rough ones, and its tone stays level. Tilt it, or give the amount as an array.
- **A small patch that dries long after what is round it keeps a line about it**, wanted or not. Lifts followed by clean water make them.
- **A wet stroke does not push another away.** The pale line between two on xuan is the gap both creep into; strokes that touch leave none, where on real xuan they do.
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

## What went wrong in tuning it

- **The rate was past its stable limit for hours of work, and it read as a look.** A level film rang from cell to cell. That was taken for mottle in flat washes, for curdling on xuan and for slow drops, and each was tuned apart. The rate times the ease of the paper stays under a half: `test_a_level_film_lies_still`. When three looks are wrong at once, plot one row of the water before touching any of them.
- **A mark stayed where it was when the wash was made wetter or timed otherwise.** It came from the sheet's own unevenness: change the seed, not the water.
- **An unevenness at full strength everywhere reads as a filter**, whatever its size. Let its strength come and go over ten times that size.
- **A crisp line on raw paper is always a fault.** Seams and fronts are for sized paper.
- **Take terms out one at a time and measure** before believing which one makes a mark: two good guesses at the mottle, `ease` and `cluster`, made no difference to it.
