# 0080 — The sea's blooms keep clear of the shore

Status: accepted

Issue: #223. Adds one field with a default to `pyntpot.ink.Blooms` (ADR 0068's public
surface) and changes where the map painter seats the sea's backruns. Every card with a sea
moves; nothing without one does.

## Context

On the theme preview card a pale lobe sat over the coast above the East Lyn River's mouth, in
every theme, and read as the deckled land wash reaching over the coastline into the sea.

It was not the land wash. Painting the card and reading the painter's arrays one phase at a
time showed:

| Suspect | Finding |
| --- | --- |
| A trimmed layer of the stack | Ten of the eleven hold no density on the sea; the relief holds some, but the ribbon's hard coast mask takes it off |
| The ground the ribbon returns | Exactly white over the whole sea |
| The pooled rim | Exactly 0 over the whole sea |
| `sea_cov` against the painted sea | They agree: the sea's wash is laid from the same coverage |
| The sea's own wash | Two backruns seated on the shore, each cut flat by it |

With `wash.blooms` off the sea's wash differs only inside that lobe (display x 279 to 444, y 35
to 188, the place the issue names). A backrun lifts pigment out of its centre, and
`ink.bloom.bloom` stops it at the wash's edge, so a backrun seated at the coast is a pale
half disc with the coast as its flat side: the sea goes pale exactly where the land ends, in
a lobe the size of the ribbon's own deckle. The seats are weighted by the wash's density, the
pooled rim along the shore is the densest part of the sea, and the seats are a pure function
of the seed and the position, so every theme put the same two backruns there.

## Decision

1. `Blooms` gains `edge_clear: float = 0.0`: how far a bloom's centre keeps from the wash's
   edge, in base radii (`bloom_radius`). `bloom` draws its lots only from the thick pixels at
   least that far, by chamfer distance, from the nearest pixel that is not thick. The base
   radius is still taken from the whole thick area, the plate's border is not an edge, and a
   wash with no pixel that clear carries no bloom.
2. At 0, the default, the seats, sizes and densities are what they were: no wash but the sea
   moves, and `WashOptions`, `WashStyle` and the theme schema are unchanged.
3. The map painter's sea wash sets it to 1.6 (`maps.painter.water`). A bloom is 0.7 to 1.3
   base radii and the packaged warp moves its front by at most 0.225 of its own radius, so
   the furthest a lifted core reaches is 1.3 × 1.225 = 1.59 base radii: no sea backrun's pale
   centre touches the shore or an island.
4. It is a constant of the painter, not a style field: it states where a backrun may sit for
   the coast to stay legible, which no theme has a reason to move.

## Alternatives not taken

- **Clear every wash's blooms of its edge in `bloom`.** A land cover wash meets its
  neighbours under a shared wet area, where a class boundary is not an edge, and it would
  move every image that has a bloom at all.
- **Turn the sea's blooms off.** The sea is the largest wash on the card and the one a
  backrun suits best.
- **Seat the sea's blooms in `maps`.** `bloom` takes one alpha for both the seats and the
  edge the bloom stops at; passing it a sea shrunk from the shore would cut each backrun on a
  line in open water.

## Consequences

- A sea narrower than 3.2 base radii, about half the root of its area, has no seat and
  carries no backrun. On the preview card the two backruns move out to open water.
- The lakes' backruns are as they were and can still be cut by a lake's shore.
- The preview goldens, the Skye place card and every docs image with a sea move, and are
  regenerated with this change.
