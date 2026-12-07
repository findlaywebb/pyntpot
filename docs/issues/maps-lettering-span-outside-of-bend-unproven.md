# The outside of the bend may be no better than chance

GitHub issue: [#144](https://github.com/findlaywebb/pyntpot/issues/144)

Area: maps (lettering).

`SPAN_CURVE_SIDE` lets a bend move a span's bracket to its outside, on the grounds that
the outside of a bend has room the inside lacks.

## What has been measured

Spec 004's tool (`tests/fixtures/sweep_span_scale.py`) now reads all six place fixture
tracks: Ambleside, Skye, Y Fenni, Yr Wyddfa, Oxford and Lynmouth. Its record is
`specs/004-span-curve-scale-sweep/sweep.md`. A stretch is decisive when one side keeps
more than a quarter more of its own mark once cleared of the route. Read at the scale
that ships, 1.5 caps, the outside was the better mark on:

- 6 of 7 decisive stretches the bend votes on, at the 16-cap length;
- 1 of 8, at the 24-cap length;
- 22 of 49 decisive stretches at 16 caps, voted on or not.

Stretches overlap by seven eighths, so 7 or 8 of them are about one independent bend.
Every 95% interval holds one half. The outside cannot be told from a coin, in either
direction, on the data the repository holds.

The measure also cannot see the reason the bend votes. The folds an offset line ties on
the inside of a bend are cut out of both drawings the kept share compares, so that
crowding does not lower the inside's score.

## What is left

`SPAN_CURVE_SIDE` is still on. Its comment now says the vote rests on an argument and
not on a measurement. Two things are open:

- **Decide whether an unmeasured vote should ship.** Turning `SPAN_CURVE_SIDE` off is a
  one-line change. No golden card carries a span, so none should move, but the goldens
  have not been run with it off. It does change behaviour that two unit tests pin:
  `test_a_span_on_a_bend_is_drawn_on_the_convex_side_of_the_route` in
  `tests/unit/maps/lettering/test_spans.py` fails outright, and
  `test_the_bend_is_a_weighted_term_and_a_clearer_side_still_wins` in
  `test_span_sides.py` has to turn the term on rather than off. The change needs an ADR
  saying why.
- **Measure the argument itself.** A score that counts what the inside loses to folds
  (the length `_drop_folds` and `_forward_only` cut, or whether the name fits along the
  mark) would test the claim directly. More fixture tracks alone will not: about 30
  decisive voted stretches are needed, and six tracks give 7.
