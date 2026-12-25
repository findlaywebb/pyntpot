# 011 — Frozen lettering records and a typed features payload

Issues: #191 (`docs/features/maps-lettering-frozen-records.md`) and #192
(`docs/features/maps-typed-features-payload.md`). Two `maps` public-API features in one
branch, #191 first and committed on its own. ADRs: 0077 (#191) and 0078 (#192).

## What

**A (#191).** `letter` returns frozen, keyword-only `Label` and `Span` records. The
placer works on its own mutable records and the public ones are built once, at the end.
A field stays on the public record when the drawing of the name or the mark reads it; a
field only the search for a seat reads leaves it.

**B (#192).** The `Features` protocol returns a typed payload, records of the nodes, ways
and relations the basemap reads, in place of Overpass JSON text. `OverpassFeatures`
parses its reply into it. The fetch cache stores the payload's own JSON form.

## Acceptance criteria

A:

1. `Label` and `Span` are `@dataclass(frozen=True, kw_only=True)`; assigning to a field
   of one raises `FrozenInstanceError`; their sequence fields are tuples.
2. `Label` has no `mark`, `anchors` or `span_range`; `Span` has no `side`, `rank` or
   `offset_px`. ADR 0077 records the drop and closes 0068's exception.
3. Every `Label` and `Span` that `letter` returns is frozen, and a span's `label` is the
   same object as its entry in `Lettering.labels` when it has one.
4. No pixel and no placement moves: `PINNED_LABELS`, the goldens (with
   `--golden-tolerance`) and a before/after dump of the Lynmouth lettering (every kept
   field of every label and span, and the nib plate's bytes) are unchanged.
5. The reference, the glossary, the public-surface snapshot and the keyword-only record
   test describe the frozen records; the feature note is deleted.

B:

6. `Features.features` and `Features.landcover` return a `FeaturePayload`; the records it
   is made of are public, frozen and keyword-only, and exported from `pyntpot.maps`.
7. `OverpassFeatures` returns payloads parsed from its replies, and raises
   `ProviderError` for a reply that is not Overpass JSON. A JSON object with no
   `elements` is an empty payload, as it was read before.
8. A provider written without any Overpass JSON (records built by hand) feeds `fetch`
   and a basemap is built from it.
9. The committed fixture caches under `tests/fixtures/` are read unchanged, their file
   names and keys unchanged, and no golden, plate hash or pinned list moves.
10. The how-to note for writing a provider, the reference, the glossary and the snapshot
    describe the payload; ADR 0078 records the protocol and cache-format change; the
    feature note is deleted.

## Out of scope

- Any change to where a name is placed or how it is drawn.
- A public way to draw from `Lettering` without a hand, or one "path" field folding
  `window`, `flat` and `lift` together.
- A feature vocabulary of pyntpot's own: the payload's tags stay OpenStreetMap's keys and
  values, which is what the basemap classifies by.
- Renaming the cache's payload files or moving its key.
- The curve constants in `maps/lettering/spans*.py` and the offset ladder's "rung" terms,
  which other branches are changing.

## Cut line

If B cannot reach green in about two hours of work it is not landed: its note stays,
extended with what was learned and the proposed record shape, and the branch ships A
alone.
