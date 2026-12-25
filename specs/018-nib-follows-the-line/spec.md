# 018 — The nib follows the line

GitHub issue: [#76](https://github.com/findlaywebb/pyntpot/issues/76). Decision record:
ADR 0097 (`docs/decisions/0097-the-nib-may-follow-the-writing-line.md`).

## Problem

A name set along a path has each glyph turned onto the path's tangent, but the nib stays
at its angle from the page, so a name written down a steep road has its thick and thin
strokes where the page puts them and not where the letter would. The maintainer kept that
look (`specs/001-port/p10-triage.md`, Q4) and recorded the turning nib as a candidate.

## What this adds

- `NibStyle.label_pen_follows_line: bool = False`. On, a glyph written along a path is
  stroked with the nib's angle plus the glyph's tangent angle. A theme's `nib` group takes
  it as a key.
- `Mark.line_angle: float = 0.0`, the angle of the line a glyph stroke was written along
  (radians from the page's horizontal, y down). `Hand.write` sets it on the strokes of a
  name set along a path, to the tangent of the glyph the stroke belongs to; a flat block's
  strokes and every mark that is not a glyph carry 0.

## Acceptance criteria

1. Off (the default) the output is byte-identical: no pinned image, plate hash or digest
   moves. `label_pen_follows_line` is named in `DIGEST_OMITS_AT_DEFAULT`; the pinned
   `NibStyle` field digest in `test_style_groups.py` moves, as it did for earlier fields.
2. On, "Lyn" written along a straight path at any angle in `[-pi, pi]` has, for each
   stroke, the width profile of the same stroke written along a horizontal path (the flat
   name), within `1e-4` (property test; the tolerance is justified in the test's docstring).
3. Without the switch the same property fails by a wide margin (a test shows the difference
   exceeds 0.1), so the property cannot pass by being vacuous.
4. A flat block's profiles are the same bit for bit with the switch on and off.
5. With the switch off, `line_angle` moves no profile.
6. `Hand.write` sets `line_angle` to the tangent per glyph, including on a bent path.
7. The field is in the style reference and the theme schemas; the page on the hand and the
   nib describes it; the note `docs/features/letters-nib-follows-writing-line.md` is deleted.
8. A name painted down a steep line with the switch off and on has been looked at.

## Out of scope

Turning the default on (the maintainer's ruling stands); turning the nib with the stroke
inside a glyph (the nib is held at a fixed angle to its glyph, as in a flat block); the
leader, span and tick marks, which have no profile.
