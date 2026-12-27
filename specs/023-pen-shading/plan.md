# 023 — plan

## Approach

`ink` only. ADR 0107 records the public names.

**`hatch(tone, *, angle, spacing_px=(3.0, 12.0), length_px=60.0, seed=0) -> list[np.ndarray]`** in a
new `hatching.py`. Evenly spaced streamlines (Jobard and Lefer 1997), with a spacing that varies:
at tone `t` it is `far + (near - far) * t`, and where the tone is 0 there is no stroke. A tone outside 0 to 1 is refused.
- `angle` is in radians from the plate's horizontal, y down, as `Mark.line_angle` is. It is read at the nearest pixel,
  never interpolated: an angle a half turn away is the same direction, and their average is not.
- Start points are drawn at random over the plate, `ceil(1.2 * h * w / near ** 2)` of them, not
  grown from the last line's sides: a hand does not work outward in a front. A start is taken when
  no placed stroke lies within the local spacing.
- From it the line runs both ways, a step of `max(near / 2, 1)` pixels at a time. Each step takes the
  sense of the field that agrees with the step before it.
- A run ends where the tone is 0, the angle is not finite, the plate ends, another stroke's point is
  nearer than 0.55 of the local spacing, the stroke has run half of its own length (0.5 to 1.4
  times `length_px`), or it is heading back past a right angle to the way it set out. The last
  rule is what keeps a stroke off itself: a line that never turns back cannot cross itself. It may still
  lie close to itself in a hairpin, so the docstring promises only that it never crosses.
- A line shorter than `2.5 * near` is dropped. Placed points are kept in a grid of `near`-sized
  cells of plain lists, because the test runs once a step and numpy's per-call cost would dominate.
- A stroke's points run the way `angle` points where the stroke started, so a caller can taper it downhill.
  The docstring says that, and that a hole in the tone narrower than a step may be stepped over.

**`ink_lines(lines, brush, sheet, *, seed=0, widths=None) -> np.ndarray`** in a new
`line_inking.py`: one accumulator and `ink_aux`, a `keyed_rng(seed, *line_key(line, 1.0), nth)` a
stroke as `InkPad.lay` has it (`nth` counts the strokes that share a key), `stamp`, then
`ink_density`. `widths` is a width profile a stroke. `InkPad` is not exported: it takes a
`BrushStyle` for its grid and joins ways end to end, both a map's concerns.

## Files to touch

- new `src/pyntpot/ink/hatching.py`, `src/pyntpot/ink/line_inking.py`
- `src/pyntpot/ink/__init__.py` (exports; both named in the docstring's marks sentence, after `Along`),
  `docs/reference/ink.md` (directives in that order)
- `tests/unit/ink/test_hatching.py`, `tests/unit/ink/test_line_inking.py`,
  `tests/property/test_hatching.py`
- `docs/decisions/0107-pen-shading.md`, `docs/explanation/references.md` (`streamlines`),
  `GLOSSARY.md` (hatching, tooltip `hatching`), generated glossary, `tests/architecture/public_surface.txt`

## Files to leave alone

- `pad.py`, `stamping.py`: the strokes go through `stamp` as it is.
- `maps/painter/relief.py`: relief stays a wash.

## Test plan

- `hatch`: points inside the plate; none on tone 0; at two flat tones the length per area is ordered; a
  number for `angle` gives straight strokes at that angle; a circular field gives strokes that
  keep their radius; the same field with half turns added at random pixels gives the same strokes, either way round;
  on a plain field the points run the way of the angle;
  no stroke turns back; a hole of non-finite angle is left bare; the seed repeats; refusals.
- Property, small plates: two points of different strokes are never nearer than 0.55 of `near`.
- `ink_lines`: equals the hand-written loop for one line; dropping a far line leaves the rest's
  pixels equal; the same line twice is two different strokes; `widths` of the wrong length is
  refused; no lines gives a bare density.

## Delegation

None but the gates.

## Decisions

- Strokes, not a density: a caller tapers, colours and inks them with whichever nib.
- The spacing is held between points, against the spacing where the later stroke is: the docstring says so.
- `ink_lines` promises that a stroke's *bristles* do not depend on the others. A brush with
  `dir_dry`, which every brush of the brush sheet has, scales its break over all the ink on the pad, so the
  density of the others can shift a little: said in the docstring, and tested both ways.
