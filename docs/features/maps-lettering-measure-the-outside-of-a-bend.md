# Measure whether a span's name belongs on the outside of a bend

GitHub issue: [#258](https://github.com/findlaywebb/pyntpot/issues/258)

**What exists today.** `SPAN_CURVE_SIDE` lets a bend move a span's bracket to its outside, on
the argument that the outside of a bend has room the inside lacks. The vote stays on (maintainer,
2026-12-25, closing #144), and its comment says that it rests on that argument and not on a
measurement.

**What has been measured.** Spec 004's tool reads all six place fixture tracks, and
`specs/004-span-curve-scale-sweep/sweep.md` records the run. A stretch is decisive when one side
keeps more than a quarter more of its own mark once cleared of the route. At the scale that ships,
1.5 caps, the outside was the better mark on:

- 6 of 7 decisive stretches the bend votes on, at the 16-cap length;
- 1 of 8, at the 24-cap length;
- 22 of 49 decisive stretches at 16 caps, voted on or not.

Every 95% interval holds one half, so the outside cannot be told from a coin on this data, in
either direction.

**What the feature would add.** A measurement that tests the argument itself. The kept share
cannot see it: the folds an offset line ties on the inside of a bend are cut out of both drawings
it compares, so that crowding never lowers the inside's score. A score that counts what the
inside loses to folds (the length `_drop_folds` and `_forward_only` cut, or whether the name fits
along the mark) would.

**Possible shape.** Add the score to the sweep tool and run it on more tracks: about 30 decisive
voted stretches are needed, and six tracks give 7. If the outside then wins, cite the run beside
`SPAN_CURVE_SIDE`. If not, turn the vote off, with an ADR: it is a one-line change, but two unit
tests pin the behaviour, and the goldens have not been run without it.
