# 0091: The place a route starts in is always lettered

Status: accepted

Issue: #132. Amends the settlement rules ADR 0063 left alone.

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
