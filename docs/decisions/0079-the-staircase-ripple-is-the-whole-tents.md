# 0079 — The staircase ripple bound is the whole tent's; a cut tent has twice it

Status: accepted

Issue: #225. It amends ADR 0055's pinned property for a pixel staircase under a 12 px window,
and nothing else of it. `pen_profile` is unchanged, and no pixel moves.

## Context

ADR 0055 pinned, by `tests/property/test_pen_profile.py`, that a pixel staircase at any angle
to the nib "keeps within 0.12 of its straight line's width at thin 0.85, sample to sample and
against the true width, under a 12 px window". The figure was measured, over 20,000 random
staircases (0.10 at the worst found), and the property stated it as: no two neighbouring
samples differ by more than 0.12, and no sample but the first two and last two is more than
0.12 from the true width.

Hypothesis later found a staircase lying along the nib at 0.1204 (issue #225). Scanning the
property's whole domain (2,001 headings, every length from 40 to 160 px, sixteen angles
between the stroke and the nib, and the worst headings again at 0.00005 rad) put every sample
past 0.12 within one window of an end of the
stroke:

| Samples | Worst against the true width | Worst sample to sample |
| --- | --- | --- |
| A window (12 px) or more from both ends | 0.115 | 0.078 |
| Half a window to a window from an end | 0.130 | 0.076 |
| Within half a window of an end | 0.202 | 0.141 |

The cause is the tent, not the hairline. The direction is averaged under a tent that reaches a
window either side of the sample, and an open stroke's tent is cut at its ends (ADR 0055), so
a sample nearer an end than a window reads its direction from less of the stroke, down to
half the tent at the end itself. A staircase's cells stay within a fixed distance of its
line, so the direction read off a length of it is out by that distance over the length, and
the width by `thin` times that; halve the length and the ripple doubles. The stroke along the
nib is only where it shows most, since the sine law has its corner at the hairline and passes
the whole of the direction's error to the width.

The property excluded the ends by count, two samples, not by distance. `pen_profile` samples a
stroke at 24 points or two a window, whichever is more, so two samples are 12 px on a 138 px
stroke and 4 px on a 47 px one: on a short stroke the "inner" samples reached well inside the
cut tent. The second assertion broke there, and the first, which never excluded the ends,
breaks at an end at a small angle to the nib (0.141).

## Decision

1. The 0.12 bound is the whole tent's. The property asserts it, sample to sample and against
   the true width, on the samples a window or more from both ends of the stroke, measured
   along the stroke.
2. Every sample, the ends included, is held to twice it, 0.24, by both measures: a cut tent
   reads at least half of what a whole one does. The worst found is 0.202.
3. `pen_profile` is not changed. Reading an end's direction from further in (sliding the tent
   inward so it stays whole) would hold the end to 0.12, but it gives every sample within a
   window of an end the same direction, so a stroke that turns into its terminal would lose
   the turn's width there, and every lettered image would move. A terminal reading its own
   last window is the design; the looser bound at it is its cost.
4. The counterexamples are pinned as `@example`s on the property: the one from the issue, the
   worst found by each of the old assertions, and the worst found at an end.

## Consequences

- The property no longer fails at random on the staircases Hypothesis draws near an end.
- The claim for a wide nib is narrower than ADR 0055 stated it: within 0.12 clear of the
  ends, within 0.24 at them. `pen_profile`'s module docstring says so.
- The bounds are still measured, not proved, and the whole tent's has little room (0.115
  against 0.12). A staircase found past either is a finding about the profile, to be read as
  this one was, not a tolerance to widen.
- The 0.3 bound at the production window (5.46 px) is as ADR 0055 left it.
