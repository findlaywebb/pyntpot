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
- `paint_drawing` lays each wash in a window round its mask. The bits are the same, and a drawing of many small shapes
  takes under half the time (84 shapes at 1320 by 920: 9.5 seconds to 4.2).

## Alternatives

- **One `looseness` number.** A trembling line, a line in short pulls and a line that misses its corner are different
  hands. One number would be a style chosen for the caller.
- **Noise added point by point.** It moves with the sampling of the line, and gives two shapes that share a border two borders.
- **A Hobby or Bezier refit of every line.** It smooths, which `simplify_px` does, and it does not stray.
- **Pinning the joints of shared borders.** Tried first: the joints of a mosaic then stand still while everything between them
  moves, and they read as pins.

## Consequences

- No golden, docs image or pinned hash moves.
- A shape's straight sides are given points when it is bent or warped, so a drawing grows; points in an array keep their number.
- `vary` slides touching cells over each other. `warp` and `share_edges` are for those, and the docstrings say so.
- Two shapes share a border only where they have the same points along it.
