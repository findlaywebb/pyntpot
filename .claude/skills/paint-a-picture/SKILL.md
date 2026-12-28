---
name: paint-a-picture
description: Use when painting any finished picture with pyntpot, or making one look less like a computer drew it. Triggers include "paint me a…", "add a picture to the gallery", "make it look hand drawn", "it's too clean", "it looks like a filter", "why does this look digital", "proof this", and any new script in examples/pictures/. Load it before a style's own skill (period-data-graphics, atlas-plates, naturalist-plates, astronomy-plates, abstract-watercolour, east-asian-ink, paint-from-svg), which holds only what is particular to that style.
---

# paint-a-picture

The first set of pictures passed every test and was rejected at a glance: "too clean and sharp, not like they'd been hand drawn". As thumbnails they looked right.

## The one principle

**A picture is judged at 1:1, beside a real one, and not by its script.** The standard is that a person who knows old prints or watercolour would take a crop for one of a scan.

| The picture | Skill |
| --- | --- |
| A chart, a diagram, or a map of a town or a lake | `period-data-graphics` |
| A country, a continent or the whole Earth, with figures or without | `atlas-plates` |
| A plant, an animal, a stone, a notebook page | `naturalist-plates` |
| The sky | `astronomy-plates` |
| No subject | `abstract-watercolour` |
| Brush and ink, woodblock | `east-asian-ink` |
| It starts from an SVG file or an outline | `paint-from-svg` |
| The engine itself draws it wrong | `tune-the-paint` |

## The look loop

1. **Find one or two period works**, in the public domain, from a museum's open collection. Write down three things a hand did there that a computer would not.
2. **Proof at a quarter of the size**, `pyntpot.ink.Sheet` with `scale=1/4`, until the composition is right. What is dull small is dull large. It should read from across a room.
3. **Paint it at full size**: 2,400 to 3,600 pixels on the long side.
4. **Look**, whole and then at 1:1, with the period work under it:

   ```bash
   uv run python examples/look.py examples/pictures/<script>.py out/ --beside scan.jpg
   ```

   Open both files it writes. Seven crops are cut for you.
5. **Name the worst thing you see, fix that one thing, paint again.** Four rounds or more; stop when two running find nothing that matters.
6. **Keep a line a round**: what was wrong, what fixed it, with the number.

## What gives a computer away

Regularity does, at every scale. The cures are in the engine already.

| You see | What a hand does | Cure |
| --- | --- | --- |
| A line of one weight with round ends | Swells on the pull, thins where it runs, lifts to a point | `pyntpot.ink.Pen` through `pyntpot.ink.ink_lines`, never one width |
| A long curve in a single sweep | Pulls, lifts and nearly joins | `pull_px` and `ends_px` of `pyntpot.ink.Looseness` |
| Fill meets outline to the pixel | Misses, over here and short there | `pyntpot.ink.misfit`; give shapes that touch different seeds |
| A flat tone, or grain of one size and strength all over | Lays grain in clouds, and tires to one side | `pyntpot.ink.tint`, a call for each shape; a `body` that is an array |
| A fill with a blurred edge (reads as an airbrush) | Leaves a crisp edge with a darker rim; a broken one where the brush was dry; a soft one only where it was wet | `damp` of about 0.15 on the sheet and `pool` over 0 in `pyntpot.ink.wash`, or a `pyntpot.ink.WetWash` |
| Dashes on a beat | Never repeats a gap | `pyntpot.ink.dashes`, `vary` over 0.1 |
| Crayon or hatching that all leans one way (reads as wood grain) | Turns the page | Another angle for each shape; `pyntpot.ink.rise_angle` where there is form |
| Pale patches of one size (reads as camouflage), speckle of one size | Makes many small and few large | Draw sizes from a long-tailed spread, not a range |
| Corners all rounded alike (a stencil) | Rounds one, overshoots the next | `pyntpot.ink.ruled` for straight runs, `corner_px` only on colour |
| Two marks that are identical | Cannot | `pyntpot.ink.vary`; a seed a mark |
| Labels on one level, one darkness, one size, in one modern hand | Fades over a dip, wanders, changes face by rank | `pyntpot.letters.inscribe` in a period face: [reference/lettering.md](reference/lettering.md) |
| Everything finished alike | Finishes the subject and leaves the rest | Choose what is left undone, and leave it |

**What lifted pictures** after that: pencil guide lines left under a title, folds and foxing, a ghost print on the facing page, a crease, a rubbed corner, a note where an observer would write one, colour that strays off its line, a passage left unfinished.

## True data

- Nothing is invented, moved for looks or left out, unless the caption says so. Read three or more values back off the finished PNG and compare them with the source. Check a quotation word for word.
- The edge of a query is not an edge in nature: know what the source left out before you explain a gap.
- Check the licence before gathering, not after. Two caught us: data packages under the GPL, catalogues under CC BY-NC. What is gathered already is under `examples/pictures/data/`, a directory a family, each with a README.
- UK coordinates in a script fail a test unless they are inside a fixture box. Read them from a data file.
- Labels are right in spelling, accents and dates. Metric, British English, Welsh names for Welsh places.
- "After" a maker only when the work is long out of copyright. Never a real artist's signature or seal, and nothing that could pass as the original.

## At full size, on a shared machine

- **One heavy paint at a time.** Each takes about 1 to 2.6 GB, and three at once ran the machine out of memory. That counts everyone's: read `available` in `free -g` first, and use `nice -n 10`.
- **A paint killed for memory leaves no traceback.** It just stops: `Killed`, exit code 137, or no word at all, and a wrapper or a pipe into `tail` may still exit 0. So go by the picture: is the file there, and is it new? If not, wait for memory and run it alone.
- Alone it takes 8 to 40 seconds. On a busy machine it takes several times that, and has not hung.
- Keep arrays `float32`, and crop to a small shape before `pyntpot.ink.edge_distance`. Lay a crowd in one `pyntpot.ink.ink_lines`: 5,000 strokes of 4 to 14 px take 1.1 seconds.

## Into the gallery

`examples/pictures/README.md` has the steps in full. In short, once the look loop is done:

1. **Entry**: a `[[picture]]` at the end of its family's `.toml`, with `script`, `title`, `alt`, `how` and `label`, the one line under it on the wall, and `data` and `reads` if it shows data.
2. **Merge first.** Bring in the newest engine, and look once more.
3. **Pin**: `PYTHONPATH=tests uv run python tests/golden/make_pictures.py <script>`. It paints at full size and writes the picture, its thumbnail, the block means it is pinned by, and the gallery's pages.
4. **Hang it**: with nothing more it hangs last in its room. Give it a wall in the family's `hang` if it deserves one, and a detail only where the sheet is better pixel for pixel than whole. The README says how.
5. **Check** with the tests the README names, and commit it all together.

**Pin last, on the merged engine.** A picture painted on a branch and pinned there is a picture of an engine that nobody has. One plate had to be painted again on the finished package. And **commit a picture once**: each repaint stays in every clone for good. At quality 82 a webp is 0.06 to 0.09 bytes a pixel, and a sheet full of fine strokes 0.31.
The scripts there are the best worked examples. `how` in a family's `.toml` says how each was painted, and each style's skill says which to read for what.

## Gotchas

- **A proof of `pyntpot.ink.charge` or `pyntpot.ink.salt` is not the print**: their fingers and stars fall elsewhere at another scale. Nor is any proof, if composition and grain share a generator. A proof with a `pyntpot.ink.WetWash` in it is, and costs what the print costs.
- **Brush joints came out three times too big in a proof**. Handed a sheet, positions and arrays are render pixels and lengths are full-size (ADR 0114). `pyntpot.ink.hatch` and `pyntpot.ink.stipple` are handed no sheet, so scale those yourself.
- **The default paper's even brown edge looks like a photo filter.** An old sheet browns in patches: `paper_edge="aged"` on `pyntpot.ink.PaperStyle`, `paper_vignette` about 0.25, `paper_pulp` 0.1 to 0.2 on cream. `pyntpot.ink.PAPERS` holds six toned and dark sheets made that way. Set the vignette to 0 where the page has no edge to show.
- **A pencil line both thin and pale can read as dashes.** Make it 2 px wide, or 0.5 strong.
- **Rough bark was cut off flat** where it left the window its shape was painted in. Leave room round it.
- **Tracking is in em units.** 1.6 meant as pixels spread a title off both sides of its plate; 0.08 was what was wanted.

What the engine cannot do yet is in one place: [reference/still-to-come.md](reference/still-to-come.md).
