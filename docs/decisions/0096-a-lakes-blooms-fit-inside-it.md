# 0096 — A lake's blooms fit inside it

Status: accepted

Issue: #247. Amends 0084, which seated the sea's blooms clear of its shore and left the lakes'
as they were. Every card with a lake wide enough for a bloom may move; no other does.

## Context

A lake's blooms were still seated anywhere its wash is thick, so the shore could cut one. Two
cards show it: on Yr Wyddfa a bloom fills Llyn Padarn from shore to shore, and on Oxford half a
bloom leans on the long side of a lake south of the city. The theme preview's round lake has a
pale bite in its rim.

The sea's clearance, 1.6 base radii, does not carry over. The base radius follows the root of
the area of all the card's lakes together, and a lake is long and narrow. The deepest water,
in base radii, on each card at 900 pixels:

| Card | Deepest water |
| --- | --- |
| Preview | 1.55 |
| Ambleside | 1.14 |
| Y Fenni | 0.94 |
| Yr Wyddfa | 0.89 |
| Lynmouth | 0.85 |
| Skye | 0.81 |
| Oxford | 0.53 |

At 1.6 no card with a lake would keep a bloom in one. At 0.8, tried on Ambleside, the bloom
lands in Grasmere at its full size and is still cut, by the west shore and by the island.

## Decision

1. The lakes' blooms take the sea's clearance, `edge_clear` 1.6, so none is cut.
2. Their radius is held to what the widest water on the card can seat: the deepest point's
   distance from the shore over 1.6 times 1.2. The 1.2 leaves the middle of the lake a few
   seats to draw from, and room for the radius to round up a step.
3. Both are in the painter (`maps.painter.water.lake_blooms`). `ink` and the style are unchanged.

## Alternatives not taken

- **The sea's clearance alone.** Every lake on every card painted here loses its blooms.
- **A smaller clearance.** Any value that keeps a seat on Oxford lets the shore cut the bloom.
- **A bloom sized for each lake.** The lakes are one wash with one count; a wash a lake would
  change the count, the pooled rim and every card.

## Consequences

- A lake's bloom is whole and smaller than it was: about 45 display pixels across in Grasmere,
  about 10 in Oxford's lake, where it reads as a drop of water more than a backrun.
- The one bloom may fall in a lake beyond the ribbon, where the trimming hides it. On Yr Wyddfa
  it does, and the lakes that show are plain.
- Two blooms on one card draw from the same few seats, so they may lie one over the other in the
  middle of the widest lake, as on the social preview.
- Water less than 8 render pixels from shore to middle carries no bloom.
- The images with a lake move once and are to be regenerated.
