# 017 — Water-lines, bridges and lake blooms

GitHub issues: [#210](https://github.com/findlaywebb/pyntpot/issues/210) (water lined along
its shores), [#209](https://github.com/findlaywebb/pyntpot/issues/209) (a road that crosses
water reads as a bridge) and [#247](https://github.com/findlaywebb/pyntpot/issues/247) (a
lake's blooms cut by its shore).

Decision records: ADR 0094 (water-lines), ADR 0095 (bridges), ADR 0096 (lake blooms).

## Problem

- A lake or the sea is a flat wash with an edge; nothing echoes the shore into the water.
- A road and a river that cross are two inks glazed over each other, a dark tangle where a
  hand-drawn map breaks the river to let the road over.
- A lake's bloom may be seated on its shore, which cuts it, and its pale centre then reads as
  land in the water. ADR 0084 fixed the sea only.

## What this adds

1. `basemap.water_lines` and four fields that shape it: fading lines that follow a shore.
2. A `basemap` option that draws a road tagged as a bridge passing over the water it crosses.
3. The lakes' blooms seated clear of the shore.

## Acceptance criteria

1. With both options at their defaults every plate, manifest hash and style digest is what it
   was: no committed image moves for #210 or #209.
2. Water-lines keep their distance from the shore, fade and thin outward, run off the card's
   edge, stop where the water narrows, and never cross land. Checked on synthetic water and
   looked at on Skye, Lynmouth, Ambleside, Yr Wyddfa and Oxford.
3. A road tagged `bridge` breaks the water it is drawn across and an untagged road does not;
   a bridge over no drawn water changes nothing. Checked on synthetic data and on the
   committed Oxford and Y Fenni payloads, which are read as they are.
4. Both options are range-checked, in the schema and the field reference, and have a how-to.
5. No lake bloom's pale centre is cut by the shore. The cards that move are listed, each looked at.

## Out of scope

- Bridges over roads and railways, tunnels, and `layer` ordering between bridges.
- A new fixture, a new pinned image, and committing regenerated images.
- Either option on in a packaged or example theme.
