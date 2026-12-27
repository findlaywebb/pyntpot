---
name: paint-from-svg
description: Use when a picture starts from an SVG or any vector outline and should come out drawn and painted, or when shapes and lines need loosening, varying or warping. Triggers include "paint this SVG", "trace this logo in watercolour", "make the vector look hand drawn", "perturb the outline", "forty leaves that aren't identical", "colour outside the lines", "hatch it along the veins", "wobble", "read_svg says … is not supported". Covers read_svg, redraw, vary, warp, Recipe and Handling.
---

# paint-from-svg

Load `paint-a-picture` first. `docs/how-to/paint-an-svg-drawing.md` covers the plain way, and each of the reader's refusals with what to do about it.

## The one principle

**Let the pen and the colour stray separately.** A filter moves both together, and the eye sees a wobbly vector. A hand draws the outline once and colours it later, so they agree in some places and miss in others. In code: `loose_line` and `loose_colour` are two different settings with two different scales, never one.

## Which tool

| You want | Use |
| --- | --- |
| The line drawn again by a hand | `pyntpot.ink.redraw_line` for points, `pyntpot.ink.redraw` for shapes, with a `pyntpot.ink.Looseness` |
| Copies that are not copies | `pyntpot.ink.placed` with a `group`, then `pyntpot.ink.vary` with a `pyntpot.ink.Variation` |
| Everything shifted together, so that what touches still touches | `pyntpot.ink.warp` |
| Cells or petals that share a border, drawn once | `share_edges=True` on `pyntpot.ink.redraw` or `pyntpot.ink.Recipe`. Not `vary`, which pulls them apart |
| Each part painted its own way | A `pyntpot.ink.Recipe` of `pyntpot.ink.Handling`, by class or id |
| The layers, to put under or over your own | `pyntpot.ink.drawing_layers`; `pyntpot.ink.paint_by_recipe` gives the finished page |
| A shape from a program's points | `pyntpot.ink.Shape.from_points` |

`vary` picks a whole group, so that a leaf keeps its veins; on `"*"` each shape goes its own way. `warp` refuses more than a fifteenth of its cell: widen the cell.

How loose is loose enough: [reference/looseness.md](reference/looseness.md).

## Prepare the file

- Give each kind of part a `class` (`vein`, `petal`), and each whole thing (a leaf with its veins) a `g` with one. Everything after this is said by class.
- Order shapes back to front. The reader keeps the file's order, and a fill is laid round what is in front of it, and in a recipe a stroke stops there too.
- Give an open line `fill="none"`. SVG fills a path that names no fill in black, even an open one.
- Text must be outlines, or better, left out and lettered with `pyntpot.letters.inscribe`.

The reader takes paths, basic shapes, `use`, `style` rules for a tag, class or id, opacity, gradients on fills and dashes. It refuses, naming the file and the line: text, images, clips, masks, filters, patterns, markers, gradients on strokes, and units other than px. It never leaves a thing out in silence. If it refuses, change the file.

## Write a recipe

`"*"` first, for what is true of every part; exceptions after it. A later entry wins field by field, so an exception says only what differs.

- **Tone**: `body` as a pair, and `toward_deg`, so that no fill is flat. A mix is a mapping of pigment to such a pair: green at the top, sienna at the foot.
- **Hatching that follows form**: `follow=".vein"`, or `angle_deg=np.degrees(rise_angle(field))` from `pyntpot.ink.rise_angle`.
- **A sliver of dry paper** between two fills: `gap_px` of about 1. Under 0 the two run into each other and are darker where they meet. `line_gap_px` is the same for a stroke.
- **Veins finer than their outline**: `open_width` under 1.
- **Hatching over a wash**: two recipes with the same looseness, variation and seed, so that both lay the same shapes. In the second, `body=0` for what is not hatched and `stroke="none"` everywhere. Lay both sets of `pyntpot.ink.drawing_layers`.
- **Something the recipe cannot say**: a function as `fill` or `stroke`. It is handed a window of the plate, not the whole of it, so it may not use absolute places.

## Worked example

`scripts/fell_by_recipe.py OUT` paints `examples/drawings/fell.svg` twice, side by side, in about six seconds: plainly, and by a recipe with graded mixes, hatching that follows the wall, stippled trees that differ, and a pencilled wall. Put your own file and classes in. Its weak point: the outlines of the smallest trees stray too far for their size.

## Gotchas

- **Fill and outline parted company** when a drawing went through `pyntpot.ink.redraw` first and a recipe after. Put the looseness in the recipe.
- **One looseness for the whole drawing rounds every corner alike**, and it reads as cut from a stencil. `corner_px` belongs on the colour; leave the pen's corners sharp.
- **Looseness is in full-size pixels and does not know how big the thing is.** What suited the fell wrecked trees 30 px across. Give small parts an entry of their own.
- **Cells that touch came apart under `vary`.** Use `warp`, with `share_edges`.

Recipes in a file, and writing an SVG back, are in `paint-a-picture/reference/still-to-come.md`.
