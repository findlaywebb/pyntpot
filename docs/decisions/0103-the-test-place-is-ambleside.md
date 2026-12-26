# 0103 — The test place is Ambleside

Status: accepted

Issue: #82. Spec: `specs/019-tests-off-lynmouth/`. Amends D10 (the coordinate allowlist) and
ADRs 0032 and 0072. Run as ADRs 0006 and 0036 set out a golden regeneration.

## Context

Lynmouth was the one test place (D10): the map tests read its fixture, and the parity goldens
were its default-style plates and card. The docs moved to five focus places, each with a recorded
fixture of its own, so Lynmouth was a sixth place kept only for the tests. #82's note held the
move back until a stable release, because it regenerates every parity golden. The maintainer has
now asked for it to go ahead without waiting for one.

## Decision

- **Ambleside is the test place.** `FIXTURE_DIR`, `KEY` and `GOLDEN_DIR` in
  `tests/support/paths.py` name it, and the tests read those. It is recorded at the default
  margins, its card is the smallest of the five in pixels, and it shows a lake, streams, a summit,
  a town and every land cover class Lynmouth had. The goldens are its default-style plates and
  card, in `tests/golden/ambleside/`.
- **Lynmouth's fixture and goldens are deleted.** `tests/fixtures/lynmouth/` and
  `tests/golden/lynmouth/` go. The spec lists what each proved and what proves it now.
- **The coast is proved by the preview fixture and by Skye.** Ambleside is inland. The preview's
  five docs images and its theme test paint a sea, a coast and an island, Skye's docs image and
  card test paint sea lochs and rivers that reach them, and the vector layer tests read the
  preview's coast. No default-style sea is pinned at full size any more: the docs images are
  compared at the width of their masters. (Amended 2026-12-26: the preview's docs images are
  gone, spec 020. Its theme test still pins each card's size, mean colour and names, and Skye's
  docs image pins a coast.)
- **Settlements are read off Skye.** Ambleside's route passes two. The tests that rank settlements
  and ground climbs read 40 km of the Skye track, which passes eighteen.
- **The preview fixture stays where it is.** It is made up, and stands on the Exmoor coast under
  that coast's names (ADR 0072). Moving it would repaint five docs images and re-pin twelve cards
  and show nothing new.
- **Its box is now for it alone.** `lynmouth` leaves the gate's table and `preview` keeps the box.
  The gate opens that box only to the files that make, paint and check the preview, and to the
  specs, which are history, so a new test cannot drift back to Lynmouth.
- **Synthetic coordinates move to Ambleside's box**, and with them the literals pinned from them.

## What moved

Not a change of look: no source file under `src/` changed, and the style half of the base hash is
the one Lynmouth's manifest held (`ebe16b5246aeb21f`).

| Image | Before | After |
| --- | --- | --- |
| `paper.webp`, `wash.webp`, `pen.webp`, `labels-centreline.webp`, `map.png`, `plates.json` | Lynmouth, 5.2 MB | Ambleside, 4.4 MB |
| `docs/images/how-to/command-line.webp` and its master | Lynmouth | Oxford, in the default style |

Every other docs image is byte-identical. The command line page shows Oxford because the default
Ambleside card is the tutorial's `route-map.webp` already. The new goldens were compared by eye
with `how-to/route-ink.webp`, the same card with another route colour: the same washes, water, names
and seats.

The tolerances did not change (ADR 0030). To check that the goldens still catch a change, two were
made on purpose and taken out again:

| Change | What failed, with `--golden-tolerance` |
| --- | --- |
| Rivers painted 3 % wider | `wash.webp` (2.7 % of pixels) and `map.png` (2.5 %) of the new goldens |
| The sea's wash laid 3 % denser | Skye's docs image (20.0 %) and the preview's in the bold theme (13.9 %) |

The denser sea passed Lynmouth's own `wash.webp` and `map.png`: only its lettering failed, through a
name that changed seat. The coast is held at least as firmly without it.

## Alternatives rejected

- **Skye**, which has a coast: its payloads take 24 seconds to build into a basemap, in every
  module that fetches.
- **Y Fenni**, the smallest fixture: its default-style card letters the town and its river by their
  English names, and it has no lake or summit.
- **Two test places, one with a coast**: the golden run would pay for two maps where the preview
  already paints a sea.

## Consequences

- CodSpeed shows a step in the four `test_maps.py` benchmarks, which is the place and not the code.
- The figures in `docs/runbooks/performance.md` and `docs/reference/time-and-memory.md` that were
  measured on Lynmouth are kept with their dates, and say that they cannot be repeated from the
  repository.
- The fixtures shrink by 2.0 MB and the goldens by 0.7 MB.
- The golden run is a little shorter. The nine golden modules that paint the test place took 205 CPU
  seconds before and 191 after, serially, the better of two runs each, taken turn about on one
  4-core machine (3 min 36 s and 3 min 25 s of wall time). No other golden test changed what it
  paints, but for the command line page's image.
