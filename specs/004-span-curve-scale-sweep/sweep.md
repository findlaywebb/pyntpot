# 004 — sweep

Written by `tests/fixtures/sweep_span_scale.py`. Cap height 14 px; offset `SPAN_OFFSET_CAPS` = 1.2 caps; stretches every 2 caps.

## Stretches by case, 16-cap length, before the vote

| fixture | stretches | no-outside | empty-mark | ambiguous-feet | even | decisive | outside right |
|---|---|---|---|---|---|---|---|
| ambleside | 40 | 0 | 0 | 0 | 36 | 4 | 1 |
| skye | 87 | 5 | 15 | 5 | 40 | 22 | 6 |
| y-fenni | 43 | 10 | 18 | 0 | 10 | 5 | 3 |
| yr-wyddfa | 24 | 0 | 2 | 0 | 14 | 8 | 3 |
| oxford | 32 | 4 | 8 | 2 | 12 | 6 | 5 |
| lynmouth | 38 | 0 | 2 | 0 | 32 | 4 | 4 |

The decisive pool before the vote is 49 stretches: ambleside 4, skye 22, y-fenni 5, yr-wyddfa 8, oxford 6, lynmouth 4. 45% of it is Skye's. The outside is the better mark on 22 of the 49.

## Sweep, 16-cap length (decides)

| scale | voted | empty-mark | ambiguous-feet | even | decisive | right | % right |
|---|---|---|---|---|---|---|---|
| 0.6 | 21 | 1 | 1 | 17 | 1 | 1 | 100.0 |
| 0.7 | 22 | 2 | 0 | 18 | 2 | 2 | 100.0 |
| 0.8 | 23 | 0 | 1 | 18 | 3 | 2 | 66.7 |
| 0.9 | 28 | 4 | 0 | 19 | 4 | 4 | 100.0 |
| 1.0 | 34 | 4 | 2 | 20 | 4 | 4 | 100.0 |
| 1.1 | 32 | 3 | 1 | 24 | 4 | 4 | 100.0 |
| 1.2 | 33 | 1 | 1 | 23 | 6 | 4 | 66.7 |
| 1.3 | 47 | 3 | 2 | 30 | 9 | 6 | 66.7 |
| 1.4 | 47 | 5 | 2 | 33 | 4 | 2 | 50.0 |
| 1.5 | 48 | 3 | 2 | 34 | 7 | 6 | 85.7 |
| 1.6 | 58 | 8 | 1 | 36 | 8 | 5 | 62.5 |
| 1.7 | 57 | 5 | 2 | 37 | 11 | 9 | 81.8 |
| 1.8 | 65 | 12 | 3 | 39 | 8 | 5 | 62.5 |
| 1.9 | 72 | 8 | 2 | 44 | 14 | 8 | 57.1 |
| 2.0 | 74 | 10 | 4 | 43 | 12 | 9 | 75.0 |
| 2.1 | 77 | 14 | 5 | 42 | 11 | 8 | 72.7 |
| 2.2 | 86 | 16 | 5 | 48 | 13 | 9 | 69.2 |
| 2.3 | 89 | 16 | 5 | 50 | 13 | 7 | 53.8 |
| 2.4 | 85 | 13 | 3 | 49 | 13 | 8 | 61.5 |
| 2.5 | 87 | 14 | 4 | 48 | 14 | 9 | 64.3 |

## Decision

- `n` at 1.5: 7.
- 7 decisive stretches at 1.5 are too few to compare.
- Scale: 1.5 (kept).

## Sweep, 24-cap length (reported only)

240 stretches.

| scale | voted | empty-mark | ambiguous-feet | even | decisive | right | % right |
|---|---|---|---|---|---|---|---|
| 0.6 | 11 | 0 | 0 | 10 | 1 | 1 | 100.0 |
| 0.7 | 13 | 1 | 0 | 10 | 1 | 1 | 100.0 |
| 0.8 | 14 | 0 | 0 | 12 | 1 | 1 | 100.0 |
| 0.9 | 15 | 1 | 0 | 12 | 1 | 1 | 100.0 |
| 1.0 | 21 | 2 | 2 | 14 | 2 | 2 | 100.0 |
| 1.1 | 16 | 1 | 0 | 11 | 1 | 1 | 100.0 |
| 1.2 | 20 | 2 | 0 | 13 | 3 | 1 | 33.3 |
| 1.3 | 26 | 3 | 2 | 16 | 3 | 1 | 33.3 |
| 1.4 | 26 | 2 | 1 | 14 | 7 | 2 | 28.6 |
| 1.5 | 31 | 5 | 1 | 15 | 8 | 1 | 12.5 |
| 1.6 | 31 | 6 | 0 | 16 | 7 | 3 | 42.9 |
| 1.7 | 31 | 6 | 0 | 18 | 4 | 2 | 50.0 |
| 1.8 | 39 | 7 | 2 | 20 | 7 | 1 | 14.3 |
| 1.9 | 46 | 5 | 1 | 29 | 8 | 3 | 37.5 |
| 2.0 | 46 | 10 | 1 | 24 | 9 | 2 | 22.2 |
| 2.1 | 52 | 11 | 2 | 28 | 10 | 3 | 30.0 |
| 2.2 | 60 | 12 | 1 | 32 | 12 | 2 | 16.7 |
| 2.3 | 63 | 13 | 3 | 34 | 10 | 3 | 30.0 |
| 2.4 | 56 | 9 | 2 | 35 | 7 | 2 | 28.6 |
| 2.5 | 70 | 14 | 3 | 36 | 12 | 2 | 16.7 |

---

## Reading (added after the run)

This is the second run, on 2026-12-07, with the tool as it stands at this commit. The
first run (commit `c601e18`, three fixtures, 176 stretches) is in the history of this
file. Two things differ. The pool is wider: Yr Wyddfa, Oxford and Lynmouth were added
to Ambleside, Skye and Y Fenni, which is every place fixture the repository holds, for
264 stretches at the 16-cap length. And the first run's numbers no longer come out of
the tool for the three fixtures it read: the route the lettering sees has changed since
(Skye now cuts into 87 stretches, not 93), and on those three alone the bend now votes
on 19 stretches at 1.5, none of them decisive.

**The scale.** The decision rule's first clause applies again: 7 decisive stretches at
1.5 are under 30, so **1.5 is kept** and no scale is compared. No scale reaches 30
decisive stretches at either length (the most is 14).

**The outside of the bend (#144).** The same tables answer whether the outside is the
better mark where the bend votes, at the scale that ships:

| length | decisive at 1.5 | outside right | Agresti-Coull 95% on `n / 8` |
|---|---|---|---|
| 16 caps | 7 | 6 (86%) | 0.12 to 1.00 |
| 24 caps | 8 | 1 (13%) | 0.00 to 0.86 |
| 16 caps, every decisive stretch, voted on or not | 49 | 22 (45%) | 0.16 to 0.78 |

Stretches overlap by seven eighths, so 7 or 8 decisive stretches are about one
independent bend, and the two lengths disagree as flatly as two bends can. Every
interval holds one half. On the six fixture tracks the outside of the bend cannot be
told from a coin, in either direction: the first run's "under half at 16 and 24 caps"
did not survive the wider pool at 16 caps, and held at 24.

What the measure cannot see: the kept share is how much of its own mark a side keeps
once cleared of the route. The folds an offset line ties on the inside of a bend are
cut out of both drawings and cancel (spec, "The scoring rule"), and that crowding is
the reason the bend votes at all. So this run neither supports the vote nor tests the
argument for it.

**The other four constants (#142).** The tool sweeps only the scale.
`SPAN_CURVE_MIN_TURN_DEG`, `SPAN_CURVE_FULL_TURN_DEG`, `SPAN_CURVE_MIN_COHERENCE` and
`SPAN_CURVE_WEIGHT` decide which of these stretches vote and how hard, and with 7
decisive voted stretches there is nothing to tune them on; the darkness margins
`SPAN_CURVE_WEIGHT` is weighed against are not measured here at all, because the tool
paints no card. Their comments now give the reasoning each value rests on and say that
it is not a measurement.

In the sweep tables `voted` is more than the sum of the case columns, because the
`no-outside` case (both sides empty, so `_convex_side` returns 0) has no column: at 1.5,
48 voted against 3 + 2 + 34 + 7 = 46.
