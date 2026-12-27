# 023 — Pen shading

Decision record: ADR 0107. First used by spec 026.

## Problem

pyntpot calls itself pen and ink, and has no way to shade with a pen. Tone in ink is hatching:
strokes laid side by side, closer where it is darker, along the form. And laying many strokes
means the same five lines each time: an accumulator, a generator, a loop of `stamp`, a read back.

## Acceptance criteria

- [ ] `hatch(tone, angle=, ...)` returns strokes, as point arrays `stamp` takes. They are closer
      together where the tone is darker, and none starts or runs where the tone is 0.
- [ ] `angle` is one number, or an `(h, w)` array that the strokes follow.
- [ ] No two strokes come nearer than the share of the local spacing the docstring states.
- [ ] `ink_lines` lays many strokes with one brush and returns one density. A stroke's bristles
      depend on the seed and the stroke, so taking one stroke out moves no other. A stroke that
      repeats an earlier one, to the nearest pixel, is told apart by its count.
- [ ] The strokes repeat for a seed. No golden, docs image or pinned hash moves.

## Out of scope

- Cross-hatching as an option: it is two calls. Stippling. A map relief drawn with it.
