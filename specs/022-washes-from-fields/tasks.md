# 022 — tasks

- [x] `wash` takes fields; `settle` drawn out; tests
- [x] `charge`; tests
- [x] `wash_cells`; tests
- [x] Exports, surface snapshot, ADR 0106, references, glossary
- [x] Mutation-test the changed functions

## Mutants left alive

`tests/unit/ink/test_pinned_marks.py` pins what each mark paints on a small sheet, and kills most
of what the first run left. The rest change nothing that a caller can see:

- `strict=` on lists built side by side, and a `dtype` of a result that is cast afterwards
  (`charge`, `_spread`, `_run`, `_take_up`, `_table`, `wash_cells`, `checked`).
- A `np.clip` bound that its input never reaches, or an `out=` that only saves a copy (`charge`,
  `soften`, the rim in `wash`).
- `blur` at 2.6 for 1.6 in `soften`: both round to a box of 2 pixels.
- `round(reach, 7)` for 6 in `_run`, one pixel more of room in `_reachable`, and a box that runs
  to the plate's end in `_spread`: the front never gets there.
- `alike` never true in `_run`: it is a shortcut to the same paint, not another result.
- `>=` for `>` against a flow of 0 in `_carry`, which carries nothing either way.
- `=` rather than `|=` in `_borders`, whose array is still empty there.
- `None` for the sheet that `bloom` is handed: `bloom` does not read it.
- `>=` for `>` against `_RIM_PEAK`, and `<=` for `<` against `_MIN_REACH`: they part at one exact
  number, which means nothing on its own.
