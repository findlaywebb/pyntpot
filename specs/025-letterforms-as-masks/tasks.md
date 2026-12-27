# 025 — tasks

- [x] `align` along a path; tests
- [x] `Hand.cover`; tests
- [x] Surface snapshot, ADR 0109, glossary
- [x] Mutation-test the changed functions

## Mutants left alive

`tests/unit/letters/test_hand_pinned.py` pins where the letters go, written and filled. The rest
change nothing that a caller can see:

- `None` for `False` in `whole`, `role` left at its own default, and a trace of `None`, which
  `OutlineFont` reads as an outline.
- The arguments of a draw in `_glyph` that is made only to move the generator on.
- The width of a flat block in `_flat`: it is added once and taken away once, so a row's place does
  not depend on it.
