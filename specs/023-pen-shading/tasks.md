# 023 — tasks

- [x] `hatch`; tests
- [x] `ink_lines`; tests
- [x] Exports, surface snapshot, ADR 0107, reference, glossary
- [x] Mutation-test the changed functions

## Mutants left alive

`tests/unit/ink/test_pinned_marks.py` pins what each mark paints on a small sheet, and kills most
of what the first run left. The rest change nothing that a caller can see:

- `strict=` on lists built side by side, and a `dtype` that is `float64` either way.
- `_Placed.near` looking in a cell too many, and one more row and column of cells: what it finds
  there is still measured. A test holds it to a search of every point.
- `/ sense` for `* sense` in `_Field.run`: the sense is 1 or -1.
- The angle that `_read` writes where nothing is drawn, and the `initial` of a maximum that is only
  compared with 1.
- `<` for `<=` at the plate's edges and at a turn of exactly a right angle in `_Field.run`: a
  stroke's points are never exactly there.
