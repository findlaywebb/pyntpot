# 022 — Washes from fields

Decision record: ADR 0106. First used by spec 026.

## Problem

`wash` takes one number for its body, so a graded sky, or a wash whose strength is data, has to
be multiplied in afterwards, and its pooled edge stays at full strength where the wash has faded
to nothing. Nothing drops a second pigment into a wet wash and lets it spread. And two washes
that touch run into one: a mosaic, a flower or an agate has to be split by hand into sets of
shapes that do not touch, one `wash` call a set.

## Acceptance criteria

- [ ] `wash(body=, pool=)` each take a number or an `(h, w)` array. A number paints the pixels
      it paints today, bit for bit, and an array filled with that number paints the same ones.
- [ ] `charge` spreads drops of pigment through a wet area: it never leaves the wet area, never
      gets denser than what was dropped before the paper's grain, reaches further with a larger
      `reach_px`, and its front is uneven unless `feather` is 0. A line of dry paper stays
      bare, and holds the pigment back where it is a seventh of the reach wide or more; past a
      narrower one the pigment runs on into the wet paper beyond.
- [ ] `wash_cells` paints every cell of a label raster as a wash with an edge of its own, in one
      or more pigments, in one pass over the plate. Two cells that touch both keep a pooled edge
      along the line they share, and no cell depends on a cell more than 16 px
      from it. Nearer ones soften into each other, as two wet washes do.
- [ ] A wrong shape, a negative or a non-finite value raises `ValueError` that names the argument.
- [ ] No golden, docs image or pinned hash moves.

## Out of scope

- A map style that uses any of these. The map painter is not touched.
- A second fluid solver: `fluid_modulate` stays as it is.
