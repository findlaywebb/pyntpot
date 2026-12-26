# 0090: No backing wash under pins and leaders

Status: accepted

Issue: #113. Amends ADR 0008, which put a map's furniture through the same nib and backing
wash as its glyphs, and the line of ADR 0047 that left it so.

## Context

A pin and a leader were marks like any other, so the pale wash that lifts the ground under a
name ran under them too. Under a leader over a lake it was a pale band across the water, and
under a pin on the route it washed the route's colour out. The maintainer decided on
2026-11-02 that it comes off both.

## Decision

`lettering_marks` asks for no backing wash for the `pin` and the `leader` marks. They still go
through the hand's wander, the same nib and the same ink pad. A name's glyphs, the underline
of a town, the house of a caller's own place and a span's line and ticks keep the wash.

## What moves

Every map with a pinned name moves once, along its leaders and round its pins only. No name
changes its seat. On the six place cards 0.3 to 1.3 per cent of the pixels differ:

- Ambleside: Rydal Water and Grasmere keep their colour under the leaders, and the green
  behind Loughrigg Terrace is whole. Better.
- Yr Wyddfa: Glaslyn and Llyn Llydaw lose the band that reached from their pins to the shore,
  and the route is one red under Garnedd Ugain's leader. Better.
- Skye: the route is whole beside the Storr's leader and the sea is even under the others.
  Better. Portree's pin, on dark ground, stands out a little less.
- Oxford: the route is no longer pink either side of Magdalen Bridge's pin. Better.
- Lynmouth: the river's mouth is no longer washed out under the church's leader. Better.
- Y Fenni: the street under Angel Bakery's pin keeps its red. Barely different.

A leader over a dark wash reads less well without the lift. None of these cards has one that is
hard to follow.
