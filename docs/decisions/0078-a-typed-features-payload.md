# 0078 — A typed features payload (amends 0068)

Status: accepted

Spec: `specs/011-frozen-lettering-records-and-typed-features/`. Issue: #192. It amends
0068, which made the `Features` protocol public; 0068 stays as written.

## Context

`Features.features` and `Features.landcover` returned Overpass JSON text, unparsed. The
fetch cache wrote that text to disk and six modules each parsed it again and read it as
dictionaries. So a provider backed by anything other than Overpass had to write a fake
Overpass reply to plug in, and nothing said which parts of a reply the basemap reads.

## Decision

1. **`Features` returns a `FeaturePayload`.** `features(box)` and `landcover(box)` both
   return one. It is a frozen, keyword-only record of `elements`, an ordered tuple of:
   - `FeatureNode(id, lat, lon, tags)`, a tagged point;
   - `FeatureWay(id, points, tags)`, a tagged line or ring of `(lat, lon)` points;
   - `FeatureRelation(id, members, tags)`, a tagged area of several rings, each a
     `FeatureMember(points, role)` whose role is `inner` for a hole and anything else for
     the outer edge.
   All five names are exported from `pyntpot.maps` and are frozen and keyword-only, so
   0068's rule for records binds them: a field added with a default is additive, and
   removing or renaming one needs an ADR.
2. **Tags stay OpenStreetMap's.** The basemap classifies by `highway`, `waterway`,
   `natural`, `landuse`, `place`, `name`, `ref` and the rest, and the payload does not
   translate them. A provider over another source states its data in those tags. A
   vocabulary of pyntpot's own would be a second classification to keep in step with the
   first, and no second source exists yet to design it against.
3. **Order is part of the payload.** The basemap's roads, rivers and areas come out in
   the order of `elements`, so a provider that wants a stable basemap returns a stable
   order.
4. **An `id` only tells unnamed ways apart.** The basemap reads it to key an unnamed road
   or stream; two unnamed ways must not share one. It need not be an OpenStreetMap id.
5. **The cache stores the payload's own JSON.** `Cache.ensure` writes
   `FeaturePayload.to_json()`, and every reader goes through
   `FeaturePayload.from_json`, as the elevation file already goes through
   `ElevationGrid`. The format is the part of an Overpass `out geom` reply that the
   basemap reads: `{"elements": [...]}`, each element with `type`, `id`, `tags`, a
   node's `lat` and `lon`, a way's `geometry` and a relation's `members` with their
   `role` and `geometry`. `from_json` leaves out everything else, a `null` geometry point
   and an element of another type included. So it reads a raw Overpass reply, which is
   how `OverpassFeatures` parses one, and it reads every file an earlier version cached.
6. **The file names and the key do not change.** The files stay `overpass-<key>.json`
   and `landcover-<key>.json`, and the key still hashes the box, the margins and the
   providers' ids. A provider's `id` already names what it asks for, and the file format
   stays readable, so nothing cached is stale. The committed fixture caches are read as
   they are.
7. **A reply that cannot be read is a `ProviderError`.** `OverpassFeatures` raises it,
   from the `ValueError` `from_json` raises, for a reply that is not Overpass JSON, such
   as an error page sent with a 200. A JSON object with no `elements` is an empty
   payload, as it was read before.

## Consequences

- Breaking for a caller's own `Features` provider, which now returns a `FeaturePayload`;
  one that holds Overpass JSON text wraps it in `FeaturePayload.from_json`. The pull
  request title carries `!`.
- A cached features file now holds what the basemap reads and no more, so a file
  `ensure` writes is smaller than the reply and is not byte-equal to it.
- An element with no `id`, or a node with no coordinates, is refused with `ValueError`
  where it was read before (an unnamed way with no id was keyed `~None`, and so joined to
  every other one).
- No pixel moves: the same floats reach the projection in the same order. The basemap's
  canonical text, `Cache.base_key` and the candidate export are identical before and
  after for the five fixtures the default margins key (Ambleside, Lynmouth, Oxford, the
  preview fixture and Y Fenni).
- Reading a file into records costs about half as much again as `json.loads` alone
  (measured on the Oxford features file: 28 ms to 43 ms), and a fetch reads the features
  file three times. Reading it once per fetch is left for when a benchmark asks for it.
- `maps.candidates.roads.named_roads` and `maps.candidates.places.rank_places` take a
  `FeaturePayload`; neither is exported.
