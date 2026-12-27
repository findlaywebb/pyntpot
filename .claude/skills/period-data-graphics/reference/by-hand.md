# Drawing a chart by hand

For a picture that `pyntpot.charts` has no part for, and that has too much of its own drawing for a `Drawn` or two. Everything is in `pyntpot.ink` and `pyntpot.letters`.

## In what order

1. Colour, each shape its own call and its own seed: `pyntpot.ink.tint` for a printed tone, `pyntpot.ink.hand_colour` for a brushed one, both on a `pyntpot.ink.misfit` of the mask.
2. The grid, ruled: `pyntpot.ink.grid_lines` through `pyntpot.ink.ruled`, in a `pyntpot.ink.Pen` made by `Pen.ruling`.
3. The data line, in pulls: `pyntpot.ink.redraw_line` with a little `pull_px`, and its stripe as a second `redraw_line` of the same points with another seed.
4. `pyntpot.ink.engraved_border`, then ticks and figures from `pyntpot.letters.axis`.
5. Words last, by `pyntpot.letters.inscribe`.

Values go to pixels and back by a `pyntpot.charts.Panel`, whatever else is by hand.

`examples/how_to_hand_drawn_chart.py` is the one to start from: a Playfair plate 960 pixels wide, explained in `docs/how-to/draw-a-chart-by-hand.md`.

## Pictures drawn this way, a technique each

- `examples/pictures/wheat_and_wages.py`: bars whose tone is ruled line by line, closer toward the right side; a grid stopped short at uneven places round the title; the plate mark and the fold.
- `examples/pictures/march_on_moscow.py`: flat bands that miss their line, a narrow one by less, with crayon rubbed along them. Its places are in `examples/pictures/minard_plate.py`.
- `examples/pictures/causes_of_mortality.py`: wedges printed from several stones, a little out of register; a title cut twice for weight.
- `examples/pictures/heights_and_lengths.py`: mountains side by side, two rows of small local hills in front of the giants.

## What went wrong

- **A tint at the strength that looks right in the code is too strong.** 0.62 of ochre took over the plate; 0.45 did not. In blue, 0.33 is Nightingale's. A brushed wash is paler still: a `body` of 0.26 in ochre, 0.32 in indigo.
- **Hand colouring over an engraving wants a nearly dry sheet.** At the usual `damp` of 1 the edge of `hand_colour` fades over 5.7 px and looks sprayed. At `damp=0.15` it takes 1.7 px, as a brush on a dry print leaves it.
- **Lochs showed slivers of paper** where the tint of a coast was let miss its line. Under about 12 px of width, a tint does not miss.
