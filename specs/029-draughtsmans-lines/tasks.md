# 029: tasks

Tests first in each. Commit at each tick. The stages are the plan's.

- [x] Study the references at 1:1; prototype the pen, the hand, the tints, the misfit and the axis; measure the batch
- [x] Plan review: nine points, all taken into the plan

Stage a

- [x] `grain.py`; tests
- [x] `Pen`, `pen_path.py`, `pen_inking.py`, and `ink_lines` taking a `Pen`; tests
- [x] `ruled`, `dashes`; tests
- [x] `PlacedPoints` moved, `stipple`; tests
- [x] `grid_lines`, `box_lines`, `brace`, `arrow`; tests
- [x] `axis`, `scale_bar`, `leader`; tests (#283)

Stage b

- [x] `tint`, set against the scan at two scales; tests
- [x] `misfit`, `hand_colour`, `engraved_border`; tests
- [x] Exports, surface snapshot, public API test, ADR 0112, reference, glossary, for a and b
- [x] Look at 1:1 beside the references; say what is still wrong
- [x] Delete the note for #283

Stage c

- [x] `stamp_many`, and `ink_lines` using it; property test; benchmark (#284)
- [x] Delete the note for #284: the target is met

Stage d

- [x] After spec 028 is merged: `measure_setting` in place of 0.7 of the size in `axis`; the pinned label places still within 2 px
- [x] After spec 030 is merged: `examples/how_to_hand_drawn_chart.py`, its docs image, the how-to, with white lines shown once
- [ ] Mutation-test the new functions

## Known weak

- The crayon's specks show paler paper between them than Nightingale's do: hers go darker than her mean, and a density stops at 1.
- On a proof a pencil's or a crayon's line is up to a quarter darker or paler than on the print.
- The chart of the how-to beside Playfair's at 1:1: he letters large words on the washes, and rules the line that matters most three
  times. Measured alike, the ruled lines are as broken (15 gaps in 1,000 px, ours 19) and, at one width of picture, the
  stripes of colour as wide (his 3.5 px, from 1.9 to 5.1; ours 3.9, from 1.2 to 5.4).
- `hand_colour` takes its edge from the sheet: on one of the usual damp, 1, it fades over 6 px. On a dry print the painter has to say
  `damp=0.15`.
