# 0107 — Pen shading

Status: accepted

No issue. Follows spec 023. Amends 0068: `pyntpot.ink` gains `hatch` and `ink_lines`.

## Context

pyntpot paints pen and ink, and had no way to shade with a pen. Tone in ink is hatching: strokes
side by side, closer where it is darker, along the form. The map's own hachures draw relief from
a height grid (`maps.relief_strokes`) and serve nothing else. And every drawing of many strokes
repeated the same loop: an accumulator, a generator, `stamp`, a read back.

## Decision

- **`hatch(tone, angle=...)` returns strokes, not a density.** They are evenly spaced streamlines
  whose spacing follows the tone. A caller tapers, colours and inks them.
- **Strokes start at random over the plate**, not from the sides of the last one, so no front of
  parallel strokes shows.
- **An angle is a direction without a sense.** It is read at the nearest pixel, and each step takes the
  sense that carries on, so a field that jumps by half a turn (every one made with `arctan` does)
  draws as if it did not.
- **A stroke ends before it has turned a right angle from the way it set out.** A line that never turns
  back cannot cross itself, and the test costs one product a step.
- **`ink_lines(lines, brush, sheet)` lays many strokes as one density**, each from a generator keyed
  by the stroke, as the map's own ink pad does.

## Alternatives

- **Exporting `InkPad`.** It takes a `BrushStyle` for its grid and joins ways end to end, both a
  map's concerns.
- **A cross-hatching option.** Two calls at two angles, inked together, are that already.

## Consequences

- No golden, docs image or pinned hash moves.
- The strokes are placed one at a time in Python: about 5 seconds for 7,000 strokes at 1800 by 1800.
- Every brush of the brush sheet breaks along its stroke, and `ink_density` scales that break over all the
  ink laid. So one stroke more can shift the density of the rest by a few hundredths, though no
  bristle moves. With `dir_dry` off nothing shifts.
