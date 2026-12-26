# 0102 — Golden regeneration: label seats, bare pins and leaders, and lake blooms

Status: accepted

Issues: #52, #113, #132, #247. Run as ADRs 0006 and 0036 set out.

## Context

Three decisions move pinned images:

- **ADR 0090**: pins and leaders take no backing wash.
- **ADR 0091**: the place a route starts in is always lettered, and a name across six or more
  roads moves to a cheaper seat across fewer than half as many.
- **ADR 0096**: a lake's blooms are fitted inside it, clear of the shore.

## Decision

- **Regenerated once, for all three.** 24 of the 96 registered docs images changed, all of
  them maps, with their masters where those changed, and Lynmouth's wash, lettering and map. The
  others are byte-identical.
- **Names were judged at both sizes.** The place cards were compared at 900 px, the default, and at
  720 px, the size the docs show. The first version of ADR 0091's rule was judged at 900 px only and
  moved six names at 720 px, one of them for the worse, so the rule was narrowed. The names
  that differ on the committed images are "Christ Church" and "Radcliffe Camera" on Oxford's card,
  and "Lynmouth", which is new on Lynmouth's.

## The Lynmouth compare

| Output | Fraction of pixels changed | Extent |
| --- | --- | --- |
| `labels-centreline.webp` | 0.026621 | local |
| `map.png` | 0.008015 | local |
| `wash.webp` | 0.000000 | local |

`paper.webp` and `pen.webp` are byte-identical.

## Moved docs images

| Image under `docs/images/` | Fraction of pixels changed | Extent |
| --- | --- | --- |
| `gallery/route-map.webp` | 0.158575 | widespread |
| `hero.webp` | 0.132194 | widespread |
| `how-to/command-line.webp` | 0.078695 | widespread |
| `how-to/line-effects-presets.webp` | 0.119372 | widespread |
| `how-to/line-effects.webp` | 0.168354 | widespread |
| `how-to/relief-strength.webp` | 0.022023 | widespread |
| `how-to/route-ink-grid.webp` | 0.205669 | widespread |
| `how-to/route-ink.webp` | 0.072542 | widespread |
| `map-styles/bold.webp` | 0.102398 | widespread |
| `map-styles/pen-and-ink.webp` | 0.041783 | widespread |
| `map-styles/sepia.webp` | 0.086781 | widespread |
| `map-styles/winter.webp` | 0.071026 | widespread |
| `places/ambleside.webp` | 0.158575 | widespread |
| `places/oxford.webp` | 0.196559 | widespread |
| `places/skye.webp` | 0.192034 | widespread |
| `places/y-fenni.webp` | 0.123633 | widespread |
| `places/yr-wyddfa.webp` | 0.078587 | widespread |
| `preview/bold.webp` | 0.071477 | widespread |
| `preview/default.webp` | 0.048504 | widespread |
| `preview/pen-and-ink.webp` | 0.040174 | widespread |
| `preview/sepia.webp` | 0.059944 | widespread |
| `preview/winter.webp` | 0.066943 | widespread |
| `social-preview.jpg` | 0.022372 | widespread |
| `tutorials/route-map.webp` | 0.065130 | widespread |

## Consequences

- At 720 px "Magdalen Bridge" still lies across eight streets: no cheaper seat in reach passes the
  rule. At 900 px it crosses four, down from eleven.
- Some lakes lose their bloom: Yr Wyddfa's visible lakes are plain, and Oxford's bloom is a small
  spot.
