# 011 — plan

Revision 2: `review-plan.md`'s findings are folded in. Single-threaded; no delegation.
Slice A lands and is committed before slice B starts.

## Slice A (#191): frozen `Label` and `Span`

### Approach

The placer keeps mutating records, but they stop being the public ones.

- New module `src/pyntpot/maps/lettering/drafts.py`: `LabelDraft` and `SpanDraft`,
  `@dataclass(kw_only=True)`, mutable, with exactly today's `Label` and `Span` fields and
  defaults (lists stay lists), the `text_lines`, `lx`, `ly` and `ground` properties, and
  one function `finished(labels, spans) -> tuple[tuple[Label, ...], tuple[Span, ...]]`
  which builds each public record once. It keeps a memo by `id()` of the draft, valid
  because every draft is alive for the whole call, so a span's label and its entry in the
  label list come out as one object. A span whose name the placer dropped still carries
  its draft; that draft is finished for the span alone, which is what is drawn today.
- `src/pyntpot/maps/lettering/label.py`: `Label` and `Span` become
  `@dataclass(frozen=True, kw_only=True)`.
  - `Label` fields, in today's order: `name, kind, why, px, py, tier, size, box, tx, ty,
    anchor, leader, lines, baseline, window, flat, lift, in_water, feature_px, intent`.
    `lines: tuple[str, ...]`, `baseline` and `window: tuple[Point, ...]`, all defaulting
    to `()`. The `text_lines`, `lx` and `ly` properties stay; `text_lines` returns a
    tuple. Dropped: `mark`, `anchors`, `span_range`.
  - `Span` fields: `name, kind, why, intent, i0, i1, line, ticks, label`.
    `line: tuple[Point, ...]`, `ticks: tuple[tuple[Point, ...], ...]`. `ground` stays.
    Dropped: `side`, `rank`, `offset_px`.
  - The rule for what stays: the drawing (`maps/lettering_marks.py`,
    `lettering_furniture.py`, `lettering_window.py`) reads it, or it says what the name
    is (`why`, `i1`). Checked by grep on the base: none of the six dropped fields is read
    outside `maps/lettering/`, and `tx`, `ty`, `window`, `flat`, `lift`, `in_water`,
    `baseline` and `feature_px` are each read by the drawing.
- The placer (`maps/lettering/` except `label.py`) is retyped from `Label`/`Span` to
  `LabelDraft`/`SpanDraft` and constructs drafts. The constants (`TIER_*`, `NO_LEADER`,
  `SPAN_GROUND`, `SPAN_EFFORT`, `OFF_PAPER_DROPPED_KINDS`, `Measure`) stay in `label.py`
  and `drafts.py` imports them. No statement other than a type name, a constructor name
  or an import changes in the placer.
- The drawing takes the frozen records. Where it hands a tuple field to code that wants
  a list (`lettering_window.baseline` returning `lb.window` and resampling
  `lb.baseline`; `span_marks` stroking `span.line` and each tick), it makes a list at
  that point, so every value reaching the hand is equal to today's.
- `placement_lift.lift_px` and `lift_baseline` are the only functions both the placer
  and the drawing call with a label; they are typed `Label | LabelDraft`. No protocol
  (rule of three).
- `lettering/pipeline.letter` calls `finished(placed, spans)` once, after `place`, and
  hands the frozen records to `draw_plate` and to `Lettering`. `draw_plate` takes
  `Sequence[Label]` and `Sequence[Span]`.
- `maps/attribution.py` already builds a `Label` for the drawing from kept fields only.

### Files to touch

`maps/lettering/label.py`, new `maps/lettering/drafts.py`, every placer module that
names `Label` or `Span` (`notes`, `picks*`, `placement*`, `span_ends`, `span_sides`,
`spans`, `label_sizing`, `pipeline`), `maps/lettering_marks.py`,
`maps/lettering_window.py`, `maps/lettering_furniture.py` (types only, if at all).
Tests: the placer's tests, `tests/support/basemaps.py`, `tests/fixtures/sweep_span_scale.py`,
`span_sweep_score.py` and their test move to the drafts where they feed the placer; new
`tests/unit/maps/lettering/test_drafts.py`; `tests/unit/maps/test_records_keyword_only.py`.
Docs: ADR 0077 and its index row (0068's row says it is amended), `docs/reference/maps.md`,
the glossary if it states mutability, `tests/architecture/public_surface.txt`
(regenerated), delete `docs/features/maps-lettering-frozen-records.md`.

### Files to leave alone

`tests/golden/` images and hashes, `docs/images/`, `maps/lettering/span_line.py`,
`span_clear.py`, and the constants and "rung" wording in `spans.py` and `span_sides.py`
(only type names change there), ADR 0068's body (0077 amends it), earlier specs.

### Test plan

Red first, in `test_drafts.py` and `test_records_keyword_only.py`:

- assigning to a `Label` or `Span` field raises `FrozenInstanceError`;
- the six dropped fields are not fields of the public records;
- `finished` copies every kept field at pinned literal values and turns lists to tuples;
- `finished` gives a span's label and the same draft in the label list one object;
- `letter` on the Lynmouth fixture returns only frozen records (in the golden-marked
  `TestLetter`, beside `PINNED_LABELS`).

Proof that nothing moved: `dump.py` (kept in the session scratchpad, not the repository)
recorded on the untouched base every field of every label and span and the nib plate's
sha256 for the Lynmouth fixture, with no annotations and with three span requests. After
the change the same script must give the same value for every kept field (a list and a
tuple are the same JSON) and the same plate hash. Then the lettering unit tests, the
golden-marked tests with `--golden-tolerance`, and the whole gate stack.

Mutation testing: slice A changes no `ink` or `letters` function, so none is owed.

## Slice B (#192): a typed features payload

### Approach

- New module `src/pyntpot/maps/providers/payload.py` with public, frozen, keyword-only
  records, exported from `pyntpot.maps`:
  - `FeatureNode(id: int, lat: float, lon: float, tags: Mapping[str, str])`;
  - `FeatureWay(id: int, points: tuple[tuple[float, float], ...], tags)`, the points as
    `(lat, lon)` in the way's order;
  - `FeatureRelation(id: int, members: tuple[FeatureMember, ...], tags)` with
    `FeatureMember(role: str, points: tuple[tuple[float, float], ...])`, one per member
    that has geometry, in the relation's order;
  - `FeaturePayload(elements: tuple[FeatureNode | FeatureWay | FeatureRelation, ...])`,
    in source order, because the basemap's lists follow the payload's order.
  `FeaturePayload.to_json()` and `FeaturePayload.from_json(text)` are the cache's file
  format, as `ElevationGrid`'s are for the elevation file. The format is the subset of
  Overpass JSON the basemap reads (`{"elements": [{"type", "id", "tags", "lat", "lon",
  "geometry": [{"lat", "lon"}], "members": [{"type", "role", "geometry"}]}]}`), so a
  cache written by an earlier version, and every committed fixture, is read by
  `from_json` unchanged. File names and the key do not change: the key hashes the
  provider's `id`, which still names what the provider asks for. `from_json` drops what
  the basemap never read: a `null` geometry point, an element of another type, any other
  key. Each drop is checked against the readers on the base before it is written, by
  reading every committed fixture both ways and comparing what the readers see.
- `Features.features` and `.landcover` return `FeaturePayload`. `OverpassFeatures`
  parses its reply with `FeaturePayload.from_json` and raises `ProviderError` when it
  cannot. `Cache.ensure` writes `payload.to_json()`.
- Every reader of a cached payload reads records, not dicts, through
  `FeaturePayload.from_json(path.read_text())`: `maps/osm.py`, `maps/osm_elements.py`,
  `maps/cover.py`, `maps/candidates/roads.py`, `places.py`, `export.py`.
- Geometry reaches the projection as the same floats in the same order, so no layer and
  no pixel moves.
- Reading 35 MB of fixtures into records is slower than reading dicts. The cost is
  measured on the largest fixture before the readers are moved; if `fetch` on it slows
  by more than a tenth, that is reported, not hidden, and no benchmark budget is touched.

### Files to leave alone

The fixture payload files, `tests/golden/`, `docs/images/`,
`maps/providers/opentopodata.py`, the `Elevation` protocol, the cache key.

### Test plan

Red first: `tests/unit/maps/providers/test_payload.py` (round trip at pinned literals;
an Overpass-shaped text reads to the pinned records; malformed text raises),
`test_overpass.py` (returns a payload; a reply that is not Overpass JSON is a
`ProviderError`), `test_cache.py` (the file written is the payload's JSON), and one test
that a provider of hand-built records feeds `fetch`. The readers' tests move from dict
elements to records. Proof nothing moved: the `Basemap.canonical()` sha256 of every
fixture that `fetch` builds in the tests, recorded on slice A's commit and compared
after; the goldens with tolerance; the gate stack.

### Cut line

Checked at the two-hour mark of slice B, and earlier if the readers' tests show the
refactor is larger than the six modules named. On a cut, slice B's source edits are
dropped and the note is rewritten with the record shape above and what was learned.
