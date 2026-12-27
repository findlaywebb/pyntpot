# 029: tasks

Tests first in each. Commit at each tick.

- [x] Study the references at 1:1; prototype the pen, the hand, the tints, the misfit and the axis; measure the batch
- [ ] `grain.py`; tests
- [ ] `Pen`, `pen_path.py`, `pen_inking.py`, and `ink_lines` taking a `Pen`; tests
- [ ] `ruled`, `dashes`; tests
- [ ] `grid_lines`, `box_lines`, `brace`, `arrow`, `engraved_border`; tests
- [ ] `PlacedPoints` moved, `stipple`, `tint`; tests
- [ ] `misfit`, `hand_colour`; tests
- [ ] `stamp_short`, and `ink_lines` using it; property test; benchmark (#284)
- [ ] `axis`, `scale_bar`, `leader`; tests (#283)
- [ ] After spec 028 is merged: `measure_setting` in place of 0.7 of the size in `axis`; the pinned label places still within 2 px
- [ ] Exports, surface snapshot, public API test, ADR 0112, reference, glossary
- [ ] After spec 030 is merged: `examples/hand_drawn_chart.py`, its docs image, the how-to
- [ ] Look at 1:1 beside the references; say what is still wrong
- [ ] Delete the notes for #283 and #284, or rewrite the second with its new numbers
- [ ] Mutation-test the new functions

## Known weak on the prototype

- The crayon tint is coarser and flatter than Nightingale's: hers is darker toward some edges. Try a tone that drifts.
- The hairline grid still breaks a little more often than Playfair's.
- `tint`'s stipple was drawn with dots that grow on a jittered lattice, which shows over 0.6. `stipple` has no lattice, but its dots are one size:
  a dark tone needs a wider pen, so `tint` must choose the pen's width from the pitch.
