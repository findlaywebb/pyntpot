---
name: paint-from-svg
description: Use when a picture starts from an SVG or any vector outline and should come out drawn and painted, or when shapes and lines need loosening, varying or warping. Triggers include "paint this SVG", "trace this logo in watercolour", "make the vector look hand drawn", "perturb the outline", "forty leaves that aren't identical", "colour outside the lines", "hatch it along the veins", "wobble", "read_svg says … is not supported". Covers read_svg, redraw, vary, warp, Recipe and Handling.
---

# paint-from-svg

Load `paint-a-picture` first. `docs/how-to/redraw-and-paint-a-drawing.md` is the walk through a recipe, with two finished ones in `examples/drawings/`: start from the nearer of them, `tortoiseshell.toml` or `dog-rose.toml`. `docs/how-to/paint-an-svg-drawing.md` covers the plain way, and each of the reader's refusals with what to do about it.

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
| The same, in a file beside the drawing | `pyntpot.ink.read_recipe`, or `pyntpot drawing FILE --recipe FILE`. The keys are the field names |
| The layers, to put under or over your own | `pyntpot.ink.drawing_layers`; `pyntpot.ink.paint_by_recipe` gives the finished page |
| A shape from a program's points, or from a mask | `pyntpot.ink.Shape.from_points`, `pyntpot.ink.Shape.from_mask` |
| The drawing kept as an SVG, for an editor or for the next run | `pyntpot.ink.write_svg` |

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

- **Colour**: name a `pigment` for what matters. Where none is named the part takes the drawing's own colours, each as a thin wash: a pale pink is a little rose, and white is bare paper. That suits a gradient, such as a petal pale at its foot.
- **Tone**: `body` as a pair, and `toward_deg`, so that no fill is flat. `body_varies` of 0.1 to 0.4, so that no two leaves are one green. A mix is a mapping of pigment to such a pair: green at the top, sienna at the foot.
- **Hatching that follows form**: `follow=".vein"`, or `angle_deg=np.degrees(rise_angle(field))` from `pyntpot.ink.rise_angle`.
- **Where two fills meet**: `gap_px` is set on the far one. It starts at -1, so that they just run together. Give 0.5 to 1 for a thread of white paper, and -2 or so to a ground that dark spots were painted over. `line_gap_px` is the same for a stroke.
- **Edges**: a wash stops within 1.5 px and dries darker at its rim. `damp` of 1 or more softens it, for a part and not for the picture.
- **Colours that mingle**: `fill="wet"` on every part of one thing. They share one sheet of water, so a spot bleeds into its wing and a petal's rose thins to its foot, while the edge of the thing stays hard. The thing is the innermost `g`. `wait` is counted from its first part: 0.9 for a spot with a soft edge, 0.2 for a cloud, and over 1.2 it is dry. Leave blues and whites out of it, as `"wash"`. Of all the settings this does most to make a vector look painted, and it takes about half as long again.
- **Pale lines on a dark fill**: an `ink` that covers, such as `naples_yellow`. A glaze does not show there.
- **Something left unfinished**: `body=0`, `brush="pencil"`, `ink="#5f5750"`, `width=1.6`, `open_width=0.6`, on a class of its own, which a `use` can have. One wing or two leaves in pencil do more for a plate than any texture.
- **Veins finer than their outline**: `open_width` under 1.
- **Hatching over a wash**: two recipes with the same looseness, variation and seed, so that both lay the same shapes. In the second, `body=0` for what is not hatched and `stroke="none"` everywhere. Lay both sets of `pyntpot.ink.drawing_layers`.
- **Something the recipe cannot say**: a function as `fill` or `stroke`. A fill is handed `(cover, {pigment: strength}, sheet, seed)`, all its pigments at once, and returns a density for each. It gets a window of the plate, not the whole of it, so it may not use absolute places.

## Worked example

`scripts/fell_by_recipe.py OUT` paints `examples/drawings/fell.svg` twice, side by side, in about six seconds: plainly, and by a recipe with graded mixes, hatching that follows the wall, stippled trees that differ, and a pencilled wall. Put your own file and classes in. Its weak point: the outlines of the smallest trees stray too far for their size.

## Look before you paint large

Proof at a third: `scale=1/3`, with the size, the margin and the `tolerance` of `pyntpot.ink.read_svg` multiplied by it too. If one of them is left out, or a side does not come out whole, the leaves of the proof are not the leaves of the print. Then look at it at 1:1 for these:

1. Does any line cross a shape that is in front of it? That fill is translucent in the drawing.
2. Are both halves of a mirrored thing the same? Add `warp_px`, and `vary` on what lies on it.
3. Is every part of one kind the same colour? Add `body_varies`.
4. Is a small part torn? Give it a looseness of its own.
5. Is anything left for the eye to finish? Leave one part in pencil.

## Gotchas

- **A fill with any transparency hides nothing.** A gradient with a `stop-opacity` let the stem show through a flower. Say it with a pale opaque colour: it is laid thin all the same.
- **A white line vanished**: white is bare paper. Name `chinese_white`.
- **A thorn or a sepal stood off its stem.** A stroke lies over every fill, so draw such a part with its foot inside the stem, and its outline as an open line with no foot.
- **`loose_line` in a later entry replaces the whole table**, not one number in it. What it leaves out is 0.

- **Fill and outline parted company** when a drawing went through `pyntpot.ink.redraw` first and a recipe after. Put the looseness in the recipe.
- **One looseness for the whole drawing rounds every corner alike**, and it reads as cut from a stencil. `corner_px` belongs on the colour; leave the pen's corners sharp.
- **Looseness is in full-size pixels and does not know how big the thing is.** What suited the fell wrecked trees 30 px across. Give small parts an entry of their own.
- **Cells that touch came apart under `vary`.** Use `warp`, with `share_edges`.
