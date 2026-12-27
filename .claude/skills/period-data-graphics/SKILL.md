---
name: period-data-graphics
description: Use when drawing data so that it looks engraved, ruled and coloured by hand, after Playfair, Nightingale, Minard, John Snow, Du Bois or Humboldt. Triggers include "chart in the style of Playfair", "coxcomb", "flow map like Minard", "19th-century infographic", "make this graph look hand drawn", "isotherm map", "geological section", "our charts look plotted". Not for a chart in a dashboard or a report, and not for the route maps pyntpot.maps paints.
---

# period-data-graphics

Load `paint-a-picture` first: the look loop, true data and the gallery are there.

## The one principle

**A period plate is two crafts that miss each other.** An engraver ruled lines that are nearly perfect; a colourist, paid by the sheet, filled them afterwards and strayed. Loosen the colour. Leave the line almost alone.

How whole a thin line is depends on how the plate was printed. **An engraved line flickers** (Playfair): `Pen.ruling` as it comes. **A lithographed line is whole** but for a pixel here and there (Minard): the same pen with a `skip` of 0.1. Neither is ever dashed. The counts are in the reference below.

## Who did what

| After | The idea | What makes it his or hers at 1:1 |
| --- | --- | --- |
| Playfair, 1786 | A line, and the space between two lines | A hairline with a stripe of colour laid beside it by another movement; flat pale washes; a triple rule for the one line that matters; the title mixes roman capitals and italic |
| Nightingale, 1858 | Area as deaths, wedge by wedge | Crayon grain with no outline on the blue; months set round the arc in small capitals; a note in italic with a hanging indent |
| Minard, 1869 | Width as number, along a journey | One flesh tint, one black; figures written across the band; a second chart hung below by thin verticals |
| Snow, 1854 | A mark for each death, where it happened | Bars stacked back from the street; street names letterspaced; almost no colour |
| Du Bois, 1900 | A shape that answers a plain question | Opaque gouache in crimson, gold, green and black, streaked; pencil rules still showing; capitals by hand |
| Humboldt, 1807 to 1817 | A section or a map with scales down each side | Names written on the slope at their heights; tints that fade away from their line; two rows of small local hills before the giants, for the scale |

## Start with pyntpot.charts

A chart of parts is most of the way there: `from pyntpot import charts`, a `Panel` with its measures, the parts on it, a manner, `paint_chart`. `docs/how-to/draw-a-chart-by-hand.md` has the five steps and which parts make which old chart. It already rules the grid round the words, keeps colour off colour, misses the lines by a colourist's few pixels and shades bars closer to the right. Paint a proof at `scale=0.3`, then look at 1:1. Go under it with `Drawn`, a part of your own shapes, lines and words, before you write a line of what follows.

- **Tone is read as number.** Two equal wedges in one tint came out dark and pale when the crayon tired across both. Lay each by itself, at one strength.
- **Where two tints meet, the darker's edge is what the eye reads.** Let the paler run under it, by 5 px or a third of the rim.
- **Few shading lines run over what they stand on**: about a third stop 1 px over, a quarter 2 px short, the rest 9 to 17 px short, and under a tenth cross it.
- **A crayon's grain goes with the lettering**, a fourteenth of a figure's size and never under 1.3 px. 2.2 px is right on a plate 3,200 wide and is noise on one of 960.
- **Gouache is two strengths of its own colour**, the pigment to the power 0.60 where it is thin and 1.25 where it is thick. Black mixed in for the dark streaks turns gold to olive.
- **The parts have what painters asked for twice**: `Wedges(stacked=True)`, `Tallies(names=, led=True, square_ends=True)`, `Shapes(lined=8)`. The reference page's "What no part does" has the rest.
- **Small capitals need air**: at least 0.3 of their height between two, or they run together.

## In what order, by hand

1. Colour, each shape its own call and its own seed: `pyntpot.ink.tint` for a printed tone, `pyntpot.ink.hand_colour` for a brushed one, both on a `pyntpot.ink.misfit` of the mask.
2. The grid, ruled: `pyntpot.ink.grid_lines` through `pyntpot.ink.ruled`, in a `pyntpot.ink.Pen` made by `Pen.ruling`.
3. The data line, in pulls: `pyntpot.ink.redraw_line` with a little `pull_px`, and its stripe as a second `redraw_line` of the same points with another seed.
4. `pyntpot.ink.engraved_border`, then ticks and figures from `pyntpot.letters.axis`.
5. Words last, by `pyntpot.letters.inscribe`.

Widths, strays and grains, measured off the plates: [reference/lines-and-tints.md](reference/lines-and-tints.md). Letter sizes: `paint-a-picture/reference/lettering.md`.

## Worked examples

`examples/how_to_hand_drawn_chart.py` is the one to start from: a Playfair plate 960 pixels wide, ruled line by line, explained in the second half of `docs/how-to/draw-a-chart-by-hand.md`. Then, for one technique:
- `examples/pictures/wheat_and_wages.py`: bars whose tone is ruled line by line, closer toward its right side; a grid stopped short at uneven places round the title; the plate mark and the fold.
- `examples/pictures/march_on_moscow.py`: flat bands that miss their line, a narrow one by less, with crayon rubbed along them. Its places are in `examples/pictures/minard_plate.py`.
- `examples/pictures/causes_of_mortality.py`: wedges printed from several stones, a little out of register; a title cut twice for weight.

## Gotchas

- **Minard's places are where his plate has them, not at their true latitudes.** Plotted truly, the retreat lies over the advance and the picture is unreadable. Say in the caption whose places they are, and spell them as he does: `Moscou`.
- **A band's width is the datum, and a loose edge changes it.** Read widths back off the PNG: eight of Minard's came within 6%.
- **Hand colouring over an engraving wants a nearly dry sheet.** At the usual `damp` of 1 the edge of `pyntpot.ink.hand_colour` fades over 5.7 px and looks sprayed. At `damp=0.15` it takes 1.7 px, as a brush on a dry print leaves it.
- **Lochs showed slivers of paper** where the tint of a coast was let miss its line. Under about 12 px of width, a tint does not miss.
- **A tint at the strength that looks right in the code is too strong.** 0.62 of ochre was heavy enough to take over the plate; 0.45 was not. In blue, 0.33 is Nightingale's. A brushed wash is paler still: a `body` of 0.26 in ochre, 0.32 in indigo.
