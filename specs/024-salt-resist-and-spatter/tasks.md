# 024 — tasks

- [x] `resist`, `salt`, `spatter`; tests
- [x] Exports, surface snapshot, ADR 0108, glossary
- [x] Mutation-test the changed functions

## Mutants left alive

`tests/unit/ink/test_pinned_marks.py` pins what each mark paints on a small sheet, and kills most
of what the first run left. The rest change nothing that a caller can see:

- `strict=` on lists built side by side, and a `dtype` or a `side=` that is the default already.
- A `np.clip` bound that its input never reaches, or an `out=` that only saves a copy.
- One pixel more of room round a crystal or a drop, and a box that starts at the sheet's edge
  rather than at the mark: both are 0 there.
- `>=` for `>` against `_PAINTED`, which part at one exact density.
