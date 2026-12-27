# 029: tasks

Tests first in each. Commit at each tick. The stages are the plan's.

- [x] Study the references at 1:1; prototype the pen, the hand, the tints, the misfit and the axis; measure the batch
- [x] Plan review: nine points, all taken into the plan

Stage a

- [ ] `grain.py`; tests
- [ ] `Pen`, `pen_path.py`, `pen_inking.py`, and `ink_lines` taking a `Pen`; tests
- [ ] `ruled`, `dashes`; tests
- [ ] `PlacedPoints` moved, `stipple`; tests
- [ ] `grid_lines`, `box_lines`, `brace`, `arrow`; tests
- [ ] `axis`, `scale_bar`, `leader`; tests (#283)

Stage b

- [ ] `tint`, set against the scan at two scales; tests
- [ ] `misfit`, `hand_colour`, `engraved_border`; tests
- [ ] Exports, surface snapshot, public API test, ADR 0112, reference, glossary, for a and b
- [ ] Look at 1:1 beside the references; say what is still wrong
- [ ] Delete the note for #283

Stage c

- [ ] `stamp_short`, and `ink_lines` using it; property test; benchmark (#284)
- [ ] Delete the note for #284 if the target is met, or rewrite it with its new numbers

Stage d

- [ ] After spec 028 is merged: `measure_setting` in place of 0.7 of the size in `axis`; the pinned label places still within 2 px
- [ ] After spec 030 is merged: `examples/hand_drawn_chart.py`, its docs image, the how-to, with white lines shown once
- [ ] Mutation-test the new functions

## Known weak on the prototype

- The crayon tint is coarser and flatter than Nightingale's: hers is darker toward some edges. Try a tone that drifts.
- The hairline grid still breaks a little more often than Playfair's.
- `tint`'s stipple was drawn with dots that grow on a jittered lattice, which shows over 0.6. `stipple` has no lattice, but its dots are one size:
  a dark tone needs a wider pen, so `tint` must choose the pen's width from the pitch.
