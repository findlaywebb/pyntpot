# 0076 — Names say what a thing is: trace, backing wash, points of interest and rail

Status: accepted

Issues: #178, #179, #180, #181, #183, #189, #197. Amends ADR 0008 (`Setting` and `Mark`
field names), ADR 0026 and ADR 0068 (`fetch`, `vector_layers`, `Basemap`, `VectorLayers`
and `Hand` parameter and field names). No spec directory: the change is a batch of renames
and wording, each scoped by its issue note.

## Context

`GLOSSARY.md` gives one name to one concept. Seven places used a word the glossary keeps
for something else:

- **route for the trace.** The glossary's trace is how a glyph becomes strokes
  (`centreline` or `outline`); route is the painted line of the track. `Hand(route=)`,
  `Hand.route`, `OutlineFont.route`, `letters.font.load(route=)`, `draw_plate(route=)`
  and the nib plate's sidecar key `route` all meant the trace.
- **wash for the backing wash.** `Setting.wash` and `Mark.wash` say whether the backing
  wash is lifted under the marks. A wash is a layer of pigment (`pyntpot.ink.wash`), so
  `Setting(wash=False)` read as "not painted in a wash".
- **places for two inputs.** `fetch(places=)` took the caller's own points to mark, each
  a mapping with a `name`, `lat` and `lng`. The glossary's place is a settlement the
  caller names for the lettering, `Annotations.places`. `Basemap.places` and
  `VectorLayers.places` carried the first meaning beside the second, on adjacent lines in
  `lettering.picks`.
- **rung for an offset step.** A rung is one step of the watercolour tutorial. The
  lettering also called the steps of its two offset ladders rungs: the lines a span is
  drawn on beside the route, counted by `place_spans`'s `rails`, and the gaps a flat name
  is tried at from its anchor.
- **card for the picture.** The card is the coordinate frame; the picture is the map.
  Docstrings under `maps` still said card for the painted, lettered or published picture.
- **metres in `ink`.** `ink` is map-agnostic and works in world units; some of its
  docstrings still said metres.
- **`Clip` for `Box`.** Four private modules under `maps` defined their own
  `Clip = tuple[float, float, float, float]` beside the public `pyntpot.ink.Box`.

A style group's digest is the hash of its fields as sorted-key JSON, field names included
(`maps.style._group_digest`), and `Cache.lettering_key` hashes each mark's fields by name
together with the lettering digest. So a rename of a style field moves a pinned digest,
and a rename of a `Mark` field moves the key every cached nib plate is found under.

## Decision

Clean breaking renames, with no alias, shim or deprecation period: the old spelling is a
`TypeError` or an `AttributeError`, as an unknown name is.

| Was | Is |
|---|---|
| `Hand(face, hand, route=)`, `Hand.route` | `Hand(face, hand, trace=)`, `Hand.trace` |
| `letters.font.OutlineFont(path, route=)`, `.route`; `letters.font.load(path, route=)` | `trace=`, `.trace` |
| `maps.lettering.pipeline.draw_plate(..., route=)`; `maps.lettering_marks.open_hand(style, route)` | `trace=`; `open_hand(style, trace)` |
| the nib plate's sidecar key `route` | `trace` |
| `Setting.wash`, `Mark.wash` | `Setting.backing_wash`, `Mark.backing_wash` |
| `fetch(..., places=)`, `vector_layers(..., places=)` | `points_of_interest=` |
| `Basemap.places`, `VectorLayers.places`, `maps.layers.BasemapInputs.places` | `.points_of_interest` |
| `LEADER_RUNGS`, `NEAR_RUNGS` (`maps.lettering.placement_flat`), `SPAN_RUNG_CAPS` (`maps.lettering.spans`) | `LEADER_RAILS`, `NEAR_RAILS`, `SPAN_RAIL_CAPS` |
| `Clip` in `maps.layers`, `maps.relief_layers`, `maps.cover`, `maps.osm_elements` | `pyntpot.ink.polyline.Box` |

The glossary gains two terms. A **point of interest** is a point the caller marks on the
map at its own coordinates; a place stays a settlement named for the lettering, and
`Annotations.places` is unchanged. A **rail** is one step of an offset ladder the lettering
tries nearest first; a rung stays a step of the tutorial. The backing wash's row names the
`backing_wash` flag, and the trace's row names a hand's `trace`.

Wording only, with no name changed: docstrings and comments under `maps` say map where the
picture is meant and keep card for the frame (its edge, its box, its size, a point on it);
the painter's modules say paper plate where they meant the plate the page multiplies the
wash over; `ink` docstrings say world units. Identifiers that hold the word (`CardStyle`,
`card_pad_frac`, `blotch_m`, the `card` parameter of `maps.route_effects.lay`) and the
manifest's keys do not change.

### What is not renamed, and why

`FaceStyle.label_route` and `NibStyle.label_wash` (with `label_wash_alpha`,
`label_wash_dark_floor` and `label_wash_spread`), and the theme keys `face.label_route`
and `nib.label_wash`, keep their names. `face` and `nib` are lettering groups, so renaming
a field of either moves `lettering_digest()` and `digest()` of every style: the pinned
`LETTERING_DIGEST` and `DIGEST`, the fed-colour pins and every packaged theme's pinned
digests. `DIGEST_OMITS_AT_DEFAULT` (ADR 0069, ADR 0070) keeps a digest still for a field
that is added, not for one that is renamed, and this batch was not to move a pinned hash.
Their notes, `docs/issues/letters-route-means-trace.md` (#181) and
`docs/issues/letters-setting-wash-names-the-backing-wash.md` (#183), stay open and say
what a later change needs: leave to re-pin the digests as ADR 0069 did for `drawn_as`, or
a digest rule that hashes a renamed field under the name it had. No row is added to
`maps.theme_check.RENAMED_KEYS`, because no theme key moves.

## Consequences

- No style digest moves: no style group's field is renamed. `LETTERING_DIGEST`, `DIGEST`,
  `BASE_DIGEST`, `GOLDEN_HASH` and the theme digests are as they were, and no golden or
  docs image is regenerated. The theme JSON schema keeps every key and type; nine of its
  field descriptions, which are the docstrings, change their wording with them.
- The nib plate's key moves once for every cached plate, because `Cache.lettering_key`
  hashes a mark's field names and `wash` is now `backing_wash`. The first `letter` after
  the upgrade strokes the nib plate again and overwrites it and its sidecar; the pixels
  are the same. No test pins a lettering key.
- A sidecar written before this change holds `route` where a new one holds `trace`. Only
  `key` is ever read back, and that key no longer matches, so the old sidecar is replaced
  with the plate. `docs/reference/cache-layout.md` documents `trace`.
- Callers change `Setting(..., wash=False)` to `backing_wash=False`, `Hand(face, hand,
  route="outline")` to `trace="outline"`, and `fetch(..., places=[...])` to
  `points_of_interest=[...]`. A positional call of `fetch`, `vector_layers` or `Hand` is
  unaffected.
- The examples, the tutorial's quoted scripts and the hand-and-nib explanation use the
  new names.
