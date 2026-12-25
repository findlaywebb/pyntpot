# 015: plan

One commit a step, in this order; steps 1 to 5 move no pixel.

| Step | Files | Proof |
|---|---|---|
| 1. #115 | `lettering/placement_lines.py` (new, split from `placement_costs.py`), `placement_flat.py`, `placement_water.py`, their callers | Dumps of all six places equal; CPU time before and after |
| 2. Prices | `maps/style_placement.py` (new), `style_groups.LetteringStyle.placement`, `theme_ranges.py`, the schema, `style-fields.md`, every `placement_*` module | Dumps equal; digests equal; ADR 0089 |
| 3. Report | `lettering/placement_report.py` (new), `placement_flat.py`, `placement_along.py`, `placement.py`, `pipeline.py` | Dumps equal; terms add up to the cost |
| 4. Compare | `maps/cli_compare.py` (new) or the like, `cli.py`, `docs/reference/cli.md` | Runs through `cli.main` in a test |
| 5. Repair switch | `lettering/placement_repair.py` (new), one field on `LetteringStyle` | Dumps equal with it off |
| 6. Backing wash off furniture | `lettering_marks.py` | ADR 0090; before and after images |
| 7. #132 | `picks_settlements.py`, `picks.py` | Images; pinned labels |
| 8. #52 | `style_placement.py`, `placement_flat.py` | Images; metrics |

Left alone: `ink`, `letters`, the painter, `spans.py`, `span_*`, `picks_rivers.py`,
`picks_roads.py`, and every file under `docs/images/` and `tests/golden/lynmouth/`.

## How each step is checked

A script outside the repository letters the six recorded places (Lynmouth, Skye, Ambleside,
Yr Wyddfa, Oxford, Y Fenni) and writes the `repr` of every `Label` and `Span`; two runs are
compared byte for byte. From step 6 the composed cards are also looked at, before and after.
