---
name: period-data-graphics
description: Use when drawing data so that it looks engraved, ruled and coloured by hand, after Playfair, Nightingale, Minard, John Snow, Du Bois or Humboldt. Triggers include "chart in the style of Playfair", "coxcomb", "flow map like Minard", "19th-century infographic", "make this graph look hand drawn", "isotherm map", "geological section", "our charts look plotted". Not for a chart in a dashboard or a report, and not for the route maps pyntpot.maps paints.
---

# period-data-graphics

Load `paint-a-picture` first: the look loop, true data and the gallery are there.

## The one principle

**A period plate is two crafts that miss each other.** An engraver ruled lines that are nearly perfect; a colourist, paid by the sheet, filled them afterwards and strayed. Loosen the colour. Leave the line almost alone.

How whole a thin line is depends on how the plate was printed. **An engraved line flickers**: Playfair's grid thins to under half its ink about 15 times in 1,000 px, for a pixel each time, and is bare once or twice. `Pen.ruling` as it comes does the same, 12 to 19 times. **A lithographed line is whole**: Minard's is, but for a pixel here and there, and a `skip` of 0.1 gives that. Neither is ever dashed. The figures are in the reference below.

## Who did what

| After | The idea | What makes it his or hers at 1:1 |
| --- | --- | --- |
| Playfair, 1786 | A line, and the space between two lines | A hairline with a stripe of colour laid beside it by another movement; flat pale washes; a triple rule for the one line that matters; the title mixes roman capitals and italic |
| Nightingale, 1858 | Area as deaths, wedge by wedge | Crayon grain with no outline on the blue; months set round the arc in small capitals; a note in italic with a hanging indent |
| Minard, 1869 | Width as number, along a journey | One flesh tint, one black; figures written across the band; a second chart hung below by thin verticals |
| Snow, 1854 | A mark for each death, where it happened | Bars stacked back from the street; street names letterspaced; almost no colour |
| Du Bois, 1900 | A shape that answers a plain question | Opaque gouache in crimson, gold, green and black, streaked; pencil rules still showing; capitals by hand |
| Humboldt, 1807 to 1817 | A section or a map with scales down each side | Names written on the slope at their heights; tints that fade away from their line |

## In what order

1. Colour, each shape its own call and its own seed: `pyntpot.ink.tint` for a printed tone, `pyntpot.ink.hand_colour` for a brushed one, both on a `pyntpot.ink.misfit` of the mask.
2. The grid, ruled: `pyntpot.ink.grid_lines` through `pyntpot.ink.ruled`, in a `pyntpot.ink.Pen` made by `Pen.ruling`.
3. The data line, in pulls: `pyntpot.ink.redraw_line` with a little `pull_px`, and its stripe as a second `redraw_line` of the same points with another seed.
4. `pyntpot.ink.engraved_border`, then ticks and figures from `pyntpot.letters.axis`.
5. Words last, by `pyntpot.letters.inscribe`.

Widths, strays and grains, measured off the plates: [reference/lines-and-tints.md](reference/lines-and-tints.md). Letter sizes: `paint-a-picture/reference/lettering.md`.

## Worked example

`examples/how_to_hand_drawn_chart.py` paints a Playfair plate 960 pixels wide, the hours of day and of dark at Ambleside, from numbers it works out itself. Run it with `uv run python` and a directory, look at it at 1:1, and start from it. `docs/how-to/draw-a-chart-by-hand.md` explains each step. Its weak points: nothing is lettered on the washes, where Playfair put his largest words, and one line matters most but is ruled once where he ruled it three times.

## Gotchas

- **Minard's places are where his plate has them, not at their true latitudes.** Plotted truly, the retreat lies over the advance and the picture is unreadable. Say in the caption whose places they are.
- **Spelling follows the source**: his `Moscou`, not ours. A corrected name on an "after" plate is an error.
- **Lattice noise at 2 px shows as blocks in a crayon tint.** Grain has to come from blurred white noise at 1.1 to 1.3 px, which is what `pyntpot.ink.tint` does. Do not make your own.
- **Nightingale's tint has two grains, not one**: dots of a pixel inside clouds of 15 to 40, thinning to one side.
- **A band's width is the datum, and a loose edge changes it.** Read widths back off the PNG: eight of Minard's came within 6%.
- **Hand colouring over an engraving wants a nearly dry sheet.** At the usual `damp` of 1 the edge of `pyntpot.ink.hand_colour` fades over 5.7 px and looks sprayed. At `damp=0.15` it takes 1.7 px, as a brush on a dry print leaves it.
- **A pencil guide line can read as dashes.** `Pen.pencil` at 1.4 px and a strength of 0.34 had pale gaps of 1 to 8 px in one picture. On a plain level line it has about one in 1,000 px, a tenth as many at 2 px, and none at a strength of 0.5.
- **A tint at the strength that looks right in the code is too strong.** 0.62 of ochre was heavy enough to take over the plate; 0.45 was not. In blue, 0.33 is Nightingale's. A brushed wash is paler still: a `body` of 0.26 in ochre, 0.32 in indigo.
