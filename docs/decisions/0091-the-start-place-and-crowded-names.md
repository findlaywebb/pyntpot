# 0091: The place a route starts in is always lettered, and a crowded name is seated further out

Status: accepted

Issues: #132 and #52. Amends the settlement rules ADR 0063 left alone, and the one price for a
road under a name, which ADR 0065 tried to replace with a count and could not.

Both changes are made last, once every other name has its seat. A name seated early moves the
ones after it, so a change to one name was a change to several, and the ones that moved for no
reason of their own were mostly the worse for it.

# The start place

## Context

`pick_settlements` ranks settlements and keeps two names 120 display pixels apart, so a village
beside a town never gets a name. The Lynmouth card starts in Lynmouth and named Lynton.

## Decision

1. **Which place.** The settlement nearest the route's first point, within 1000 m of it
   (`START_PLACE_M`): about how far a village or a small town reaches from the point it is
   mapped at. A route that sets off further out starts in open country and has no start place.
2. **It is always named.** When the ordinary rules pick it, nothing changes. When they leave it
   out it is added, unless it is off the card or a place of the caller's own at the same spot
   stands for it.
3. **An added start place takes nothing from the others.** It spends no slot, keeps no
   settlement away and is seated after every other name, the word "start" among them
   (`TIER_START_PLACE`, `placement_start`).
4. **It takes the clearest seat left.** The ground a route sets off from is where "start" and the
   first landmarks are, so the name is tried further from its place than a settlement is, at
   every corner between the rails, and is charged for a leader already drawn through a seat as a
   leader is for a name. Its gap is measured from the route's first point.

## Rejected

- **Seating it first, in a slot of its own.** Lynmouth took the seat of "start", which went to the
  far side of the river mouth; two landmarks changed sides; and at 720 pixels, where the card
  has two slots, Barbrook came off it.
- **Seating it last at a settlement's own rails.** The church's or the museum's leader ran through
  it at 900 pixels, and it was written over "B3234" at 720.
- **Measuring its gap from the place's own point.** At 720 pixels that put the name south of
  "B3234", inland and on the wrong bank.
- **The highest ranked settlement in reach**: that is Lynton again.

# A crowded name

## Context

"Magdalen Bridge" on Oxford lay across eleven street lines. A road under a name costs the same
for one as for eleven, so nothing told its seats apart. ADR 0065's window tried counting the
roads, three at most, and moved nothing: every seat the placer offered near the pin was on
several streets. The placement report showed why. A seat at a corner of the pin stepped
equally far across and down, 64 pixels at the most, and the clear ground is 18 across and 97
down.

## Decision

1. A name with a leader that lies across six roads or more (`CROWDED_ROADS`) once every name is on
   the card is **crowded**, and is looked at again (`placement_spread`). No other name is.
2. It is tried at one rail more (`leader_far_rail_px`, 90) and at the corners where the gap
   across differs from the gap down, and charged for each further road (`further_road_cost`, 20).
3. **It moves only to a seat that is clearly better**: cheaper so priced, across fewer than half as
   many roads, and with a leader that is worse in nothing but its length. A leader is worse when
   it runs through more names, crosses more leaders (or its name lies on one), runs over more
   roads, crosses the route more often or runs further beside it.
4. A road here is what it is everywhere in the placer: a road, an unnamed lane or a watercourse,
   each a stroke through the letters. The coast is not one.
5. A journal note is not moved. It is seated before any name, as the caller's own.

## Rejected

- **Charging a crowded name while it is seated**, with the cheapest seat taken. At 720 pixels, the
  docs' place cards, it moved six names. "Portree" moved only because a journal note had, and its
  leader then ran through "finish", which is seated later. The note's own leader ran along the
  route. "Shepherd's Ice Cream" went twice as far out for three streets in place of six.
- **The wider search for every name.** On Yr Wyddfa it set "Garnedd Ugain" over its neighbour's
  box, and moved Crib Goch and Llyn Llydaw for no gain.
- **Six replaced by three.** "Radcliffe Camera" and "The Bridge of Sighs" lie across four
  streets each at 900 pixels and read well.
- **Leaving the roads under the leader out.** On Oxford at 600 pixels "Christ Church" then went 136
  pixels off, its leader over six roads and a river.
- **A leader long enough to clear every street.** The nearest such seat for the bridge is 163
  pixels off, nearly a fifth of the card, and the leader reads as another street.

# What moves

The six place cards at 900 and at 720 pixels, against the same cards without this decision, each
seen before and after. No other name moves at either size.

| Card | Name | Move | Looks |
|---|---|---|---|
| Lynmouth, 900 | "Lynmouth" | New, on the west side of the river mouth | Better: the card names the place it is of |
| Lynmouth, 720 | "Lynmouth" | New, on the sea just west of the river mouth | Better |
| Oxford, 900 | "Magdalen Bridge" | South, off the streets that fan out from the bridge | Better: across four lines, not eleven |
| Oxford, 720 | "Christ Church" | From nine streets west of the route to open green beside its pin | Better: its leader no longer crosses the route |
| Oxford, 720 | "Radcliffe Camera" | Up and on two lines | Better: across three streets, not eleven |

"Magdalen Bridge" at 720 pixels stays across eight streets: no cheaper seat in reach is across fewer than
four of them with a leader as clear. Its leader at 900 pixels is 103 pixels long, the card's longest, and
follows a lane for part of its way. Any `further_road_cost` from 8 to 40 gives these seats.
