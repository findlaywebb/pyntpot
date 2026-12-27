---
name: east-asian-ink
description: Use when painting in the manner of Chinese or Japanese ink painting or woodblock prints - bamboo, orchid, plum, pine, mountains and mist, shrimps, an enso, a hanging scroll, a haiga with its poem, a Hokusai or Hiroshige print. Triggers include "sumi-e", "shan shui", "ink wash landscape", "literati painting", "ukiyo-e", "brush calligraphy", "splashed ink", "bokashi", "a seal in the corner", "vertical Chinese text". Read it before writing any Chinese or Japanese characters into a picture.
---

# east-asian-ink

Load `paint-a-picture` first. Two of its cures are wrong here: do not add stains and pencil lines for age, and do not go over a line twice.

## The one principle

**Each stroke is laid once, and the bare paper is as much the subject as the ink.** So there are few strokes, each decided, none corrected. If a passage is weak, take strokes out. A stroke that failed is not mended: paint it with many seeds and choose one.

## Respect

This is a living tradition, and not a filter.

- **Say after whom.** Name the painter in his own order, family name first where that is the custom, the work, its date, and where it hangs. If it is after no one, say that it is an exercise.
- **Copy only what is long out of copyright.** The rule here is nobody who died after 1950. That leaves out Qi Baishi (1957), whose shrimps everyone reaches for.
- **Text is a real text**, correctly written, with its source, and a translation that is ours or out of copyright. Columns run down, and follow one another from **right to left**. The characters are of one tradition: the traditional forms for a Tang poem, the poet's own kana for a hokku. If you cannot check every character against a source, leave the text out.
- **The seal is our own and neutral**: a leaf, a mountain, the word for ink. Never an artist's seal or signature, nor a made-up one that looks like a person's. Nothing here may pass as genuine.

## Compose

Off centre. One mass, one answer to it, and a large emptiness that has an edge. Near is dark and far is pale, in the same ink. Mist, water and snow are left out, not painted. Things leave the sheet.

## The stroke

| Part of it | What the hand does |
| --- | --- |
| Entry | The tip is set down against the way it will go, or tucked back so that the end is round |
| Pressure | The width. It never stays the same for the length of a stroke |
| Lean | Upright, the tip runs down the middle; on its side, it runs along one edge and the belly breaks first |
| Speed | Slow is wet and whole; quick is dry and streaked |
| Exit | A lift to a point, a stop, or a drag that runs out of ink |

Pressures, tones and dryness in numbers, and what makes a bamboo, an enso and a sheet of water: [reference/strokes.md](reference/strokes.md).

**Order.** Bamboo: stem from the foot up, a stroke a joint; then joints, twigs, leaves; near dark, then far pale. Orchid: the long leaf, the one that crosses it, the one that breaks the crossing. Landscape: contour, texture strokes, dots, and wash last.

## The brush

`pyntpot.ink.Tuft` is the brush, `pyntpot.ink.Dip` what is in it, and `pyntpot.ink.BrushStroke` where the hand goes, with a `press`, a `lean` and a `speed` along the way. `pyntpot.ink.lay_strokes` lays them dry over dry, or with a `run_px` wet into one another.
- **Strokes by name** are in the gallery's kits; each function gives a list of strokes, to change or to lay. `examples/pictures/ink_plants_kit.py`: bamboo, orchid, a plum branch, pine. `examples/pictures/ink_plum_kit.py`: its flowers. `examples/pictures/ink_strokes_kit.py`: rock, moss, water.
- **Ink** is the pigment `pine_soot`, cool and matt, or `oil_soot`, warm. One ink in the five tones of `pyntpot.ink.INK_TONES`. A seal is `cinnabar`.
- **Paper** is a `pyntpot.ink.Sheet` with a `kind` of `xuan`, `washi` or `silk`. Ink on it has no dark rim. Mist, wide washes and wet strokes that creep go in a `pyntpot.ink.WetWash`, a stroke at a time from `pyntpot.ink.brush_mark`; a dry stroke is `pyntpot.ink.lay_strokes`. On xuan the fringe grows with `wet`; on silk keep `wet` to 0.8 or under.

**Woodblock** is another craft: flat colour, a cut line, no pooled edge. `pyntpot.ink.cut_block` cuts a mask in facets, `pyntpot.ink.print_block` prints it with a `pyntpot.ink.wood_grain`, `pyntpot.ink.bokashi` is the wiped grade, and `pyntpot.ink.emboss` presses the paper. The line's brush wants a `carry` of 900, or it dries and the knife breaks it into dashes. Read [reference/woodblock.md](reference/woodblock.md) before you start one.

## Worked example

`PYTHONPATH=examples/pictures uv run python .claude/skills/east-asian-ink/scripts/bamboo_leaves.py OUT`, 460 by 680 pixels in about two seconds, after no one, from the kits. Weak points: no leaf runs dry before its tip, and there are too few to be a plant. In the gallery: `examples/pictures/water_studies.py`, six waters in line alone; `examples/pictures/bamboo_in_wind.py`, `examples/pictures/flower_album.py`, `examples/pictures/pines_in_mist.py` and `examples/pictures/enso.py`, each with its brush; `examples/pictures/clear_morning.py` and `examples/pictures/sudden_shower.py`, printed from blocks.

## Gotchas

- **In a small proof the streaks of a wide, steady curve filled in.** Judge flying white at full size.
- **No two joints alike.** Ticks from one profile read as a machine part at once.
- **A figure in a seal of 28 px vanished.** 44 px on a sheet 460 wide, and a figure that fills it.
- **Dry-brush speckle all of one size gave us away.** On the old sheets a dry brush breaks in soft-edged patches 4 to 8 px across, and ends in tines.
