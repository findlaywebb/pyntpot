---
name: tune-the-paint
description: Use when changing how pyntpot's engine itself paints - the wash and its edges, granulation, pens, crayon and stipple tints, paper grain, the wet simulation - as against changing one picture. Triggers include "the wash looks like a filter", "the grain is wrong", "make the pen better", "add a new brush or tint", "tune the simulation", "why did the goldens move", "make the edges darker", "add a paper". Covers measuring against a scan, what may not move, and the limits of WetWash.
---

# tune-the-paint

For edits to `src/pyntpot/ink/` or `src/pyntpot/letters/` for the sake of a look. If one picture is wrong, change the picture: load `paint-a-picture`.

## The one principle

**Measure a scan, then match it; and nothing that is painted today moves.**

## Measure

1. Find the passage in a real work, at a known size. Check that the scan has a surface: some are cleaned to a flat colour between the lines, as our Playfair is.
2. Cut a square with no line or edge in it, 64 px a side or more, from the scan and from ours, at the same print size:

   ```bash
   uv run python .claude/skills/tune-the-paint/scripts/measure_tone.py scan.jpg@940,380,96 ours.png@32,32,96
   ```

   It prints the mean tone, the strength of the grain at 1 to 16 px, and how even that strength is from place to place.
3. Match the mean first. Grain grows with the tone, so two patches of different darkness cannot be compared.
4. Match the shape of the column, and then look. The numbers do not see direction, clumping or edges.

Numbers already taken are in the style they serve.

## Where a look lives

| Look | Module |
| --- | --- |
| A dry wash's edge, rim, grain and blooms | `pyntpot.ink.washing`, `pyntpot.ink.bloom` |
| Water that moves: how it runs; how each paper drinks; how each pigment settles and spreads | `pyntpot.ink.wet_flow`; `pyntpot.ink.paper_kinds`; `pyntpot.ink.pigment_behaviour` |
| The paper's own noise; its colour, pulp and aged edge | `pyntpot.ink.sheet`; `pyntpot.ink.paper`, `pyntpot.ink.paper_pulp`, `pyntpot.ink.paper_ageing` |
| Pigment over pigment | `pyntpot.ink.compositing` |
| A pen's line; a soft brush's stroke | `pyntpot.ink.pen` says it, `pyntpot.ink.pen_inking` lays it; `pyntpot.ink.tuft`, `pyntpot.ink.tuft_hairs` |
| Crayon, stipple, ruled and mezzotint tone; pastel | `pyntpot.ink.tinting`, `pyntpot.ink.stippling`; `pyntpot.ink.pastel_marks` |
| A fill that misses; a line redrawn | `pyntpot.ink.hand_colouring`; `pyntpot.ink.line_redrawing` |
| Letters in ink or pencil | `pyntpot.letters.inking`, `pyntpot.letters.letter_ink` |

## What may not move

The map goldens, the docs images, the pinned hashes and the gallery's pictures. So:

- **New behaviour is opt in.** A new argument's default gives today's bits, and a test says so.
- **A new noise field draws from a generator of its own.** One more draw from the sheet's own moves every field after it. `noise` of `pyntpot.ink.Sheet` takes an `rng` for this.
- **Every length goes by `sheet.scale`** where a sheet is handed in, so a proof is the print made small (ADR 0114). Test it at 1/3 as well as at 1.
- To see what a change moves, repaint into a scratch directory and compare lossless files, for lossy ones showed 14% where 0.4% had moved; CONTRIBUTING.md, "Golden and docs images", has the commands. It is slow.
- The gallery is pinned by the means of 16 px blocks, so a change to grain alone can pass: look.
- What must move is a golden regeneration with an ADR of its own, and not a line in this diff.

## The wet simulation

In `pyntpot.ink.wash` no water moves: it is a mask with an edge, a rim and grain laid on it. In a `pyntpot.ink.WetWash` the same marks come of the water: change what the water, the paper or the pigment does, and not the mark. How to handle it, what it costs and **what it does not do**, which is the list to begin with, are in [reference/wet-simulation.md](reference/wet-simulation.md). A pigment's manners are its row of `pyntpot.ink.BEHAVIOURS`; one with no row gets a middling one. Do not improve `wash` to do what the simulation is for.

## Gotchas

- **Lattice noise shows its lattice at small cells**: a crayon at 2 px came out in blocks. Blur white noise instead.
- **A blur's width comes in steps, and none is under 1.41 px**: 0.5, 1.0 and 1.5 give one field, so a proof can be softer than the print.
- **Drying the sheet by changing its `wet` array paled every wash**, because the tone reads it too. `damp` is read by the edge alone.
- **Two marks with one seed and one shape were identical to the bit**, wherever they lay. Key a mark on its place as well.
- **A tint is judged on its own tone.** At 0.45 our crayon had nearly twice the grain of Nightingale's, and looked wrong; at the tone of hers, 0.33, it was within a tenth of it.
