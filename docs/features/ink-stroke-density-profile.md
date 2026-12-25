# The spirograph could be one stroke

GitHub issue: [#171](https://github.com/findlaywebb/pyntpot/issues/171)

**What exists today.** `stamp_along` stamps one stroke whose width, density and pigments
change along it, and `pigment_densities` splits its density among the pigments
([ADR 0085](../decisions/0085-a-strokes-density-and-pigments-may-change-along-it.md)). The
spirograph in `examples/curves.py` (`_paint_spirograph`) was written before it and still cuts
its path into 16 pieces, extends each by two points so the pieces meet, stamps each into its
own accumulator and gives each its own colour from `_mixed`. The joins show as small breaks
in the line. `docs/tutorials/painting-with-python/curves.md` quotes the whole function.

**What the feature would add.** The spirograph as one stroke, with no joins, no magic numbers
and no `_mixed`.

**Possible shape.** One `ink_aux` with three pigments and one `stamp_along` with
`Along(width=np.array([1, 0.45]), density=np.array([1, 0.55]), mix=np.eye(3))`, then a layer
for each of `ultramarine`, `cerulean` and `sap_green` from `pigment_densities`. Tried at 600
pixels on 2026-12-25: the breaks go, and the green end is a little stronger, because the
density profile multiplies the ink before it saturates. The page's text follows. It re-pins
`docs/images/curves/spirograph.webp`, so it belongs in a golden regeneration.
