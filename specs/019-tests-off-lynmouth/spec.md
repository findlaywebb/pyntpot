# 019: the tests move off Lynmouth, and the golden run shares one paint

Issues: [#82](https://github.com/findlaywebb/pyntpot/issues/82) and
[#90](https://github.com/findlaywebb/pyntpot/issues/90). Decisions: ADR 0103 and ADR 0104.

## What

1. The test place moves from Lynmouth to Ambleside: the fixture the map tests read, the parity
   goldens, the pinned hashes and keys, the synthetic coordinates and the docs that name it. The
   Lynmouth fixture, its golden directory and its coordinate box go. #82's note waited for a
   stable release; the maintainer has now asked for it to go ahead.
2. The golden modules that read the default-style map share one paint of it, which no test can
   write to.

## What Lynmouth proved, and what proves it now

| What | Where it was proved | What proves it now |
| --- | --- | --- |
| The painted plates and the composed card, exact and within tolerance | `tests/golden/lynmouth/`, `test_parity.py`, `test_cli.py`, `test_pipeline_letter_compose.py` | The same tests on `tests/golden/ambleside/` |
| A sea, a coast and an island, painted | The parity goldens | The preview's five docs images and `test_theme_preview.py` (coast, island, sea), and Skye's docs image and `test_places.py` (sea lochs, narrows, a mainland across them) |
| A river running into the sea | The parity goldens | Skye's docs image |
| The sea and coastline vector layers | `test_vector_layers.py` | The preview fixture, in the same file |
| A mapped bay (`mapped_sea`) and a national park (`park`) | `test_vector_layers.py` | A hand-built payload in the same file: Ambleside has neither |
| Relief and sea from an elevation grid alone | `test_vector_layers.py` | The preview's grid |
| The land cover classes | `COVER_RINGS`, ten classes | The same pin on Ambleside: the ten and two more, `orchard` and `campus` |
| A lake and streams on the pinned map | Not proved: the Lynmouth card shows neither | Ambleside shows Grasmere, Rydal Water and the becks |
| `PINNED_LABELS`, the names in placement order | Lynmouth's ten | Ambleside's ten |
| The caller's roads: by number, by street, a minor road by name, one too short, one that needs its unnamed pieces, one not on the map | B3234, Lynbridge Road, Lydiate Lane, Lee Road, B3223, A591 | A593, Rothay Road, Under Loughrigg Road, Greenbank Road, Skelwith Bridge, A470 |
| The base hash, the first strand points, the track's length | `test_pipeline_fetch_paint.py` | The same pins on Ambleside. The hash's style half did not move, which shows that only the place changed |
| The fetch cache key, by both kinds of provider and by margin | `test_cache.py`, `test_cache_margins.py` | Ambleside's key, which was already pinned for its card |
| Settlements in the order passed, and climbs grounded in them | `candidates/test_places.py` | A 40 km stretch of the Skye track, which passes eighteen; Ambleside passes two |
| Named roads and the roads a track runs along | `candidates/test_roads.py` | Ambleside |
| A seed that redraws the sea | `test_how_to_look.py` | The preview fixture |
| Two tracks in one cache | `test_how_to_data.py`: Ambleside and Lynmouth | Ambleside and Y Fenni |
| An elevation grid asked for other ground | `test_how_to_own_provider.py` | Ambleside's grid asked for Oxford |
| The foxing on a real card's sheet | `painter/test_foxing.py` | Ambleside's sheet, 1800 by 1281 |
| The benchmarks per stage | `test_maps.py` | Ambleside. CodSpeed will show a step in the four, which is the place and not the code |
| The span sweep's default-style track | `sweep_span_scale.py` | The five focus places; the default style moves no track |
| The smoke box and its approved plates | `test_smoke.py`, on a synthetic route in metres | Unchanged, byte for byte: only the projection it carries names a place |
| The arm64 check of the pinned plate hashes | The paper and smoke tests | Unchanged: neither paints a place |
| The default map of the command line page | `how-to/command-line.webp` | Oxford. Ambleside in the default style is the tutorial's `route-map.webp` already |
| The preview fixture's box | Lynmouth's box, twice in the table | The preview's own box, which only the preview's files may use |

Synthetic coordinates across the unit tests move into Ambleside's box, and the numbers pinned from
them where the shorter degree of longitude moves them.

## Acceptance criteria

- [x] No file outside the preview, the ADRs, the specs, the changelog and dated measurements names
      Lynmouth as a place the tests read. A lettering test may still letter the name: it is a real
      place.
- [x] The new goldens were looked at beside the default-style Ambleside card already in the docs
      (`how-to/route-ink.webp`): the same ground, names and seats, in the default route colour.
- [x] They pass exact and with `--golden-tolerance`, and no tolerance changed.
- [x] A deliberate change to the painter fails them.
- [x] Fixture and golden budgets hold, and the golden run is not slower.
- [x] The shared paint cannot be written to unseen, and its cost is measured both ways.
