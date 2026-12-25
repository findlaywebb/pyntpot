# 0097 — The nib may follow the writing line

Status: accepted

Issue: #76. Spec: `specs/018-nib-follows-the-line/`. `NibStyle` gains one field, `Mark` one,
and a theme's `nib` group one key.

## Context

A name set along a path has each glyph turned onto the path's tangent, but the nib's angle
is fixed to the page. A name written down a steep road has its thick and thin strokes where
the page puts them and not where the letter would. The maintainer kept that look and asked
for the turning nib as an option (`specs/001-port/p10-triage.md`, Q4).

## Decision

1. `NibStyle.label_pen_follows_line` is off by default. On, the nib's angle for a glyph
   stroke is `label_pen_angle_deg + Mark.pen + Mark.line_angle`, all in display pixels with
   y down.
2. `Mark.line_angle` (radians, default 0.0) is the tangent angle of the line a stroke was
   written along. `Hand.write` sets it, per glyph, for a name set along a path; a flat block
   and every mark that is not a glyph carry 0. It is a separate field because `Mark.pen` is
   the per-instance wobble and is also read with the switch off.
3. `label_pen_follows_line` is named in `DIGEST_OMITS_AT_DEFAULT`, so no style's digest moves
   for its being added. The pinned `NibStyle` field digest in `test_style_groups.py` moves,
   as `BrushStyle`'s did for ADR 0086.

## Rejected

- **Folding the tangent into `Mark.pen`**: it would change `pen` with the switch off.
- **Turning the nib by the stroke's own direction inside a glyph**: a pen's angle to the
  letter is what makes it a pen; that would draw every stroke at one width.
- **Turning the default on**: the maintainer's ruling stands.

## Consequences

- With the switch off nothing moves: the nib reads `line_angle` only when asked.
- With it on, a name along a straight line at any angle has the profile of the flat name,
  stroke for stroke (a property test over angles). A name on a curved path turns the nib
  with each glyph, in steps, not smoothly within one.
- `Mark` and `NibStyle` each gain a field: an additive change to the public surface.
