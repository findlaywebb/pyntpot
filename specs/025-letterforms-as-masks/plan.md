# 025 — plan

## Approach

`letters` only. ADR 0109 records the change to the public surface.

- `Hand.cover(setting, rng, *, w, h) -> np.ndarray`: the setting's strokes from the face's outline
  trace, whichever trace the hand has, filled with `ink.raster.fill_cov` (nonzero winding, as a
  TrueType face means its contours). The outline font is opened by `load_font`, which caches it.
  `_along` and `_flat` take the font and a `whole` flag. With `whole`, each contour of a glyph
  starts its glyph's keyed generator afresh, so every contour takes the same draws and the glyph
  moves as one; the hand's wander (`Hand.stroke`) is left out, since it would open the ring's ends.
- `Setting.__post_init__` refuses only `lines` with a path. `_along` starts at 0, at half the
  room left over, or at all of it, by `align`; never before the path's start.

## Files to touch

- `src/pyntpot/letters/hand.py`, `src/pyntpot/letters/setting.py`, `src/pyntpot/letters/__init__.py` (docstring)
- `tests/unit/letters/test_hand_cover.py`, `tests/unit/letters/test_setting.py`,
  `tests/unit/letters/test_hand_path_align.py`
- `docs/decisions/0109-letterforms-as-masks.md`, `GLOSSARY.md` (letter cover), generated glossary,
  `tests/architecture/public_surface.txt`

## Files to leave alone

- `trace.py`, `font.py`: both traces are there already.
- `maps/lettering/`: placement chooses its own windows along a line and passes `start`.

## Test plan

An "O" has a hole and its area is near the face's own (within 6%); a centreline hand and an outline
hand give the same cover for the same generator; the counter of an "O" keeps its place in the letter over 20 seeds
(centroids of ring and hole within 1% of the size); cover plus `wash` paints. Path: on a straight path the marks'
centre is the path's centre for `middle` and its end for `end`, within a tenth of the size;
`start` equals a pinned literal of today's marks; `lines` refused.

## Delegation

None but the gates.

## Decisions

- A method on `Hand`, beside `write`: it needs the hand's face and seed, and takes the same
  setting, so a title may be both filled and inked.
