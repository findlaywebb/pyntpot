# 018 — plan review (self-review)

No agent tool was available to spawn the plan-reviewer; this is a sceptical read of plan
revision 1 against `.claude/agents/plan-reviewer.md`, checked against the code.

**Verdict:** SOUND-WITH-FIXES. The one thing to change: do not fold the tangent into
`Mark.pen`, as the note's "possible shape" allowed.

## [BLOCKING]

1. **Folding into `Mark.pen` breaks "off is byte-identical".** `pen` is also read for the
   page-fixed nib, so with the switch off the tangent would still be added. It would also
   change the pinned `Mark.pen` values the triage records. Fixed: a separate `line_angle`
   field, which the nib reads only when the style asks.

## [SHOULD-FIX]

2. **Sign.** Revision 1 said "add the tangent" without showing it is not "subtract". Fixed:
   the plan derives it from `_along`'s rotation and the test proves it by comparing against
   the horizontal path's profile at every angle, which fails for either sign error.
3. **The property needs a reference that is really the flat name.** A flat block draws its
   glyphs with a slightly different drift and a block tilt, so it is not a rotation of a
   name along a path. The reference is the same name, from the same generator state, along a
   horizontal path (tangent 0), which is a pure rotation of the turned name. Flat text
   itself is covered by a separate test (switch on equals off, bit for bit).
4. **The tolerance must not be able to hide the effect.** Fixed: a test shows that without
   the switch the same comparison differs by more than 0.1, against a tolerance of 1e-4.
5. **The pinned `NibStyle` digest moves** with an added field; precedent is ADR 0086, which
   updated the pinned digest for `BrushStyle`. Taken as the repo does.

## [CONSIDER]

6. Reading the tangent per stroke point on a curved path, so a glyph's nib turns within it,
   was left out: a pen holds its angle across a letter, and the per-glyph tangent is the
   angle the glyph is drawn at.
