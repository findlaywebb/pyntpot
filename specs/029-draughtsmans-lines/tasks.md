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
- [ ] Mutation-test the new functions: done for the pens, tints, borders, dashes and labels; not for the batched stamping (below)

## Known weak

- The grain of a crayon's or a mezzotint's tint falls elsewhere on a sheet of another scale, so that criterion of the spec is met in part.
- The crayon's specks show paler paper between them than Nightingale's do: hers go darker than her mean, and a density stops at 1.
- On a proof down to half the size a pencil's or a crayon's line is up to a quarter darker or paler than on the print, and below
  that a crayon's or a fine brush's is darker still (the table in ADR 0112).
- The chart of the how-to beside Playfair's at 1:1: he letters large words on the washes, and rules the line that matters most three
  times. Measured alike, the ruled lines are as broken (15 gaps in 1,000 px, ours 19) and, at one width of picture, the
  stripes of colour as wide (his 3.5 px, from 1.9 to 5.1; ours 3.9, from 1.2 to 5.4).
- `hand_colour` takes its edge from the sheet: on one of the usual damp, 1, it fades over 6 px. On a dry print the painter has to say
  `damp=0.15`.

## Two faults a painter found, mended after the merge

- [x] A stipple's dot takes its size from the tone about it: one dark pixel made a dot of 40 pixels of ink among dots of 8. On by default; six
  mutants of it, tried by hand, are killed. It moves four pictures. In a window of each, painted at full size and brought down to 1,280 px wide, the worst
  16-pixel block moves by 3.6 levels in `radiolaria` and 1.1 in `oak_slice`, over the pin's 1.0, and by 0.5 in `shells_by_number`; in `werner_colours`
  it is under 0.7 before it is brought down. The rest of each was not painted. The swatch `tint-stipple` moves too, and its numbers were taken again.
- [x] `Setting.word_space`, 0 unless given, holds a cursive's words apart. `feathers`, `oak_slice` and `werner_colours` still type
  each space twice, so none of them moves.

## Mutation run

12 modules, 74 functions, 3741 mutants, against the tests as they were at e75a6f58: 638 survived (17%). The tests written since
kill 98 of them, each tried by hand. The other 540 have not been run again, and were sorted by reading:

- 165 change nothing that is painted, or are held by a test the run does not use: an array's type where it is converted anyway (77),
  a pen's setting, now pinned whole (36), an error's wording (20), the name a draw goes by (13), a public default, which
  the surface snapshot holds (10), and `strict=` on lists of one length (9).
- 375 change arithmetic. Of those looked at one by one the usual reasons to call one equivalent are a bound no value reaches, a
  stray drawn with its sign turned, a tie, a window a pixel larger than it need be, and a sample more or less along a line.
  `test_marks_pinned.py`, which notices 28 of the 34 it was tried on, was written for the rest. How many it leaves is not known.

The review before the release changed 53 functions of this spec and of 030, which have some 1,680 mutants that do more than reword a
message. Of 108 of them drawn at random, 20 are of this spec (dashes, the border, the names of lines and of a pen's strokes) and 19
were killed. The one left is the border's default `seed`, which the surface snapshot holds. Four of the numbers those
functions go by were changed by hand as well, and two of the changes make no test fail and, as read, no mark look different: points put on a
hundred-thousandth of a pixel before they name a line, not a millionth, and a dash left out when under a thousandth of a pixel of
it is on its line, not a millionth. The count of 030's is in its own `tasks.md`.

Not run at all: the 65 functions of `stamping_batch`, `batch_deposit`, `batch_fields`, `stroke_path`, `stroke_tip`, `stamping`, `tip`,
`deposit`, `hatching` and `scaled_brush`, some 3470 mutants. Property tests hold the batch to the one-by-one stamp, bit for bit.
