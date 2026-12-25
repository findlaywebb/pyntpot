# 0089: Placement prices are a theme's, a report says why, and a repair pass is a switch

Status: accepted

Issue: #113. The maintainer decided on 2026-11-02 that a theme can tune the prices, that the
repair pass sits behind a switch and that the compare is a command; this records the shape.

## Context

The placer tries a name in many seats and takes the cheapest. The prices were constants in
five modules, two of them inline, so tuning meant editing the package. Nothing showed what a
seat had cost or what the next best one was.

## Decision

1. **One value.** `PlacementStyle` (`pyntpot.maps`) holds every price, with the shipped
   numbers as its defaults. `LetteringStyle.placement` holds it, so a theme sets it under
   `lettering.placement`. The placer reads it from `Backdrop.prices` and no constant.
   What is a limit rather than a price stays in the placer: how far a curved name may turn and
   bow, how near the edge a name may come, which kinds draw a leader.
2. **It moves no digest at its defaults**: `placement` joins `DIGEST_OMITS_AT_DEFAULT`. A
   changed price moves `lettering_digest`, so the names are written again and nothing is
   repainted.
3. **No price is negative.** The placer gives a seat up once what it has priced is already too
   dear, which is only true while the rest can add nothing below nought.
4. **A report.** `placement_report` seats the names as `letter` does, prices every seat to the
   end and returns a `PlacementReport`: a `NameReport` a name (its seat, how that seat was
   settled and three runners-up), each seat a `SeatReport` holding the cost of every term,
   and the card's `PlacementMetrics`. It is JSON both ways. `draw_placement` draws it over a
   card. `letter` and its result are unchanged, and it keeps no log.
5. **A compare command**, `pyntpot placement compare BEFORE.png AFTER.png -o SHEET.png`, a noun
   then a verb as ADR 0080 has it. It reads the reports `pyntpot map --placement-report` writes
   beside each map, lists the names that moved with the metrics before and after, and saves
   crops of them side by side. It is a thin call into `compare_placements` and
   `draw_comparison`.
6. **Which metrics are gates** (the note's first open question): those every place card meets
   today, and no more: no two leaders cross, no flat name is on a lake, no name is dropped,
   and only the leaders listed as hemmed in cross the route (`tests/golden/test_places.py`).
   Leader lengths, leaders over water, wraps and the total cost are reported and not gated.

## Consequences

No pixel moves. `pyntpot.maps` gains `PlacementStyle`, `placement_report`, `draw_placement`,
`PlacementReport`, `NameReport`, `SeatReport`, `PlacementMetrics`, `compare_placements`,
`draw_comparison` and `NameMove`.
