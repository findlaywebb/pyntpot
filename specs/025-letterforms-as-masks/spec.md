# 025 — Letterforms as masks

Decision record: ADR 0109. First used by spec 026.

## Problem

The hand gives strokes for a nib. A title painted as a wash, its letters filled and pooled at
their edges, needs the letters as a coverage mask, and there is no public way to one. And a name
along a path always starts at the path's start, so to centre a label on an arc (a dial, a star
chart) the caller has to measure the text and cut the path.

## Acceptance criteria

- [ ] `Hand.cover(setting, rng, w=, h=)` returns the setting's letters filled, 0 to 1, for `wash`.
      Counters are open. It gives filled letters whichever trace the hand writes with.
- [ ] A filled letter is varied whole: its counter moves with its outline.
- [ ] A setting along a path takes `align="middle"` and `"end"`: the text is centred on the
      path's length, or ends at its end. `"start"` writes the marks it writes today.
- [ ] `lines` with a path is still refused. No golden, docs image or pinned hash moves.

## Out of scope

- Kerning, justified text, a second face.
