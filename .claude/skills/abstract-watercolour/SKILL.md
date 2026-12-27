---
name: abstract-watercolour
description: Use when painting a picture with no subject - colour fields, pours, soak-stain, marbling, grids, discs, drips, wet in wet - where composition and paint are all there is. Triggers include "abstract", "just colour", "after Klee", "Rothko-like fields", "like Hilma af Klint", "generative art but painted", "marbled paper", "suminagashi", "something for the wall", "make the paint do the work". Not for a pattern behind data or a map.
---

# abstract-watercolour

Load `paint-a-picture` first.

## The one principle

**One idea, and one place where it happens.** With no subject to carry it, an even picture is wallpaper. Decide what the event is (two colours meet, a form runs off the sheet, one edge dissolves) and where; everything else is quieter than that.

## Compose before you paint

At a quarter of the size, in flat tones, answer:

- **Where is the event?** Not in the middle.
- **What is the largest shape, and does it leave the sheet?** Shapes that all fit inside, with a margin round each, read as specimens.
- **Is there a light, a dark and a rest?** The rest is bare paper, and it is a shape too. Squint: three tones, not seven.
- **How many sizes?** One very large, one middling, one small. Not five alike.
- **What breaks the rule?** One hard edge among soft ones, one dry mark among wet.

Two or three pigments. One that stains beside one that settles is worth more than a fourth hue.

## Let water decide the tone

Work in a `pyntpot.ink.WetWash`, on a `pyntpot.ink.Sheet` with a `kind` of `hot`, `cold` or `rough`, in the order a hand works:

1. Wet the paper where edges are to be soft: `fill` with no pigment, then `wait(0.05)`. An edge laid on dry paper is crisp, with a dark rim. One shape can have both.
2. `fill` each mask with pigments by name. Tone is where the water went, not a border: give an array from `pyntpot.ink.ramp`, or `tilt` the board.
3. Drop the third colour in while both are wet, only where they meet. When it is half dry, let clean water in for a backrun, or `lift` a light out.
4. `dry` gives layers, for one `pyntpot.ink.composite` with those of any `pyntpot.ink.wash`. What is laid after it is a glaze.

Lay a group of marks, then wait once. How much water, how long, how steep, and **what it does not do**: `tune-the-paint/reference/wet-simulation.md`. A backrun can be the event: let the water in at a `wait` of 1.0 for a hard crinkled line, or of 0.35 for a bloom with none. A proof costs what the print costs, so compose in flat tones first. A dry mark is a `pyntpot.ink.BrushStroke` with a `split` of 0.85 and a `wet` of 0.4, through `pyntpot.ink.lay_strokes`. Broken white is wax: `pyntpot.ink.resist` at a `grip` of about a half.

## Worked examples

`scripts/three_pours.py OUT`, 680 pixels wide in about five seconds: all four steps and a dry stroke. Weak points: the backrun is a pale hole with hardly a ring, and the blue is grained alike all over. In the gallery: `examples/pictures/colour_beginning.py`, a whole sky wet at once; `examples/pictures/colour_for_every_year.py`, hundreds of small dabs in one `WetWash`, a pixel or two apart, that run together only where they touch, and a row left bare for the years to come; `examples/pictures/crackled_glaze.py`, where one piece that drinks the dark is the event; `examples/pictures/magic_squares.py`, `examples/pictures/broken_discs.py`: patches, each with its own brush; `examples/pictures/marbled_endpaper.py`, `examples/pictures/ink_in_water.py`: marbling, every pixel traced back to its drop; `examples/pictures/floor_rubbing.py`, `examples/pictures/attractor_drypoint.py`: a crayon and a needle. Sizes of these marks: [reference/hand-marks.md](reference/hand-marks.md).

## Gotchas

- **A colour that was rich in the proof was an even slab at full size.** Put the second colour back in while the first is wet.
- **Lines ruled across a wet passage bled.** Mask the wet part, and paint the lines last, at a `water` of 0.4 to 0.45.
- **The first try was three blobs, each whole, each in its own space.** It passed every rule about edges and was dull.
- **Living and recent artists are in copyright.** Klee (died 1940) and af Klint (1944) are out; Delaunay (1979), Martin (2004) and Rothko (1970) are not. Take a way of working from them, not a picture.
