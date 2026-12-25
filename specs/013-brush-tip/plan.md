# 013 — plan

Revision 3 (revision 2 followed `review-plan.md`; revision 3 is #171's signatures, below).

## Order

#92, then #171, then #75. #75 begins at a commit of its own, so the first two can land
without it. In #75 the switch lands off by default first (no pixel moves), and the default
turns on in the last commit.

## #92: running sums

- `tip_band` picks between two private helpers: `_boxes_along`, `cumsum` along the tip with
  its padding and sums in buffers kept between passes, and, from `_ROW_SUM_MIN_SAMPLES`
  samples along the stroke, `_boxes_down`, row adds down a transposed buffer (`blur`'s
  method). `smooth_path` keeps `cumsum` and loses `np.pad`.
- The result is C-contiguous: callers take a mean and a spread of it, and numpy adds in
  memory order, so a transposed result would change their last bits.
- `tests/support/tip_reference.py` holds the old code; `tests/property/test_tip_reference.py`
  compares bits, -0 included.

## #171: profiles

Signatures:

```python
Along(*, width=None, density=None, mix=None)
stamp_along(acc, pts, b, rng, along, aux=None) -> None
ink_aux(shape, b, *, pigments=1) -> dict[str, np.ndarray] | None
pigment_densities(dens, aux, b) -> list[np.ndarray]
```

Revision 2 had `dprof` and `mprof` keywords on `stamp`. That is eight arguments and the lint
budget is six, so what changes along a stroke is a value type, as `WashOptions` is, and
`stamp` keeps its signature. `ink_aux` was not public; it has to be.

- New module `src/pyntpot/ink/profiles.py`: checking and interpolating the profiles, laying
  the pigments' shares, and `pigment_densities`. `stamping.py` calls it.
- `density` multiplies the weights before `channels`, so the ink, the reservoir and the break
  accumulators scale together and their ratios, which the paper gate reads, hold. The blot
  is multiplied by the profile's first value.
- `mix` is `(samples, pigments)`, normalised row by row. Pigment `k`'s share of every
  deposit, the blot's included, goes into `aux["pigment<k>"]`. A stroke with no mix laid
  into such accumulators is all pigment 0.
- `pigment_densities` divides a density by those accumulators' proportions. They are blurred
  by the brush's bleed first, so the edge the bleed wicked out has a colour too.
- Refused with `ValueError`, before anything is drawn or laid: a negative, non-finite or
  empty density; a mix that is not 2D, is negative or non-finite, or has a row of
  zeros; a mix whose pigments do not match the accumulators given.

## #75: held ends

- `Brush.hold_ends: bool = False`, set from `BrushStyle.stroke_hold_ends`.
- `smooth_path(x, y, radius, step, *, hold_ends=False)`: the padding past each end is the
  path turned half round about that end (`2 * end - inner`), not the end repeated. A box
  mean centred on the end is then the end itself, a straight line stays the same line, and
  the path has no kink, so nothing needs blending back. The two end samples are then set to
  the values they had, to shed the running sum's rounding.

## Files to touch

`src/pyntpot/ink/{tip,stamping,brush,brush_style,profiles,__init__}.py`; tests beside them;
`tests/architecture/public_surface.txt`; `docs/decisions/`; `docs/reference/ink.md`,
`style-fields.md`, `theme.schema.json` and the packaged schema;
`docs/how-to/paint-your-own-shapes.md`; `docs/tutorials/painting-with-python/curves.md`
(one sentence); `docs/runbooks/performance.md`; the three notes.

## Files to leave alone

`tests/golden/`, `docs/images/` and every hash registry; `examples/`; `src/pyntpot/maps`
code; `src/pyntpot/letters`; `ink/pad.py` and `ink/deposit.py`.

## Test plan

- Reference properties for the sums; before and after hashes of a whole Lynmouth paint.
- Profiles: identity (none, ones), proportion on every accumulator, the generator's state,
  the errors, the split's sum and its ends, the bled edge, a crossing.
- Held ends: the note's numbers, a property over random paths, a straight line kept
  straight, a corner still rounded, a closed curve closed.
- Mutation run on the changed functions.
