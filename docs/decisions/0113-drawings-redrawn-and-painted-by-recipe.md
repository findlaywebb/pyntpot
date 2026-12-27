# 0113 — Drawings redrawn, varied, placed and painted by recipe

Status: accepted

No issue. Follows spec 030. Amends 0068 (`pyntpot.ink` gains names; none is removed or renamed), 0087 and 0101.

## Context

`read_svg` gave a drawing's outlines as the file had them, and `paint_drawing` painted them one way. A vector's
curves are perfect, its copies are identical, its colour fills its outline to the pixel, and no hand draws so. A
picture that wanted a looser line wrote its own noise, and each picture wrote it differently.

## Decision

- **Shapes in, shapes out.** Everything that loosens a drawing takes `Shape`s and gives `Shape`s back, so it runs before
  any painter. `redraw_line`, `vary` and `warp` take plain points as well.
- **Each fault of a hand is a setting of its own**, 0 until it is set, in full-size pixels or a share: `Looseness` for a
  line, `Variation` for a whole thing. Amounts of stray are root mean squares; the rest are what they say.
- **One field.** Sway, tremor, warp and form are one cubic B-spline over hashed lattice values. It is a function of place
  and seed, so nothing depends on what is drawn beside it, and its slope is bounded, so `warp` can refuse the amount at
  which a drawing would fold.
- **Line and colour are redrawn apart**, from streams of their own, and a shape with both comes back as two. The rings of one fill
  stray in one field, so a hole keeps its place. With `share_edges` every fill does, and each border is cut out once where lines
  meet, so mosaics and maps stay closed.
- **A thing is a `Group`.** `placed` gives each copy groups of its own, and `select` finds whole groups, so forty leaves vary as
  forty leaves and not as eighty blades and ribs. A group's number is worked out from where it is, so there is no counter.
- **A selector is a class, an id, `*`, a list of them or a function.** No combinators: a `Shape` does not know its element.
- `Shape` moved to `ink/shapes.py`. Its public name is the same.
- **A recipe is a style sheet for paint.** `Recipe.parts` maps a selector to a `Handling`, read from the top, a later
  entry changing only what it names. Every field starts at None, which says nothing, so an entry can be one word long. What
  no entry says is the plain way: a wash, a pointed pen, the shape's own colours. A colour is matched as a thin wash of a pigment, not at full strength as
  `paint_drawing` has it, so pink is a little rose and white is bare paper.
- **A recipe moves, redraws and paints, in that order, at full size**, and only then is brought to the sheet's scale, so a
  proof has the strokes of the print.
- **Nothing shows through what lies in front of it**, strokes included, as a painter reserves the petal and stops the stem at
  its edge. A stroke stops at the *outline*, as redrawn, not at the edge of the colour, which has gone its own way; the length
  of the gap or the overlap is the caller's (`line_gap_px`, `gap_px`). It is inked whole and then masked, so it meets the
  petal at full width, and one that only follows an edge is left alone, or borders that two shapes share would be cut
  down their length. `fill-opacity` under 1 is how a drawing says it is glass. `paint_drawing` still inks over every wash.
- **Hatching follows the drawing's own lines.** `Handling.follow` is a selector: the strokes run as the lines it picks do, the
  nearest counting most. `angle_deg` takes an array for a direction that comes from a field.
- **A recipe's wash is crisp.** `wash` is paint on damp paper: it is softened by up to 4.4 pixels wherever its sheet is damp, which
  a sheet is unless it is told otherwise, and beside a pen line that reads as out of focus. A recipe's wash stops where the brush did,
  wanders a pixel or two, less where the shape is narrow, and dries darker at its rim (`crisp_washing.py`). `Handling.damp`
  softens it for a part. `wash` itself is untouched.
- **A fill or a stroke may be a function**, given a window of the plate. A fill gets all its part's pigments at once, for
  wet paint mixes: a simulation of water goes here. What this package does not do is then a few lines of the caller's and not
  a fork of the painter.
- **The reader takes what drawing programs write:** `use` and `symbol`, `style` elements, opacity, gradients on fills, dashes and
  caps. It keeps the file as a tree of elements and walks that, since a `use` may point forward and a `style` may come last. A
  selector that asks what stands round an element is still refused, as is a gradient on a stroke. Copies, style rules, stops, dashes, the
  depth of named groups and of `use`, and the length and width of strokes have limits, because each can be made to multiply without end
  by a small file. The limits are far over what a drawing program writes, and each says what there is too much of.
- **A gradient is a wash for each of its colours**, each fading as the next comes in, for that is how paint does it. White in one is
  the paper.
- **Parts of one kind need not be of one strength.** `body_varies` gives each part, and each pigment in it, a strength of its own, as
  `vary` gives each a shape. It is a field of `Handling` and not of `Variation`, which `vary` also gives to bare points.
- **A recipe can be a file.** `read_recipe` reads TOML with the names the Python has, so there is one vocabulary to learn and nothing
  to keep in step but a test. `pyntpot drawing --recipe` paints by it.
- **A drawing can be kept.** `write_svg` writes shapes for an editor to open and `read_svg` to read back within 0.05 pixels, with
  everything a `Shape` says. `Shape.from_mask` rings what a mask covers, so what a program painted can be redrawn by hand.
- **A dash is measured to where the mark ends**, so a round nib is lifted half its width early and a brush is not.
- `paint_drawing` lays each wash in a window round its mask. The bits are the same, and a drawing of many small shapes
  takes under half the time (84 shapes at 1320 by 920: 9.5 seconds to 4.2).

## Alternatives

- **One `looseness` number.** A trembling line, a line in short pulls and a line that misses its corner are different
  hands. One number would be a style chosen for the caller.
- **CSS text for a recipe.** Its properties would have to be invented, and its values are lengths and pairs that TOML and
  Python already have.
- **Cutting the lines themselves where they are hidden.** A wide stroke meets a slanting edge along its whole width, not at a
  point of its middle, and a line that is cut has another key, so its bristles would change with what lies over it.
- **Hatching over a wash as one `fill`.** Two recipes on the same redrawn shapes do it, and each says all it does.
- **Noise added point by point.** It moves with the sampling of the line, and gives two shapes that share a border two borders.
- **A Hobby or Bezier refit of every line.** It smooths, which `simplify_px` does, and it does not stray.
- **Pinning the joints of shared borders.** Tried first: the joints of a mosaic then stand still while everything between them
  moves, and they read as pins.

## Consequences

- No golden, docs image or pinned hash moves.
- A shape's straight sides are given points when it is bent or warped, so a drawing grows; points in an array keep their number.
- `vary` slides touching cells over each other. `warp` and `share_edges` are for those, and the docstrings say so.
- Two shapes share a border only where they have the same points along it.
- **Parts run together only when they are told to.** With `fill="wet"` the parts of one thing, which is their innermost group, are laid in
  one `WetWash` with everything outside them masked, so the edge of the whole is hard and those within are soft. `wait` is counted from the
  first part laid and not from the last, so that all the spots of a wing can go in at once. The paint is then the simulation's:
  `pool`, `grain` and `damp` say nothing to it, the sheet needs a `kind`, and a picture changes when the simulation does. Any other fill
  dries before the next is laid. Parts of two things never run together, and a stroke is always laid on dry paper.
