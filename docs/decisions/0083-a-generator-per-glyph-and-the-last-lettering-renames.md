# 0083 — A generator per glyph

Status: accepted

Issue: #152. Amends ADR 0008 (the draw order of `Hand.write`) and extends ADR 0049 (a
generator per item) to the glyphs of a name. No spec directory: the change is scoped by
its issue note.

## Context

ADR 0049 gave every ring, stroke and bloom a keyed generator of its own, so a change to one
item repaints that item only. The hand was left out. `Hand.write(setting, rng)` drew
everything from the caller's generator in one fixed order (ADR 0008): the pen's tilt, a flat
block's tilt, then for each glyph its drift and, for each of its strokes, the lean, scale,
rotation, nudge and the wander along the stroke. A wander takes a number of draws that
follows the stroke's length, and a glyph has as many strokes as its trace gives it.

So the draws a glyph received depended on how many draws every glyph before it took. A
change to one glyph's strokes moved every later glyph in the name, and moved the furniture
too, because `maps.lettering_marks.label_marks` carries the same generator on into the
leader, the pin, the home mark and the underline. When the skeleton's tails changed only
`D`, `Q`, `3`, `8` and `X`, other glyphs in the same names wandered on the glyph sheet and
in map labels, and the image diffs showed movement nobody had asked for.

## Decision

1. **The caller's generator gives a name only what belongs to the whole name**: the pen's
   tilt, a flat block's tilt, and one seed for its glyphs, in that order. The seed is one
   integer draw below 2**63, taken after the tilts so that neither tilt moves.
2. **Each glyph draws from a keyed generator of its own** (`ink.keyed.keyed_rng`), keyed by
   the name's glyph seed, the glyph's row (0 along a line), its place in the row (every
   character counted, spaces and characters the face lacks included) and its character.
   The glyph's own order is as before: its drift, then for each stroke the lean, scale,
   rotation, nudge and wander.
3. **A glyph is named by its place in its name, not by its geometry.** ADR 0049 names a
   stroke by its points because the painter has no stable ids. A glyph has one: a name is
   a fixed string, and the name's generator is already seeded by the name and where it
   sits. Keying by the pen position was considered and not taken: tracking, the type size
   and every earlier glyph's advance move it, so a width change to one glyph would rename
   the glyphs after it, which is the fault being removed. The character is in the key so
   that a test font, or a later face, that redraws one character under the same name
   changes that character and no other.
4. **`Hand.write`'s signature does not change.** It still takes the caller's generator and
   leaves it positioned for whatever the caller draws next. What changes is the contract:
   the generator is left after the name's own draws, wherever the glyphs took theirs, so
   the furniture drawn after a name no longer depends on the name's glyphs either.
   `Hand.stroke` and `Hand.generator` are unchanged.

## Consequences

- **Every glyph of every lettered image moves once**, because each glyph draws different
  values from its new generator, and the furniture moves once with it, because the
  generator reaches it in a different state. Placement does not move: the placer reads
  measured widths, never the hand's draws. On the Lynmouth card the nine placed labels and
  the spans are field for field what they were; all 194 marks keep their role, ink, size,
  pen tilt, point count and backing wash flag; a glyph point moves by at most 2.7 px (0.13
  of its type size); the three leaders keep both ends and bend differently, by up to 9.9 px
  at the middle, and each pin's gap turns to face its leader's new bend.
- The lettered goldens, the docs images that hold lettering and their output hashes are
  regenerated in the regeneration window this change shares with the other pixel-moving
  fixes merged beside it (ADR 0052's procedure). No style digest moves: no style field
  changes.
- `tests/unit/maps/test_lettering_furniture.py` re-pins the two ends of one pin's ring:
  the leader's ends are as pinned, the ring's gap faces the new bend.
  `tests/unit/letters/test_hand_glyph_streams.py` pins the first and last points of a name
  written along a line and flat, and proves the property: one extra stroke on one
  character leaves every other glyph's marks, and the caller's generator, identical.
- A caller that passed one generator to several `write` calls and drew from it between
  them gets different numbers from it, once. A caller that seeds a generator per name, as
  the pipeline and every example do, sees only the glyphs change.
- One `write` makes a generator a glyph: about 30 microseconds each, 0.5 ms on a
  19-character name that took 2.6 ms.
- GLOSSARY's keyed generator names the glyph's words.
