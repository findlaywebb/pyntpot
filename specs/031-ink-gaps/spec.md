# 031: Five gaps in the ink engine

Decision record: ADR 0114. Issues #276, #279, #280, #281 and #282. Used next by the astronomy pictures,
which are gouache, chalk and pastel on dark paper.

## Problem

The ten showpieces of spec 026 worked round five things `ink` lacks. A fluid pass fails on a small sheet.
The only way to a drier sheet is to change an array in place, which also pales every wash. A wash's lengths
are in pixels, so a small proof is another picture. No named pigment covers what is under it, dark paper
comes out as a flat fill, and no mark is dry. And every script that starts from an outline writes its own
masks, blurs and distances.

## Acceptance criteria

Nothing that is painted today moves: every new argument has a default that keeps today's bits, and every map
golden, docs image and pinned hash is as it was. (One hash did move, and paints nothing: that of `PaperStyle`'s own list of fields, which
gained `paper_pulp`.)

**#276, a small sheet**

- [x] `fluid_modulate` paints a sheet of any size from 1 pixel up. A sheet that works today, 8 cells or more
      a side, keeps its bits.

**#279, how wet a sheet is**

- [x] `Sheet(damp=)`, 1.0 unless given. At 0 a wash keeps the edge its mask had, everywhere; at 3 it is soft
      nearly everywhere. The mean density of a flat wash is within 0.1% of the same at 0, 1 and 3.
- [x] `Page.blank(damp=)` in the painting kit passes it on and changes no array for it.

**#280, a proof and its print**

- [x] `Sheet(scale=)`, 1.0 unless given: render pixels to one full-size pixel. Handed a sheet, positions and
      arrays are render pixels, lengths are full-size, and the function multiplies them by `sheet.scale`. It
      holds for `wash`, `wash_cells`, `charge`, `salt`, `pastel`, `paper_plate` and the sheet's own noise.
- [x] A wash proofed at a scale of a half, a quarter and a fifth has its edge in the place the full-size
      one's has once brought down to that size, and as soft, within 1 render pixel; its rim is as wide
      within 2.
- [x] Each noise field of a proof correlates with the print's, brought down to its size, at over 0.99, and
      its standard deviation is within a fifth of it, so the paper's blotches and its grain are the print's.
- [x] `charge`, `salt` and blooms, which another scale puts in other places, say so in their docstrings.

**#281, body colour, toned paper and pastel**

- [x] `pigment()` finds `chinese_white` (PW4), `lead_white` (PW1, the warm one), `titanium_white` (PW6),
      `naples_yellow` (PY41), `blue_verditer` (PB30, the pale blue) and `potters_pink` (PR233, the pale
      pink), in a script, a theme and the pigment sheet. A density of 0.7 of each, over indigo at full
      strength, comes within 0.25 of its own colour in every channel.
- [x] `Pigment.covers` says which pigments are body colours. `nearest`, and the pigment sheet when it is
      named no pigments, leave them out, so a drawing and the default sheet are painted as before.
- [x] `PAPERS` holds six toned papers, `buff`, `brown`, `blue_grey`, `night`, `black` and `cyanotype`, each
      a `PaperStyle`. At 1:1 each has the speckle, mottle and loose fibres of a dyed sheet: over any 64 px
      square clear of the edge the standard deviation of its 8-bit luminance is 2 or more, where today's
      black is 0.2.
- [x] `pastel(cover, sheet, *, pressure)` lays a dry stick that catches the tooth. The share of the paper it
      covers grows with the pressure, from none at 0 to all at 1, and `pressure` may be a field.
- [ ] A guide shows one white at four densities over a dark wash, and the six papers. The guide `paint-light-on-dark-paper.md` shows the six
      papers. The four densities, of all six body colours over indigo, are on the reference page `pigment-gallery.md` and not in a guide.

**#282, fields from outlines**

- [x] `filled`, `blurred`, `ramp` and `resized` are public, and give the bits the painting kit's gave. The
      kit imports them.
- [x] `edge_distance(mask)` is the signed distance to a mask's edge in pixels, over 0 inside: within 1 pixel
      of the exact distance everywhere on a disc and a square, and within half a pixel (99 in 100 pixels) on
      both. It takes under 4 seconds at 3000 by 3000 on this machine.
- [x] `line_distances(line, *, w, h)` gives each pixel the distance along a line of the nearest point on it,
      and its signed distance to one side.
- [x] `rise_angle(field)` gives the way a field rises as the angle `hatch` takes, and is not finite where
      the field is flat.

## Out of scope

- **The ten showpieces.** They keep their pixels, so the kit keeps what only they need: `depth`, which
  `agate` and `alphabet` use, and the old way of drying a sheet, under a name of its own (`wet_share`). The
  star chart keeps its bare colours. Whoever repaints one of them moves it to the engine's own.
- Raking light on the paper, the wet solver and how each pigment behaves in water (spec 027).
- Pen widths, and tints made of strokes. `ink_lines` is handed a sheet, and its brush is in render pixels
  all the same: spec 029 closes that gap.
- `spatter`, `hatch` and `stamp` are handed no sheet, so they take no scale: work at full size, then multiply
  the points.
- A Prussian blue in the registry. It stains and does not cover; `cyanotype` is a paper.
