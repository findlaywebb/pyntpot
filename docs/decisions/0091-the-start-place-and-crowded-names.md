# 0091: The place a route starts in is always lettered, and a crowded name is seated further out

Status: accepted

Issues: #132 and #52. Amends the settlement rules ADR 0063 left alone, and the one price for a
road under a name, which ADR 0065 tried to replace with a count and could not.

# The start place

## Context

`pick_settlements` ranks settlements and keeps two names 120 display pixels apart, so a village
beside a town never gets a name. The Lynmouth card starts in Lynmouth and named Lynton.

## Decision

1. **Which place.** The settlement nearest the route's first point, within 1000 m of it
   (`START_PLACE_M`): about how far a village or a small town reaches from the point it is
   mapped at. A route that sets off further out starts in open country and has no start place.
2. **It is always picked and is seated first**, whatever its rank or its score, unless it is off
   the card. A place of the caller's own at the same spot still stands for it.
3. **It takes a slot.** The card's area sets how many settlements it carries, so on a full card
   the lowest scored one gives way.
4. **It keeps away only places no larger than itself.** A larger settlement near it, and any the
   caller asked for by name, is lettered beside it.

## Rejected

- **Letting the start keep every neighbour away**, as any other settlement does: on Lynmouth it
  took Lynton off the card and put Lynbridge in its place.
- **The highest ranked settlement in reach**: that is Lynton again.

## What moves

Of the six place cards only Lynmouth's; the other five name their start already or start where
no settlement is mapped within reach. On Lynmouth, seen before and after:

- "Lynmouth" is new, beside the start of the route. Better.
- "Saint Mary the Virgin" and "Lynton and Exmoor Museum" change sides. The church's leader no
  longer crosses the river, and the museum's now does and ends close above "Lynmouth". One
  leader crosses the route, as before. Neutral.
- "start" moves 81 pixels, to the far side of the river mouth from where the route begins.
  Worse.

Every name the card had is still on it. The card is better for naming the place it is of, and
its north shore is more crowded.

# A crowded name

## Context

"Magdalen Bridge" on Oxford lay across eleven street lines. A road under a name costs the same
for one as for eleven, so nothing told its seats apart. ADR 0065's window tried counting the
roads, three at most, and moved nothing: every seat the placer offered near the pin was on
several streets. The placement report showed why. A seat at a corner of the pin stepped
equally far across and down, 64 pixels at the most, and the clear ground is 18 across and 97
down.

## Decision

1. A name with a leader whose cheapest seat lies across six roads or more (`CROWDED_ROADS`) is
   **crowded** and is seated again.
2. A crowded name is also tried at one rail more (`leader_far_rail_px`, 90) and at the corners
   where the gap across differs from the gap down.
3. It is charged for each further road (`further_road_cost`, 20), not once for them all.
4. Every other name is seated and charged as before.

## Rejected

- **The wider search for every name.** On Yr Wyddfa it set "Garnedd Ugain" over its neighbour's
  box, and moved Crib Goch and Llyn Llydaw for no gain.
- **Six replaced by three.** "Radcliffe Camera" and "The Bridge of Sighs" lie across four
  streets each and read well; seated again, the first one's leader ran along the route and past
  the other's pin.
- **A leader long enough to clear every street.** The nearest such seat is 163 pixels off,
  nearly a fifth of the card, and the leader reads as another street.

## What moves

"Magdalen Bridge", on the Oxford card, and no other name on the six. It drops 62 pixels, to the
south of the streets that fan out from the bridge, and lies across four lines, not eleven.
Better: it can be read at a glance. Its leader is 107 pixels long, the card's longest, and
follows a lane for part of its way. Any price from 15 to 40 gives this seat.
