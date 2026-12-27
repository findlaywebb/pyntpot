# Drawing a chart by hand

For a picture that `pyntpot.charts` has no part for, and that has too much of its own drawing for a `Drawn` or two. The steps are in `docs/how-to/draw-a-chart-by-hand.md`, under "When you want to draw it yourself". Values still go to pixels and back by a `pyntpot.charts.Panel`.

## Pictures drawn this way, a technique each

- `examples/pictures/wheat_and_wages.py`: bars whose tone is ruled line by line, closer toward the right side; a grid stopped short at uneven places round the title; the plate mark and the fold.
- `examples/pictures/march_on_moscow.py`: flat bands that miss their line, a narrow one by less, with crayon rubbed along them. Its places are in `examples/pictures/minard_plate.py`.
- `examples/pictures/causes_of_mortality.py`: wedges printed from several stones, a little out of register; a title cut twice for weight.
- `examples/pictures/heights_and_lengths.py`: mountains side by side, and small local hills in front of the giants.

## What went wrong

- **A tint at the strength that looks right in the code is too strong.** 0.62 of ochre took over the plate; 0.45 did not. In blue, 0.33 is Nightingale's. A brushed wash is paler still: a `body` of 0.26 in ochre, 0.32 in indigo.
- **Lochs showed slivers of paper** where the tint of a coast was let miss its line. Under about 12 px of width, a tint does not miss.
