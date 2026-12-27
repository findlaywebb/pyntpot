---
name: paint-a-picture
description: Use when painting any finished picture with pyntpot, or making one look less like a computer drew it. Triggers include "paint me a…", "add a picture to the gallery", "make it look hand drawn", "it's too clean", "it looks like a filter", "why does this look digital", "proof this", and any new script in examples/pictures/. Load it before a style's own skill (period-data-graphics, naturalist-plates, astronomy-plates, abstract-watercolour, east-asian-ink, paint-from-svg), which holds only what is particular to that style.
---

# paint-a-picture

The first set of pictures passed every test and was rejected at a glance: "too clean and sharp, not like they'd been hand drawn". They looked right as thumbnails.

## The one principle

**A picture is judged at 1:1, beside a real one, and not by its script.** The standard is that a person who knows old prints or watercolour would take a crop for one of a scan. The script is a by-product of looking.

Which style:

| The picture | Skill |
| --- | --- |
| A chart, a diagram or a thematic map | `period-data-graphics` |
| A plant, an animal, a stone, a notebook page | `naturalist-plates` |
| The sky | `astronomy-plates` |
| No subject | `abstract-watercolour` |
| Brush and ink, woodblock | `east-asian-ink` |
| It starts from an SVG file, or from any outline to be loosened | `paint-from-svg` |
| The engine itself draws it wrong | `tune-the-paint` |

## The look loop

1. **Find one or two period works**, in the public domain, from a museum's open collection. Look at the whole and at a 1:1 crop. Write down three things a hand did there that a computer would not.
2. **Proof at a third of the size**, `pyntpot.ink.Sheet` with `scale=1/3`, until the composition is right. A picture that is dull small is dull large.
3. **Paint it at full size**: 2,400 to 3,600 pixels on the long side.
4. **Look**, whole and then at 1:1, with the period work under it:

   ```bash
   uv run python examples/look.py examples/pictures/<script>.py out/ --beside scan.jpg
   ```

   Then open both files it writes. Seven crops are cut for you: the four corners, the centre, the busiest place and the emptiest.
5. **Name the worst thing you see, fix that one thing, paint again.** Two fixes at once and you do not know which one worked. At least four rounds; stop when two running find nothing that matters.
6. **Keep a line a round**: what was wrong, what fixed it, with the number. That line is what these skills are made of.

## What gives a computer away

Regularity does, at every scale. Look for the row on the left; the cure is in the engine already.

| You see | What a hand does | Cure |
| --- | --- | --- |
| A line of one weight with round ends | Swells on the pull, thins where it runs, lifts to a point | `pyntpot.ink.Pen` through `pyntpot.ink.ink_lines`, never one width |
| A long curve in a single sweep | Pulls, lifts and nearly joins | `pull_px` and `ends_px` of `pyntpot.ink.Looseness` |
| Fill meets outline to the pixel | Misses, over here and short there | `pyntpot.ink.misfit`; give shapes that touch different seeds |
| A flat tone, or grain of one size and strength all over | Lays grain in clouds, and tires to one side | `pyntpot.ink.tint`, a call for each shape; a `body` that is an array |
| A fill with a blurred edge (reads as an airbrush) | Leaves a crisp edge with a darker rim; a broken one where the brush was dry; a soft one only where it was wet | `damp` well under 1 on the sheet, and `pool` over 0 in `pyntpot.ink.wash` |
| Dashes on a beat | Never repeats a gap | `pyntpot.ink.dashes`, `vary` over 0.1 |
| Crayon or hatching that all leans one way (reads as wood grain) | Turns the page | Another angle for each shape; `pyntpot.ink.rise_angle` where there is form |
| Pale patches of one size (reads as camouflage), speckle of one size | Makes many small and few large | Draw sizes from a long-tailed spread, not a range |
| Corners all rounded alike (a stencil) | Rounds one and overshoots the next | `pyntpot.ink.ruled` for straight runs, `corner_px` only on colour |
| Two marks that are identical | Cannot | `pyntpot.ink.vary`; a seed a mark |
| Labels on one level, one darkness, one size, in one modern hand | Fades over a dip, wanders, changes face by rank | `pyntpot.letters.inscribe` in a period face: [reference/lettering.md](reference/lettering.md) |
| Everything finished alike | Finishes the subject and leaves the rest | Choose what is left undone, and leave it |

**What lifted pictures**, once those were gone: pencil guide lines left under a title, folds and foxing, a ghost print on the facing page, a crease, a rubbed corner, a note where an observer would write one, colour that strays off its line, a passage left unfinished.

## True data

- Nothing is invented, moved for looks or left out, unless the caption says so. Read three or more values back off the finished PNG, in pixels, and compare them with the source.
- Check the licence before gathering, not after. Two that caught us: data packages under the GPL, and catalogues under CC BY-NC.
- UK coordinates in a script fail a test unless they are inside a fixture box. Read them from a file under `examples/pictures/data/`.
- Labels are right in spelling, accents, units and dates. Metric, British English, Welsh names for Welsh places.
- "After" a maker only when the work is long out of copyright. Never a real artist's signature or seal, and nothing that could pass as the original.

## Into the gallery

`examples/pictures/README.md` has the five steps and every field; follow it, not memory. What it cannot stress enough: **commit a picture once, when it is finished**. Each repaint stays in every clone for good.

## Cost

- A paint at full size takes 8 to 40 seconds; a script stays under about 90. Keep arrays `float32`.
- 5,000 strokes of 4 to 14 px through one `pyntpot.ink.ink_lines` take 1.1 seconds. Lay a crowd in one call, not one by one.
- A webp at quality 82 is 0.06 to 0.09 bytes a pixel, and dense hachures 0.19.
- Pins are the means of 16 pixel blocks, held to 1.0 level. Another processor moves them by 0.55, a density 2% stronger by 1.93, a shift of one pixel by 11.

## Gotchas

- **A proof of `pyntpot.ink.charge` or `pyntpot.ink.salt` is not the print.** Their fingers and stars fall elsewhere at another scale. Settle where they go at full size.
- **A plan had brush joints three times too big in a proof**, because full-size lengths were read as render pixels. Handed a sheet, positions and arrays are render pixels and lengths are full-size (ADR 0114). `pyntpot.ink.hatch` and `pyntpot.ink.stipple` are handed no sheet, so scale those yourself.
- **The default paper's even brown edge looks like a photo filter.** An old sheet browns in patches: `paper_edge="aged"` on `pyntpot.ink.PaperStyle`, with `paper_vignette` about 0.25 and `paper_pulp` 0.1 to 0.2 on cream. `pyntpot.ink.PAPERS` holds six toned and dark sheets made that way. Set the edge to 0 where the page has none to show. This did more for the examples here than any other one change.
- **At a `damp` of 1 a wash's edge goes soft in patches**, which blurred the end of a tint on a ruled chart. 0.25 keeps it crisp, and does not pale the wash.
- **A pencil line that is thin and pale reads as dashes.** At 1.4 px and a strength of 0.34 it had gaps of 1 to 8 px. Use 2 px, or a strength of about 0.5.
- **Tracking is in em units.** 1.6 meant as pixels spread a title off both sides of its plate; 0.08 was what was wanted.

What the engine cannot do yet, for every style, is in one place: [reference/still-to-come.md](reference/still-to-come.md). Check it before you work round a gap.
