# 016 — plan

Revision 2 (after `review-plan.md`).

## Prescribed decisions

### The cover order (#147)

- `CoverStyle.cover_order: tuple[str, ...] = COVER_ORDER`, the name `Layers.cover_order`
  already has. It leaves `CONSUMER_ONLY`, which lists fields nothing reads.
- `maps.cover.cover_order_problems(order) -> tuple[str, ...]` holds the one rule: every
  class of `COVER_ORDER` once. The theme checker records each message at
  `cover.cover_order`; `CoverStyle.__post_init__` raises `ValueError` with the first.
- `layers.build_basemap` reads `style.cover.cover_order`. The painter keeps reading
  `Layers.cover_order`, so a basemap paints in the order of the style it was fetched with;
  `pipeline`'s docstring says so.
- The field joins `DIGEST_OMITS_AT_DEFAULT`.
- The schema node is an array of the twelve classes, each once.

### The pin (#149)

- Five flat fields on `LetteringStyle`, all in `DIGEST_OMITS_AT_DEFAULT`.
- `LetteringStyle` moves to `maps/lettering_style.py`: `style_groups.py` would pass 400 lines.
- A new `maps/lettering_pins.py` draws the icon and cuts the leader. `pin()` stays in
  `lettering_furniture` and gains a radius. The default path makes the same draws in the
  same order.
- `marks` and `label_marks` take the lettering style by keyword, the default one when it is
  not given.
- Ranges: `pin_size_mult` above 0, `pin_gap_mult` 0 or more.

## Files to touch

`maps/cover.py`, `layers.py`, `pipeline.py` (docstrings), `style.py`, `style_groups.py`,
`theme_checker.py`, `theme_vocab.py`, `theme_ranges.py`, `theme_schema.py`,
`theme_schema_tables.py`, `lettering_furniture.py`, `lettering_marks.py`, the one call in
`lettering/pipeline.py`, the two new modules, the schema copies, the public surface, their
tests, `write-a-theme.md`, `style-fields.md`, `GLOSSARY.md` and its generated files, ADRs
0053, 0067, 0092 and 0093, and the two notes (deleted).

## Files to leave alone

`maps/lettering/placement*`, the water and road painters, `letters/`, `ink/`,
`tests/golden/`, `docs/images/`, the packaged themes, `CHANGELOG.md`.

## Test plan

- `test_cover_order.py`: the default pinned, a theme's list whole and inherited, each
  refusal at its line, the digests it moves, Lynmouth's basemap in a reversed order, a quad
  in a campus painted both ways.
- `test_lettering_pins.py`: each icon's shape, facing, angle, size and gap, where the leader
  stops, each refusal at its line, the digests, and the default marks equal to today's.
- The existing pins (`test_lettering_furniture.py`, the default digests) pass unedited.
- `repaint.py` on Lynmouth and the Oxford card reports nothing moved.
- By eye: Oxford in two other orders, and every icon on a real card.
