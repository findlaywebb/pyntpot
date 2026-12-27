# ink

::: pyntpot.ink
    options:
      show_root_heading: false
      members: false

## Paper and geometry

::: pyntpot.ink.Sheet

::: pyntpot.ink.Canvas

::: pyntpot.ink.Point

::: pyntpot.ink.Box

## Marks and washes

::: pyntpot.ink.Brush

::: pyntpot.ink.stamp

::: pyntpot.ink.stamp_along

::: pyntpot.ink.Along

::: pyntpot.ink.hatch

::: pyntpot.ink.hatch_rows

::: pyntpot.ink.HatchedRows

::: pyntpot.ink.Light

::: pyntpot.ink.ink_lines

::: pyntpot.ink.wash

::: pyntpot.ink.composite

::: pyntpot.ink.WashOptions

::: pyntpot.ink.Flow

::: pyntpot.ink.Blooms

::: pyntpot.ink.charge

::: pyntpot.ink.wash_cells

::: pyntpot.ink.separated

::: pyntpot.ink.fluid_modulate

::: pyntpot.ink.salt

::: pyntpot.ink.resist

::: pyntpot.ink.spatter

## Washes worked wet

::: pyntpot.ink.WetWash

::: pyntpot.ink.BEHAVIOURS

::: pyntpot.ink.Behaviour

::: pyntpot.ink.fill_paths

## Chalk and pastel

::: pyntpot.ink.pastel

## Masks and fields

::: pyntpot.ink.filled

::: pyntpot.ink.blurred

::: pyntpot.ink.ramp

::: pyntpot.ink.resized

::: pyntpot.ink.edge_distance

::: pyntpot.ink.line_distances

::: pyntpot.ink.LineDistances

::: pyntpot.ink.rise_angle

## A chart's lines, tints and borders

These give what a draughtsman or an engraver would have drawn. Words beside them are
[`axis`, `scale_bar` and `leader`](letters.md#lines-with-words-on-them).

::: pyntpot.ink.Pen

::: pyntpot.ink.ruled

::: pyntpot.ink.dashes

::: pyntpot.ink.stipple

::: pyntpot.ink.grid_lines

::: pyntpot.ink.box_lines

::: pyntpot.ink.brace

::: pyntpot.ink.arrow

::: pyntpot.ink.engraved_border

::: pyntpot.ink.tint

::: pyntpot.ink.TintKind

::: pyntpot.ink.misfit

::: pyntpot.ink.hand_colour

## Chinese and Japanese ink

A soft brush is pressed, leaned and lifted as it goes, and runs dry. `lay_strokes` lays its strokes as one
density, for a pigment such as `pine_soot`.

::: pyntpot.ink.Tuft

::: pyntpot.ink.Dip

::: pyntpot.ink.BrushStroke

::: pyntpot.ink.lay_strokes

::: pyntpot.ink.brush_mark

::: pyntpot.ink.BrushMark

::: pyntpot.ink.INK_TONES

## Printing from a block of wood

A print is flat shapes, one block a colour, and its line is a block too. Cut each mark with `cut_block`, print it with
`print_block`, each block with an `Impression` and a `seed` of its own, and give the densities to `composite`, pale colours first.

::: pyntpot.ink.cut_block

::: pyntpot.ink.print_block

::: pyntpot.ink.Impression

::: pyntpot.ink.wood_grain

::: pyntpot.ink.bokashi

::: pyntpot.ink.emboss

## Building a mark and reading it back

::: pyntpot.ink.BrushStyle

::: pyntpot.ink.brush_from_id

::: pyntpot.ink.brush_ids

::: pyntpot.ink.ink_aux

::: pyntpot.ink.ink_density

::: pyntpot.ink.pigment_densities

## Colour and pigment

::: pyntpot.ink.Colour

::: pyntpot.ink.Pigment

::: pyntpot.ink.PigmentRegistry

::: pyntpot.ink.PIGMENT_REGISTRY

::: pyntpot.ink.pigment

::: pyntpot.ink.PIGMENTS

::: pyntpot.ink.TRANSPARENCY

::: pyntpot.ink.PAINTERS_PIGMENTS

::: pyntpot.ink.PAINTERS_TRANSPARENCY

::: pyntpot.ink.rgb

::: pyntpot.ink.PigmentLayer

::: pyntpot.ink.PaperStyle

::: pyntpot.ink.WashStyle

## Making and keeping an image

::: pyntpot.ink.paper_plate

::: pyntpot.ink.PAPERS

::: pyntpot.ink.save_image

## Line effects

::: pyntpot.ink.casing

::: pyntpot.ink.glow

::: pyntpot.ink.shadow

::: pyntpot.ink.Casing

::: pyntpot.ink.Glow

::: pyntpot.ink.Shadow

::: pyntpot.ink.pen_casing

::: pyntpot.ink.PenCasing

::: pyntpot.ink.reserve

::: pyntpot.ink.Reserve

## Drawings

::: pyntpot.ink.read_svg

::: pyntpot.ink.Shape

::: pyntpot.ink.Gradient

::: pyntpot.ink.paint_drawing

::: pyntpot.ink.write_svg

::: pyntpot.ink.placed

::: pyntpot.ink.select

::: pyntpot.ink.Selector

::: pyntpot.ink.Group

## Drawing it again by hand

::: pyntpot.ink.redraw_line

::: pyntpot.ink.redraw

::: pyntpot.ink.Looseness

::: pyntpot.ink.LineChange

::: pyntpot.ink.vary

::: pyntpot.ink.Variation

::: pyntpot.ink.warp

## Painting it by a recipe

::: pyntpot.ink.Recipe

::: pyntpot.ink.Handling

::: pyntpot.ink.Grade

::: pyntpot.ink.LayFill

::: pyntpot.ink.LayStroke

::: pyntpot.ink.read_recipe

::: pyntpot.ink.paint_by_recipe

::: pyntpot.ink.drawing_layers
