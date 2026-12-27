---
name: east-asian-ink
description: Use when painting in the manner of Chinese or Japanese ink painting or woodblock prints - bamboo, orchid, plum, pine, mountains and mist, shrimps, an enso, a hanging scroll, a haiga with its poem, a Hokusai or Hiroshige print. Triggers include "sumi-e", "shan shui", "ink wash landscape", "literati painting", "ukiyo-e", "brush calligraphy", "splashed ink", "bokashi", "a seal in the corner", "vertical Chinese text". Read it before writing any Chinese or Japanese characters into a picture.
---

# east-asian-ink

Load `paint-a-picture` first. Two of its cures are wrong here: do not add stains and pencil lines for age, and do not go over a line twice.

## The one principle

**Each stroke is laid once, and the bare paper is as much the subject as the ink.** So there are few strokes, each decided, none corrected. If a passage is weak, take strokes out.

## Respect

This is a living tradition with a long written criticism of its own, and not a filter.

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

Pressures, tones and dryness, in numbers: [reference/strokes.md](reference/strokes.md).

**Order.** Bamboo: stem from the foot up, a stroke a joint; then joints, twigs, leaves; near dark, then far pale. Orchid: the long leaf, the one that crosses it, the one that breaks the crossing. Landscape: contour, texture strokes, dots, and wash last. A stroke laid later lies over one that is dry, and runs into one that is wet.

**Ink on absorbent paper has no dark rim.** Water runs on into the sheet and leaves the carbon behind. Set `damp=0` on `pyntpot.ink.Sheet`, lay strokes with `pyntpot.ink.lay_strokes`, and for a wash use `pyntpot.ink.wash` at a `pool` of 0.

## The brush

`pyntpot.ink.Tuft` is the brush, `pyntpot.ink.Dip` what it holds, `pyntpot.ink.BrushStroke` where the hand goes, and `pyntpot.ink.lay_strokes` lays a list of them as one density for a pigment: `pine_soot`, cool and matt, or `oil_soot`, warm. Take a stroke's ink from `pyntpot.ink.INK_TONES`.

- Points are in the sheet's pixels and every length is full-size, so call `stroke.scaled(sheet.scale)` for a proof.
- Put **all** the strokes that are dry on dry in one call: short ones are worked together, and 5,000 pine needles take some 7 seconds of processor time. Keep `width_px` times `wet` under 10 for needles.
- `run_px` runs the strokes of one call together, wet. For ink that spreads in the paper, hand the `ink`, `water` and `box` of `pyntpot.ink.brush_mark` to `pyntpot.ink.WetWash`.
- A stroke runs dry after `carry` of its own widths. Raise it for a line that must not break.

**The strokes by name** are kits beside the pictures, to copy and retune: `examples/pictures/ink_strokes_kit.py` (rock, earth, moss, water), `examples/pictures/ink_plants_kit.py` (bamboo, orchid, plum branch, pine) and `examples/pictures/ink_plum_kit.py` (plum flowers from the front, the side, behind and in bud). No two of anything are twins, so never repeat one by hand.

## Woodblock

Another craft: flat colour, a cut line, no pooled edge. See [reference/woodblock.md](reference/woodblock.md) before you start one.

## Worked example

`scripts/bamboo_leaves.py OUT`, 460 by 680 pixels in a few seconds, after no one. Its weak point is the composition, which is a specimen and not a picture.

## Gotchas

- **No two joints alike.** Ticks from one profile read as a machine part at once.
- **Pine soot is the cool, matt ink and oil soot the warm one.** A brief had them the other way round.
- **A figure in a seal of 28 px vanished.** 44 px on a sheet 460 wide, and a figure that fills it.
- **A key line broke into dashes.** The brush had run dry, and the knife cut away what was thin. `carry` in the hundreds, `split` and `grain` at 0.
- **A flower's twig stopped short of it.** `plum_flower` draws no stalk: end the twig at the place you give it.
- **Dry-brush speckle all of one size gave us away.** On the old sheets a dry brush breaks in soft-edged patches 4 to 8 px across, and ends in tines.
