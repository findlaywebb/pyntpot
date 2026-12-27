# 0109 — Letterforms as masks, and a name set about the middle of its path

Status: accepted

No issue. Follows spec 025. Amends 0068 and 0098: `Hand` gains `cover`, and a `Setting` along a path
takes any `align`.

## Context

The hand gave strokes for a nib. A title painted as a wash, its letters filled and pooled at their
edges, needs the letters as a coverage mask, and there was no public way to one. And a name along
a path always started at the path's start, so to centre a label on an arc the caller had to
measure the text and cut the path.

## Decision

- **`Hand.cover(setting, rng, w=, h=)` fills a setting's letters** from the face's outlines, whichever
  trace the hand writes with, by the nonzero winding rule a TrueType face is drawn for.
- **It takes the draws `write` takes**, the pen's tilt included, which it drops. From generators in
  one state the two put the same letters in the same places, so a title may be filled and inked.
- **A glyph is varied whole.** Each of its contours takes the glyph's first draws again, and the hand's
  wander along a stroke is left out, since it would part the ends of a ring.
- **A setting along a path takes `align`.** `middle` centres the text on the path's length and `end`
  stops it at the path's end. A text longer than its path starts at the start whichever is asked.
  `lines` along a path is still refused.

## Alternatives

- **A function that takes marks from an `outline` hand and fills them.** Those marks are varied stroke
  by stroke, so a counter drifts in its letter and can cross the letter's edge.
- **Filling the pen's strokes widened.** It gives a fat pen line, not the face's letter.

## Consequences

- `Setting(path=..., align="middle")` raised before and is accepted now. Nothing that was accepted changes, and
  a name set from the start writes the marks it wrote.
- No golden, docs image or pinned hash moves. The map's lettering chooses its own place on a line and passes
  `start`.
