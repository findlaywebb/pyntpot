# Engraved maps: hills, rivers, coasts and seas

From `examples/pictures/africa_in_hachures.py`, 2,600 by 3,080 px, `examples/pictures/mediterranean_chart.py`, 3,200 by 1,768, and `examples/pictures/lines_of_warmth.py`. The helpers are `examples/pictures/engraved_land_kit.py`, `examples/pictures/river_kit.py`, `examples/pictures/engraved_sea_kit.py` and `examples/pictures/engraved_map_kit.py`. A hill sheet of a few kilometres, and what rows of hachures want, are in `period-data-graphics/reference/maps.md`.

## Hills over a continent

- **A range, and not fur.** Leave ground bare where it is level *beside the country round it*. One threshold for all of Africa loses the Ahaggar or fills Ethiopia. `atlas.Hachures` judges so, and `level` moves it.
- **How fine a relief**: at 5 px to a cell ranges look drawn; at 25 px the strokes stand in walls with square ends. For an island take a finer grid than for a continent.
- Drop patches too small to be a range, and break the edge of the bare ground with a little noise.
- Count what is lost and say so. Of 78 named summits over 1,000 m in Africa, 14 have no strokes: lone peaks that a cell of 18 km flattens.
- Two pale washes are enough under it, green and buff, at a density of about 0.1. Say what they mean.

## Rivers

- **Width needs a rule, and a line on the sheet that says it.** A reader takes width for flow. By length of water upstream the Nile is the widest; by flow it is the Congo.
- `atlas.Rivers` widens them by the length of river above each point, and `pyntpot.atlas.rivers` gives their lines already turned downstream. A file of your own may have some run to the sea and some to the source: find the mouth of each joined system from the relief, then order the rest from there, as `examples/pictures/river_kit.py` does.
- From 1.2 px at a source to 6 at the mouth, at 2,600 px wide.

## Coasts

| Manner | How | Numbers |
| --- | --- | --- |
| Water-lines, for land | Lines that follow the shore out, each paler: `atlas.Sea` with `lined=6`. These numbers are the Africa sheet's, by hand | 6, 13, 21.5, 31.5, 43 and 56 px out, 1.25 px wide. A small island gets fewer, or it is a target. None along the frame's cut |
| A heavy edge, for a sea chart | Short strokes from the shore into the land | 8.5 px long, 3.5 apart, 1.9 wide, **nearly all of one length**: with lengths that varied more, the coast's own line hid the short ones and the rest looked like eyelashes |
| A band of colour in the sea | A wash 27 px wide with a ragged wet edge, under the ink, by hand: `edged_px` on `atlas.Land` lays one inside the coast | A density of 0.17 |

## A sea chart

- Figures stand on the place they were read at, 19 px high, 32 px apart in shoals and 54 in deep water, and clear of the coast, names and lines. Two side by side need a gap as wide as a figure, or they are one number: "1101060".
- **Say that a grid is not a lead line**, on the sheet. Compare the figures with the source at its finest, and give the worst.
- Compass lines are straight on `atlas.Mercator` only. Put each centre on a course from the first, or two lines run side by side where one should. They stop at every word and at a coast, but not at an islet.
- A port's name begins about 20 px in from the shore and runs inland. An island's stands in the sea.
- Dots in water under 50 m, closest along its outer edge: `pyntpot.ink.stipple`.

## Lines of equal value

- A line ruled in one weight looks plotted. Give it a graver's swell: `swelled` in `examples/pictures/engraved_map_kit.py` gives `widths` for `pyntpot.charts.Inked`.
- Few lines. Humboldt's chart is a net, a handful of curves and almost no coast.
- Name two or three places that one line joins, and check the value at each.

## Letters

- 23 px is the least for a name on a sheet 2,600 px wide or more, and 28 for a note at the foot.
- Keep a mask of the paper round every letter, and let hachures, rivers, water-lines and lines of the net all stop at it: `round_letters` and `clear_of`.
- Ranges and seas along a bow, with the gaps between the letters alike: `atlas.Names`, or `spread` for a bow of your own.
