# 037: tasks

Stage 1:

- [x] Study the scans at full size; prototype until single strokes stand beside them
- [x] Spec and plan
- [x] Plan review; its findings in the plan

Stage 2:

- [x] `tuft.py`, `tuft_path.py`, `tuft_hairs.py`, `tuft_marking.py`; tests; crops beside the scans on a real `Sheet`; 5,000 needles timed
- [x] `INK_TONES`; exports, surface snapshot, ADR 0116, reference page, references, glossary
- [x] `INK_PIGMENTS`, both schema files, the pages that count pigments; needs 031's `covers`
- [x] `ink_strokes_kit.py` and `ink_plants_kit.py`; tests
- [x] Short strokes marked together: 5,000 needles in 7 s of processor time
- [x] Plum flowers in several states, and water lines in groups, in the kits
- [x] `woodblock.py`, `wood_fields.py`; tests
- [x] A wide brush on a steady curve stays open on a small proof: its swing is measured in cells of the grid
- Dropped: `gilding.py`, gold leaf. Two finished prints were worth more in the time left. Its criterion in the spec is not met,
  and `still-to-come.md` in the skill `paint-a-picture` names the gap
- Dropped: `sealing.py`, a seal in the package. The pictures needed two neutral seals in relief, and `seal` in `ink_page_kit.py`
  presses them. No seal is cut sunk, nor from any figure, so its criterion is met only in part
- [ ] Mutation-test the new functions. Sampled only: 107 of 4,232 mutants, one or more in each of the 74 functions of the brush and the
  block. 89 were killed by the tests as they stood, 13 more by the pinned marks or by tests written for them. Five are left:
  - Equivalent: `strict=` dropped or turned off in two `zip`s over lists made to one length (`Ground._parted`, `Hairs._clumped`)
  - Equivalent: the tiles of the grid set out from cell 1 and not 0 (`_set_out`), since each is read back from where it was put
  - Equivalent but for rounding: a stroke's numbers held in double precision until the cast at the end (`Hairs._each`)
  - Not equal to the bit, and too small to see: the baren's window left open to the right (`_baren`). It only saves time; what it
    cuts off is under a thirtieth of a cord, or 0.3% of the tone

Stage 3, the pictures:

- [x] A kit for the page: `ink_page_kit.py`, absorbent paper, wet and dry ink and our own seals, in place of `east_asian_kit.py`.
  `block_print_kit.py` and `shower_figures_kit.py` for the prints
- Dropped: columns of text, font subsets and their licences. No picture carries a text, so no font was added
- [x] Seven pictures of the ten planned: `water_studies`, `pines_in_mist`, `clear_morning`, `sudden_shower`, `enso`,
  `bamboo_in_wind`, `flower_album`. The other three were dropped for time. `clear_morning` and `sudden_shower` are from memory and
  were not set beside a scan. A great wave was tried and dropped: its foam did not come from a rule in two tries
- [x] The skill: how to paint in ink, and how to print from a block
