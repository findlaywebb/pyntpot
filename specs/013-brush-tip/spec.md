# 013 — The brush tip

GitHub issues: [#92](https://github.com/findlaywebb/pyntpot/issues/92) (cheaper running
sums), [#171](https://github.com/findlaywebb/pyntpot/issues/171) (a density and colour
profile along one stroke) and [#75](https://github.com/findlaywebb/pyntpot/issues/75) (a
smoothed stroke keeps the way's own ends).

Decision records: ADR 0085 (the profiles) and ADR 0086 (the held ends).

## Problem

- `tip_band` and `smooth_path` rebuild their padding with `np.pad` and copy their sums on
  every pass, and `tip_band` sums thousands of short rows one at a time.
- `stamp` varies a stroke's width along it and nothing else. A stroke that runs paler or
  changes colour has to be cut into pieces, each with a tip of its own.
- `smooth_path` draws a smoothed stroke's two ends in along the way, by about four tenths
  of the corner radius, so a mark starts late, stops short, and a closed curve gapes.

## What this adds

1. The same sums, bit for bit, in fewer and longer steps.
2. `stamp(..., dprof=)`, a density multiplier along the stroke, and `stamp(..., mprof=)`,
   the shares of two or more pigments along it, with `ink_aux(..., pigments=)` to hold them
   and `pigment_densities` to read one density a pigment back.
3. `BrushStyle.stroke_hold_ends`, which keeps a smoothed stroke's ends on the way's own.

## Acceptance criteria

1. `tip_band` and `smooth_path` equal a reference kept under `tests/support/` in every bit,
   by a Hypothesis property, and are faster on the calls a Lynmouth paint makes.
2. With no profile given a stroke's accumulators are byte-identical to the base commit's.
   A profile of ones is byte-identical to none.
3. `dprof` scales every accumulator's ink in proportion, the set-down blot included; it
   draws nothing from the generator. A negative or non-finite value raises `ValueError`.
4. The densities `pigment_densities` returns sum to the density it was given, and none is
   negative; a stroke that is all one pigment gives that pigment the whole density.
5. The first two issues move no golden, docs image or pinned hash, and are complete and
   green before the first commit of #75.
6. With `stroke_hold_ends` on, a smoothed path's two ends are exactly where they were and a
   straight path stays straight; the note's case gives ends 0.0 and 19.6 with it on, 1.41
   and 18.19 with it off, and with it off the path is byte-identical to the base commit's.
7. Turning the switch on in the default look is one commit of its own, last on the branch.

## Out of scope

- Regenerating any image, and so rewriting the spirograph in `examples/curves.py` as one
  stroke: its note stays, rewritten to hold that.
- Profiles through `InkPad` (the map painter): no map stroke asks for one.
- More than one pigment for a `PigmentLayer`: a mix is several layers.
