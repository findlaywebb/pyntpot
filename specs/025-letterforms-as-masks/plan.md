# 025 — plan

## Approach

`letters` only. ADR 0109 records the change to the public surface.

- `Hand.cover(setting, rng, *, w, h) -> np.ndarray`: the setting's letters from the face's outline
  trace, whichever trace the hand has, filled with `ink.raster.fill_cov` on `Canvas.pixels(w=w, h=h)`
  (nonzero winding, as a TrueType face means its contours). `fill_cov` has y up, so each point goes in as `(x, h - y)`.
  The outline font is opened by `load_font`, which caches it.
- `cover` draws the pen's tilt first and drops it, so `write` and `cover` from two generators in one
  state set the same letters in the same places, and a title may be filled and then inked.
- `_along` and `_flat` take the font and a `whole` flag. With `whole`, each contour of a glyph starts its glyph's keyed
  generator afresh, drift first, so every contour takes the same draws and the glyph moves as one;
  the hand's wander (`Hand.stroke`) is left out, since it would open the ring's ends.
- `Setting.__post_init__` refuses only `lines` with a path, as "a setting along a path writes one line".
  `_along` starts at 0, at half the room left over, or at all of it, by `align`; never before the path's start.

## Files to touch

- `src/pyntpot/letters/hand.py`, `src/pyntpot/letters/setting.py` (module, class and attribute docstrings too),
  `src/pyntpot/letters/__init__.py` (docstring)
- `tests/unit/letters/test_hand_cover.py`, `tests/unit/letters/test_hand_path_align.py`;
  `tests/unit/letters/test_setting.py`: the `path-with-align` case leaves the refusals and the
  `path-with-lines` message is shortened, because the rule they pin is what this spec changes
- `docs/decisions/0109-letterforms-as-masks.md`, `GLOSSARY.md` (letter cover), generated glossary,
  `tests/architecture/public_surface.txt`

`docs/reference/letters.md` already has a directive for `Hand` and `Setting`.

## Files to leave alone

- `trace.py`, `font.py`: both traces are there already.
- `maps/lettering/`: placement chooses its own windows along a line and passes `start`.

## Test plan

- Cover: an "O" has a hole and its area is near the face's own (within 6%); an "L" at a known
  anchor has its foot at the baseline, lower right, which fails if y is flipped; a centreline hand
  and an outline hand give the same cover for the same generator; `cover` and `write` from equal
  generators agree on where each letter is; the counter of an "O" keeps its place in the letter over
  20 seeds; a letter off the plate is cut, not wrapped.
- Path: on a straight path the marks' centre is the path's centre for `middle` and its end for
  `end`, within a tenth of the size; `start` equals a pinned literal of today's marks; a path
  shorter than the text starts at its start for all three; `lines` refused.

## Delegation

None but the gates.

## Decisions

- A method on `Hand`, beside `write`: it needs the hand's face and seed, and takes the same
  setting.
