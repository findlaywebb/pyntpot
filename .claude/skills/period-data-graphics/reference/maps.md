# Marks and flows on a map

From `examples/pictures/windermere_overflows.py`, a bar for each day after Snow, 2,400 px wide, `examples/pictures/electricity_by_cable.py`, bands after Minard, and `examples/pictures/hachures.py`, a hill sheet after Dufour, 3,000 px wide.

## A mark for each one

- **Place the piles first, then the names**, in a fast proof of lines and words alone. Past about 90 px from its place, lead a line to a pile.
- A bar of 34 by 8.2 px is blacked in with three pulls of a 3.9 px pen, its ends uneven by 0.8 px. One pull of an 8 px pen has round, beaded ends. Rows are 14.8 px apart, five bars to a row: `row=5` on `Tallies`.
- Show the same marks twice, by place and by day. Stop a month's rule at the first bar, or it reads as one bar more.
- **Count every mark back off the finished picture by script**, pile by pile and day by day, and not the total alone. Turn each pile level, count the pieces, and divide those that touch by the area of one bar. There: 364 of 364.

## A band as wide as its number

- Choose `px_each` so that the widest band is about 5% of the sheet's width.
- A band under 2.5 px gets a hairline from `FlowBand`, and needs a note that says so.
- A figure fits on a band over 25 px wide, and a name on one over 43. Otherwise they stand beside it.
- Where places crowd, show that part at twice the scale, easing back to its true shape round it, and say so on the sheet.
- **Read a width** from points picked by eye, clear of lettering, as the mean of about 11 rays side by side, or a grain is read as an edge. There: thirteen wide bands within a pixel, 3% at the worst, and three too thin to read.

## Water and coast

- Water lining, by distance from the shore: 7, 15, 24.5, 35.5, 48, 62, 78 and 96 px, with a 1.35 px pen, each a little paler. The lines stop at the lake's name. The shore never does.
- Or level lines out from the coast, 7 px apart and reaching 9 to 39 px. A soft tint in their place looks airbrushed.
- The coast breaks off where a band or the name of a place lies over it, as an engraver leaves it out.

## Hills by hachures

- **Strokes in rows, not scattered.** `pyntpot.ink.hatch` scatters strokes of about one length by tone, which reads as fur. `pyntpot.ink.hatch_rows` runs each from one height to the next, so that its length is the slope, and gives its widths too, thick at the top and thin at the foot, for `pyntpot.ink.ink_lines` and a pen 1 px wide.
- A row wants to be 12 to 40 px wide on most slopes. There: 30 m to a row at 2.8 m a pixel. At 25 m the steep rows were stubs, at 40 m the gentle ones read as terraces.
- `spacing_px=4.5` and the `pyntpot.ink.Light` it has when none is given, at 3,000 px wide: strokes 4.5 px apart on the steep and 6 on the gentle, 1.3 to 3.5 px wide. Even the lit side has its strokes.
- Over a continent no one `row` suits lowland and mountain: use `pyntpot.atlas.Hachures`, and read `atlas-plates/reference/engraved-maps.md`. By hand, give `hatch_rows` a root of the heights, which falls the same way.
- **The white is the drawing.** Level ground, crests and hollows come out white. Put in `bare` the lake, the bumps of a valley floor, and the lit side of a crest where it stands over the ground about it. Break that edge with a little noise, or the crest is a ribbon.
- **A name in a hill needs no box.** Keep strokes 6 px from each letter, and close the gaps up to 32 px between letters: a stroke left between two words reads as a hyphen.
- Blur the heights by half their own cell first. A radar's cells show as steps, and its spikes as stars.
- A fold laid along a change of slope looks like a fault in the ink. Look where the creases fall.
