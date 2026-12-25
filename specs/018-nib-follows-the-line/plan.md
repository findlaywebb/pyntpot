# 018 — plan

Revision 2 (after `review-plan.md`).

## Approach

The glyph's tangent angle is data the hand already has (`_on_line` returns it) and the nib
is the only reader of the nib's angle (`letters/nib.py::_items`). So the hand records the
angle on each mark and the nib adds it when the style says to.

### Prescribed decisions

- **A new `Mark.line_angle`, not a change to `Mark.pen`.** `pen` is the per-instance wobble
  on the nib's angle, drawn once per name, and every glyph and span mark carries one. Folding
  the tangent into it would change `pen` for every name along a path with the switch off,
  and the angle would then be baked in whether or not a style wants it. `Mark.pen` readers,
  checked by `grep -rn "\.pen\b\|pen="`: `letters/nib.py::_items` is the only reader;
  `maps/lettering_marks.py` writes it for span lines; `ink/brush.py` has an unrelated
  `Brush.pen`.
- **Sign.** Both the nib's angle and the glyph's tangent are `atan2(dy, dx)` in display
  pixels with y down (`pen_profile` compares the nib with `arctan2` of the same frame).
  `_along` maps glyph `(x, y_up)` to `(ox + x cos t + y sin t, oy + x sin t - y cos t)`,
  which is a rotation by `+t` in that frame, so a stroke's direction angle gains `t` and the
  nib's angle gains `+t`. No negation.
- **Where the angle is read.** One angle per glyph, the tangent at the glyph's centre
  (`_on_line` at `pen_x + adv / 2`), the one its strokes are turned by. A bent path gives
  each glyph its own.
- **`_flat` returns 0.0** with each stroke, so `write` builds marks from one shape.
- **No change to `pen_profile`.** It takes one angle; the caller adds.
- **Digests.** `label_pen_follows_line` joins `DIGEST_OMITS_AT_DEFAULT` (ADRs 0035, 0086).
- **Files touched:** `letters/{setting,hand,nib,style,pen_profile}.py` (docstrings in the
  last), `maps/style.py`, both theme schemas, `docs/reference/style-fields.md`,
  `docs/explanation/the-hand-and-the-nib.md`, `tests/architecture/public_surface.txt`, the
  pinned digest and group table in `test_style_groups.py`, `test_digest_omits.py`, the
  hand and setting unit tests, the new property test. **Left alone:** `lettering_marks.py`,
  every painter, `tests/golden/`, `docs/images/`, `CHANGELOG.md`.

## Verification

The property test (acceptance 2 to 5), the hand tests (6), the existing golden-tolerance
suite for criterion 1 plus the repaint check of the lettering images, and a painted name
along a steep line with the switch off and on, looked at.
