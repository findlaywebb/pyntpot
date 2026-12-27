# 0106 — Washes from fields

Status: accepted

No issue. Follows spec 022. Amends 0068: `pyntpot.ink` gains `charge` and `wash_cells`, and
`wash` takes arrays for `body` and `pool`.

## Context

`wash` took one number for its body. A graded sky, or a wash whose strength is data, was multiplied
in afterwards, and its pooled edge stayed at full strength where the wash had faded to nothing.
Nothing dropped a second pigment into a wet wash. And two washes that touch run into one, so a
mosaic or a flower had to be split by hand into sets of shapes that do not touch.

## Decision

- **`wash(body=, pool=)` each take a number or an `(h, w)` array.** A number lays the bits it laid
  before. The pool is a field of its own and is not faded with the body in secret.
- **`charge` spreads drops by the porous medium equation**, on a grid of at most 14 cells a reach,
  in the box the drops can reach. It is the water that spreads, and it carries the pigment: a drop is
  as full of water at a density of 0.05 as at 1, so a reach means the same for a weak drop and a
  strong one, together or apart. Drops are reduced by the strongest pixel of a cell, so a drop
  smaller than a cell is not lost.
- **The grid does not see a dry line narrower than two of its cells**, a seventh of the reach. The line
  stays bare and the pigment runs on beyond it. A finer grid would hold it, at the fourth power of
  the cost; a caller who needs it charges each side in a call of its own.
- **`wash_cells` measures every pixel from the nearest line between two labels**, once, and paints all
  the cells from that. It returns one density a pigment.
- What the paper does to a density is drawn out of `wash` as `settle` and `soften`, which the two new
  functions share. They are not exported.
- A strength that is negative, not finite or of another shape is refused by name (`ink.checks`).

## Alternatives

- **Splitting the cells into classes that do not touch, one `wash` a class.** Tried first and
  dropped: `wash` scales a rim by its own darkest point, so a cell's edge moved with its classmates.
- **Plain diffusion for `charge`.** It has no front: the colour fades out for ever and reads as a blur.
- **A `fluid_modulate` pass for `charge`.** It moves what a stack already holds; it does not add a drop.

## Consequences

- No golden, docs image or pinned hash moves.
- `wash_cells` cannot take a wet area, a flow rim or blooms: each is made for one wash, and is refused.
- A reach near 14 pixels all over a large plate is worked pixel by pixel, and is the slowest case:
  about 20 seconds at 1800 by 2400, and 50 where the drops are not all of one density.
