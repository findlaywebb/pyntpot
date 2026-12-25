# 0088 — Golden regeneration: a generator per glyph, and sea blooms clear of the shore

Status: accepted

Issues: #152, #181, #183, #223. Run as ADRs 0006 and 0036 set out.

## Context

Three changes move pinned images or digests:

- **ADR 0083** gives each glyph of a name a generator of its own (#152), so a change to one
  glyph no longer moves the glyphs after it. Every lettered image moves once.
- **ADR 0083** also renames `FaceStyle.label_route` to `label_trace` (#181) and
  `NibStyle.label_wash` and its three siblings to `label_backing_wash` (#183). A group digest
  hashes field names, so the lettering digests move. No pixel does.
- **ADR 0084** seats the sea's blooms clear of the shore (#223). Every map with a sea moves.

## Decision

- **Regenerated once, for all three.** `repaint.py` painted the Lynmouth goldens and all
  96 registered docs images from the merged code, and the changed files were copied in place.
- **Nothing else moved.** 64 docs images changed, each with lettering or a sea in it. The
  other 32 are byte-identical, as are Lynmouth's `paper.webp` and `pen.webp`. The 64 are the ones each
  change was expected to move when it was run by itself.
- **Names stay where they were.** Lynmouth's labels and spans are identical before and after
  ADR 0083's change; the letters, the leaders' bends, the pins' gaps and the underlines are
  drawn afresh.
- **Skye keeps one of the three blooms that showed.** Its sea is full of islands, so few
  seats are far enough from a shore.

## The Lynmouth compare

| Output | Fraction of pixels changed | Extent |
| --- | --- | --- |
| `labels-centreline.webp` | 0.027179 | widespread |
| `map.png` | 0.077090 | widespread |
| `wash.webp` | 0.062542 | local |

`paper.webp` and `pen.webp` are byte-identical.

## Moved docs images

The fraction is the share of pixels more than 2 channel levels apart. The images are lossy
WebP, so a small change in the paint spreads a faint difference around it.

| Image under `docs/images/` | Fraction of pixels changed | Extent |
| --- | --- | --- |
| `explanation/line-effects-draw-order.webp` | 0.144503 | widespread |
| `explanation/line-effects-glaze-or-rgb.webp` | 0.108118 | widespread |
| `explanation/nib-angles.webp` | 0.077446 | widespread |
| `explanation/nib-backing.webp` | 0.196556 | widespread |
| `explanation/nib-centreline.webp` | 0.062556 | local |
| `explanation/nib-ground.webp` | 0.053375 | local |
| `explanation/nib-hands.webp` | 0.102733 | widespread |
| `explanation/wash-glaze.webp` | 0.068168 | widespread |
| `explanation/wash-granulation-sweep.webp` | 0.065024 | widespread |
| `explanation/wash-pool-sweep.webp` | 0.080903 | widespread |
| `gallery/composition.webp` | 0.083268 | widespread |
| `gallery/lettering.webp` | 0.022616 | local |
| `gallery/route-map.webp` | 0.269713 | widespread |
| `hero.webp` | 0.155448 | widespread |
| `how-to/casing-sweep.webp` | 0.130287 | widespread |
| `how-to/command-line.webp` | 0.203166 | widespread |
| `how-to/glow-sweep.webp` | 0.147747 | widespread |
| `how-to/line-effects-presets.webp` | 0.145758 | widespread |
| `how-to/line-effects.webp` | 0.201454 | widespread |
| `how-to/own-shapes.webp` | 0.022044 | widespread |
| `how-to/relief-strength.webp` | 0.149106 | widespread |
| `how-to/reserve-sweep.webp` | 0.150898 | widespread |
| `how-to/route-ink-grid.webp` | 0.215160 | widespread |
| `how-to/route-ink.webp` | 0.143129 | widespread |
| `how-to/shadow-sweep.webp` | 0.147279 | widespread |
| `map-styles/bold.webp` | 0.256475 | widespread |
| `map-styles/pen-and-ink.webp` | 0.090375 | widespread |
| `map-styles/sepia.webp` | 0.138018 | widespread |
| `map-styles/winter.webp` | 0.189445 | widespread |
| `painting-with-python/cased-stroke.webp` | 0.219138 | widespread |
| `painting-with-python/derwentwater.webp` | 0.133791 | widespread |
| `painting-with-python/pen-casing-sweep.webp` | 0.034702 | widespread |
| `places/ambleside.webp` | 0.269713 | widespread |
| `places/oxford.webp` | 0.198194 | widespread |
| `places/skye.webp` | 0.520349 | widespread |
| `places/y-fenni.webp` | 0.143373 | widespread |
| `places/yr-wyddfa.webp` | 0.164626 | widespread |
| `preview/bold.webp` | 0.208893 | widespread |
| `preview/default.webp` | 0.195183 | widespread |
| `preview/pen-and-ink.webp` | 0.169422 | widespread |
| `preview/sepia.webp` | 0.182923 | widespread |
| `preview/winter.webp` | 0.198825 | widespread |
| `reference/brush-dryness-sweep.webp` | 0.070940 | widespread |
| `reference/brush-gallery-maj.webp` | 0.139508 | widespread |
| `reference/brush-gallery-riv-str-lan.webp` | 0.144578 | widespread |
| `reference/brush-gallery-trk.webp` | 0.112753 | widespread |
| `reference/brush-sheet.webp` | 0.076530 | widespread |
| `reference/glyph-sheet.webp` | 0.066143 | widespread |
| `reference/palettes.webp` | 0.153485 | widespread |
| `reference/pigment-gallery-glazes.webp` | 0.247235 | widespread |
| `reference/pigment-gallery-painters.webp` | 0.186676 | widespread |
| `reference/pigment-gallery-roles.webp` | 0.098466 | widespread |
| `social-preview.jpg` | 0.073907 | widespread |
| `tutorials/composition.webp` | 0.083268 | widespread |
| `tutorials/grid-brush.webp` | 0.059777 | widespread |
| `tutorials/grid-composition.webp` | 0.135725 | widespread |
| `tutorials/grid-lettering.webp` | 0.099455 | widespread |
| `tutorials/grid-nib.webp` | 0.107406 | widespread |
| `tutorials/grid-paper.webp` | 0.082661 | widespread |
| `tutorials/grid-pigments.webp` | 0.215022 | widespread |
| `tutorials/grid-wash.webp` | 0.071298 | widespread |
| `tutorials/lettering.webp` | 0.022616 | local |
| `tutorials/route-map.webp` | 0.128293 | widespread |
| `word.webp` | 0.034660 | local |

Each one's master under `tests/golden/docs/` moved with it.

## Consequences

- The goldens are exact again on the machine that made them: the agent's Linux container,
  Python 3.13.
- A lake's blooms can still be cut by its shore (#247). Fixing that moves every map with a lake, so
  it needs a regeneration of its own.
