---
name: abstract-watercolour
description: Use when painting a picture with no subject - colour fields, pours, soak-stain, marbling, grids, discs, drips, wet in wet - where composition and paint are all there is. Triggers include "abstract", "just colour", "after Klee", "Rothko-like fields", "like Hilma af Klint", "generative art but painted", "marbled paper", "suminagashi", "something for the wall", "make the paint do the work". Not for a pattern behind data or a map.
---

# abstract-watercolour

Load `paint-a-picture` first.

## The one principle

**One idea, and one place where it happens.** With no subject to carry it, an even picture is wallpaper. Decide what the event is (two colours meet, a form runs off the sheet, one edge dissolves) and where; everything else is quieter than that.

## Compose before you paint

At a third of the size, in flat tones, answer:

- **Where is the event?** Not in the middle.
- **What is the largest shape, and does it leave the sheet?** Shapes that all fit inside, with a margin round each, read as specimens.
- **Is there a light, a dark and a rest?** The rest is bare paper, and it is a shape too. Squint: three tones, not seven.
- **How many sizes?** One very large, one middling, one small. Not five alike.
- **What breaks the rule?** One hard edge among soft ones, one dry mark among wet.

Two or three pigments. A staining one and a granulating one behave differently, and that difference is worth more than a fourth hue.

## Let the paint decide the tone

- Tone follows where the water went, not the outline. Pass `body` of `pyntpot.ink.wash` as an array, from `pyntpot.ink.ramp`, and let it fall across the shape and not from its edge.
- Where two washes are wet together, and only there, drop the third colour in: `pyntpot.ink.charge` with `wet` the product of the two masks, blurred.
- An edge is a decision. Crisp and soft on one shape: `damp` on `pyntpot.ink.Sheet` for all of it, `bleed_px` and `rim_px` of `pyntpot.ink.WashOptions` for one.
- Granulation is per wash: `gran` about 0.5 for a pigment that settles, 0.12 for one that stains.
- Broken white is wax: `pyntpot.ink.resist` at a `grip` of about a half.
- A dry stroke is one of the driest treatments from `pyntpot.ink.brush_from_id`, rows 4 and 7, at 20 px or more; a stroke of 4 hides what a treatment does.

How water, waiting and tilt behave is being rebuilt; the first numbers are in `tune-the-paint/reference/wet-simulation.md`.

## Worked example

`scripts/three_pours.py OUT`, 680 pixels wide in about four seconds. It is an exercise and not a finished picture. The second try was better than the first for two reasons only: the blue was made to leave the sheet on two sides, and its tone made to fall from corner to corner. Its weak points: the blue's edge is blurred all round, where it should be crisp with a rim and soft in one place only; the ochre is too even; the dry stroke is a separate thing laid on top.

## Gotchas

- **The first try was three blobs, each whole, each in its own space.** It passed every rule about edges and was dull. See "largest shape".
- **Pale patches of one size turned a field into camouflage**, and dry-brush speckle of one size into noise.
- **Living and recent artists are in copyright.** Klee (died 1940) and af Klint (1944) are out; Delaunay (1979), Martin (2004) and Rothko (1970) are not. Take a way of working from them, not a picture, and title it for what it is.
