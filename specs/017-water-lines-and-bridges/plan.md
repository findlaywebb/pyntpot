# 017 — plan

## Approach

Three separate commits, in this order. The first two move no pixel at the defaults.

### #210 Water-lines (`maps/painter/water_lines.py`, new)

- `line_distances(style)` gives each line's distance in display pixels;
  `shore_lines(water, distances, scale)` traces them; `water_lining(job, stack, cover)`
  returns one ink layer or `None`.
- `paint_lakes` appends the lakes' layer to `stack.trimmed` after their wash, and
  `_wash_plate` appends the sea's to `over` after the sea's.
- The field is `chamfer_distance` over the lakes and sea together, blurred, sampled every two
  display pixels, traced with `contours.marching_squares`. No tracer is written.
- A point is kept where the greatest distance one gap further on exceeds the line's by 0.75 of
  the gap. A ring is turned to start at a dropped point, so it is not cut at its own start.
- Fields: `water_lines`, `water_line_gap_px`, `water_line_growth`, `water_line_width_px`,
  `water_line_brush`, all in `basemap` and all in `DIGEST_OMITS_AT_DEFAULT`.

### #209 Bridges (`maps/painter/bridges.py`, new)

- `_road` in `osm_elements.py` marks the rows of a way whose `bridge` tag is set and not `no`.
  The payload already carries the tag (`FeatureWay.tags`, ADR 0078), so the query, the payload
  and the cache do not change.
- `basemap_strokes.bridges_from_paths` turns those rows into the mapped bridge lines, each with
  its road's band. `Layers.bridges` carries them, filled only when the option is on and left
  out of `Basemap.canonical` when empty, so no base hash moves.
- The painter breaks the water between the water ink and the road ink, in `lay_wash`. The
  painted river is several times wider than the real one, so the length of a bridge is read
  off the drawn road where the painted water crosses it, near the mapped bridge, and not off
  the mapped bridge's own length.
- One field, `bridge_gap_px`, 0 by default.

### #247 Lake blooms (`maps/painter/water.py`)

- The lakes' `Blooms` get the sea's `edge_clear`, and a radius held to what the widest water on
  the card can seat. Changed while implementing: the plan was a clearance alone, chosen by
  looking. Measured on seven cards, the sea's 1.6 leaves no lake a seat, and 0.8 still lets the
  shore cut the bloom.

## Files to touch

`style_groups.py`, `style.py`, `theme_ranges.py`, `theme_vocab.py`, `basemap.py`, `layers.py`,
`basemap_strokes.py`, `osm_elements.py`, `painter/{water,plates,effects}.py` and the two new
painter modules; their tests; the schema, the public surface snapshot, `style-fields.md`, one
how-to, the glossary, three ADRs and the three notes.

## Files to leave alone

`src/pyntpot/ink`, `src/pyntpot/letters`, `maps/lettering`, `maps/cover.py`, the providers and
the cache, `examples/themes`, `docs/images`, `tests/golden`.

## Test plan

- Water-lines: distances pinned; a straight shore, a channel, an arm, two lakes and an island
  on synthetic masks; the default lays nothing; the lines fade and keep to the water.
- Bridges: tagged, untagged and dry crossings on the tiny card; the canonical text with and
  without bridges; the Oxford and Y Fenni payloads as committed.
- Blooms: a lake's twin of the sea's test, watched failing first.
- `tests/golden/repaint.py` on the images the changes can reach: byte-identical after each of
  the first two commits, and the list of moved images after the third.
- Looked at by eye at 900 pixels on every committed fixture the change reaches.

## Self-review

Against `.claude/agents/plan-reviewer.md`; no agent was available to run it afresh.

- **[SHOULD-FIX, folded in]** Taking a bridge's length from OpenStreetMap would draw a gap
  narrower than the painted river. The plan reads it off the painted water instead.
- **[SHOULD-FIX, folded in]** A road beside a river can lie inside the painted water for its
  whole length; the reach past a mapped bridge must be capped.
- **[SHOULD-FIX, folded in]** A new `Layers` field changes `canonical` for every basemap; an
  empty one is left out.
- **[CONSIDER, accepted as a limit]** A basemap fetched with bridges off holds none, so turning
  them on needs `fetch` again. It reads the same cached payloads and requests nothing, as a
  change of `roads` or `rivers` does today.
- The decision that will age worst is one gap width for every road class.
