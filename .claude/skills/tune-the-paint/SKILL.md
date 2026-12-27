---
name: tune-the-paint
description: Use when changing how pyntpot's engine itself paints - the wash and its edges, granulation, pens, crayon and stipple tints, paper grain, the wet simulation - as against changing one picture. Triggers include "the wash looks like a filter", "the grain is wrong", "make the pen better", "add a new brush or tint", "tune the simulation", "why did the goldens move", "make the edges darker", "add a paper". Covers measuring against a scan, what may not move, and what is still being built.
---

# tune-the-paint

For anyone about to edit `src/pyntpot/ink/` or `src/pyntpot/letters/` for the sake of a look. If one picture is wrong, change the picture: load `paint-a-picture`.

## The one principle

**Measure a scan, then match it; and nothing that is painted today moves.** By eye alone the engine drifts toward what looks lively at 300%, which at 1:1 is noise.

## Measure

1. Find the passage in a real work, at a known size. Check that the scan has a surface: some are cleaned to a flat colour between the lines (the Playfair we have is one), and there is nothing there to measure.
2. Cut a square with no line or edge in it, 64 px a side or more, from the scan and from ours, at the same print size:

   ```bash
   uv run python .claude/skills/tune-the-paint/scripts/measure_tone.py scan.jpg@940,380,96 ours.png@32,32,96
   ```

   It prints the mean tone, the strength of the grain at 1 to 16 px, and how even that strength is from place to place.
3. Match the mean first. Grain grows with the tone, so two patches of different darkness cannot be compared.
4. Match the shape of the column, and then look. The numbers find the wrong size and strength; they do not see direction, clumping or edges.

Numbers already taken, with their sources, are in the style they serve: tints and lines in `period-data-graphics`, strokes in `east-asian-ink`.

## Where a look lives

| Look | Module |
| --- | --- |
| A wash's edge, rim, grain and backruns | `pyntpot.ink.washing`, `pyntpot.ink.bloom` |
| The paper's own noise; its colour, pulp and aged edge | `pyntpot.ink.sheet`; `pyntpot.ink.paper`, `pyntpot.ink.paper_pulp`, `pyntpot.ink.paper_ageing` |
| Pigment over pigment | `pyntpot.ink.compositing` |
| A pen's line | `pyntpot.ink.pen` says it, `pyntpot.ink.pen_inking` lays it |
| Crayon, stipple, ruled and mezzotint tone | `pyntpot.ink.tinting`, `pyntpot.ink.stippling` |
| A fill that misses, a hand-laid colour | `pyntpot.ink.hand_colouring` |
| A line redrawn | `pyntpot.ink.line_redrawing` |
| Letters in ink or pencil | `pyntpot.letters.inking`, `pyntpot.letters.letter_ink` |

## What may not move

The map goldens, the docs images, the pinned hashes and the gallery's pictures. So:

- **New behaviour is opt in.** A new argument's default gives today's bits, and a test says so.
- **A new noise field draws from a generator of its own.** One more draw from the sheet's own moves every field after it. `noise` of `pyntpot.ink.Sheet` takes an `rng` for this.
- **Every length goes by `sheet.scale`** where a sheet is handed in, so a proof is the print made small (ADR 0114). Test it at 1/3 as well as at 1.
- To see what a change moves, repaint into a scratch directory and compare; CONTRIBUTING.md, "Golden and docs images", has the commands. It is slow: name the images your change can reach.
- The gallery is pinned by the means of 16 px blocks, and a mean does not see grain finer than its block. A change to grain alone can pass: look.
- If something must move, that is a golden regeneration with an ADR of its own, and not a line in this diff.

The rest of a public change is in CLAUDE.md and `new-feature`. Test first, and mutation-test what you changed.

## Still being built

**The wet simulation (spec 027) is not in the package.** `pyntpot.ink.wash` is a mask with an edge, a rim and grain laid on it; no water moves. Its first numbers, from the prototype, are in [reference/wet-simulation.md](reference/wet-simulation.md), and they will change. Do not improve `wash` to do what the simulation is for. The rest of what is coming is in `paint-a-picture/reference/still-to-come.md`.

## Gotchas

- **Lattice noise shows its lattice at small cells**: a crayon at 2 px came out in blocks. Blur white noise instead.
- **Drying the sheet by changing its `wet` array paled every wash**, because the tone reads it too. `damp` is read by the edge alone.
- **Two marks with one seed and one shape were identical to the bit**, wherever they lay. Key a mark on its place as well as its seed.
- **A tint is judged on its own tone.** At 0.45 our crayon had nearly twice the grain of Nightingale's, and looked wrong; at the tone of hers, 0.33, it was within a tenth of it. Nothing needed tuning.
