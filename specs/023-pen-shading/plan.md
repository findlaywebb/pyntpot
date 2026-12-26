# 023 — plan

## Approach

`ink` only. ADR 0107 records the public names.

**`hatch(tone, *, angle, spacing_px=(3.0, 12.0), length_px=60.0, seed=0) -> list[np.ndarray]`** in a
new `hatching.py`. Evenly spaced streamlines (Jobard and Lefer 1997) with a spacing that varies:
at tone `t` the spacing is `near + (far - near) * (1 - t)`. Start points are drawn at random over
the plate, `ceil(1.2 * h * w / near ** 2)` of them, not grown from the last line's sides: a hand
does not work outward in a front. A start is taken when no stroke lies within the local spacing.
From it the line runs both ways along `angle`, a step of `max(near / 2, 1)` pixels at a time,
until the tone is 0, the plate ends, another stroke is nearer than 0.55 of the local spacing, or
it has run half of its own length (0.5 to 1.4 times `length_px`). A line shorter than `2.5 * near`
is dropped. Placed points are kept in a grid of `near`-sized cells of plain lists, because the
test runs once a step and numpy's per-call cost would dominate.

**`ink_lines(lines, brush, sheet, *, seed=0, widths=None) -> np.ndarray`** in a new `ink_lines.py`:
one accumulator and `ink_aux`, a `keyed_rng(seed, *line_key(line, 1.0), nth)` a stroke as
`InkPad.lay` has it, `stamp`, then `ink_density`. `widths` is a width profile a stroke. `InkPad` is not
exported: it takes a `BrushStyle` for its grid and joins ways end to end, both a map's concerns.

## Files to touch

- new `src/pyntpot/ink/hatching.py`, `src/pyntpot/ink/ink_lines.py`; `src/pyntpot/ink/__init__.py`
- `tests/unit/ink/test_hatching.py`, `tests/unit/ink/test_ink_lines.py`, `tests/property/test_hatching.py`
- `docs/decisions/0107-pen-shading.md`, `docs/explanation/references.md` (`streamlines`),
  `GLOSSARY.md` (hatching), generated glossary, `tests/architecture/public_surface.txt`

## Files to leave alone

- `pad.py`, `stamping.py`: the strokes go through `stamp` as it is.
- `maps/painter/relief.py`: relief stays a wash.

## Test plan

Points inside the plate; none on tone 0; at two flat tones the ink per area is ordered; a
straight `angle` gives straight strokes at that angle; a circular field gives strokes that keep
their radius; the nearest pair of points of different strokes is at least 0.55 of `near`
(property, small plates); seed repeats; refusals (shape, order of `spacing_px`, non-finite).
`ink_lines`: equals the hand-written loop for one line; dropping a far line leaves the rest's
pixels equal; `widths` of the wrong length is refused; no lines gives a bare density.

## Delegation

None but the gates.

## Decisions

- Strokes, not a density: a caller tapers, colours and inks them with whichever nib.
- An `angle` that is not finite at a pixel means no direction, and no stroke there.
