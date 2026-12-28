---
name: period-data-graphics
description: Use when drawing data so that it looks engraved, ruled and coloured by hand, after Playfair, Nightingale, Minard, John Snow, Marey, Du Bois or Humboldt, with old figures or with today's. Triggers include "chart in the style of Playfair", "coxcomb", "flow map like Minard", "19th-century infographic", "make this graph look hand drawn", "a train graph", "modern data in an old form", "geological section", "our charts look plotted", "pyntpot.charts". Not for a chart in a dashboard or a report, not for a map of countries, a continent or the world, which atlas-plates has, and not for the route maps pyntpot.maps paints.
---

# period-data-graphics

Load `paint-a-picture` first: the look loop, true data and the gallery are there. For a map of countries or of the world load `atlas-plates` as well: `pyntpot.atlas` lays the Earth flat, and shades, dots and bands it.

## The one principle

**A period plate is two crafts that miss each other.** An engraver ruled lines that are nearly perfect; a colourist, paid by the sheet, filled them afterwards and strayed. `pyntpot.charts` does both of those. What is left to you is what the plate says, and whether it is so.

## The package, or by hand

`pyntpot.charts` is the way to draw a chart. The script is a list of what the chart shows, and a manner does the rest: the colour misses, the grid stops at a bar and round a word, ink goes over colour. Read `docs/how-to/draw-a-chart-by-hand.md` before you write one: a chart in five steps, and **which parts make which old chart**. Every part is on `docs/reference/charts.md`. A script takes this one package whole:

```python
from pyntpot import charts
```

| The picture | Draw it |
| --- | --- |
| Values on a side, on a map, round a dial or along a ribbon | With the parts |
| The same, and one thing no part does | The parts, and a `Drawn` for that thing |
| A landscape or an object that carries measures | By hand, on a `charts.Panel`: [reference/by-hand.md](reference/by-hand.md) |

Before you draw a thing yourself, look for the option: `Wedges(stacked=True)` lays causes end to end, `Tallies(names=, led=True, square_ends=True)` names each pile, leads a line to it and squares its bars, and `Shapes(lined=8)` has water-lines. "What no part does" on the reference page says how to draw the rest.

It sums, bins and sorts nothing: give it columns that are ready. Give `Bars` and `Curve` the same `Panel`, and a second panel with the same `across` hangs a chart under another, as Minard's cold hangs under his march.

## The manner is one word

| Manner | After | What it does |
| --- | --- | --- |
| `COPPER_ENGRAVING` | Playfair | A burin's flickering line, bars shaded with ruled lines, thin washes, a plate mark |
| `LITHOGRAPH` | Nightingale, Minard, Marey | A whole line, and tints with a stone's grain |
| `GOUACHE` | Du Bois | Streaked body colour, pencil rules, capitals ruled with a set square |

`dataclasses.replace` changes any of it: `replace(charts.LITHOGRAPH, type_px=34)`. What the manner cannot know is what each maker did with the form:

| After | The idea | What makes it his or hers at 1:1 |
| --- | --- | --- |
| Playfair, 1786 | A line, and the space between two lines | A stripe of colour laid beside a hairline by another movement; the title in the emptiest part of the grid, roman capitals and italic by turns |
| Nightingale, 1858 | Area as deaths, wedge by wedge | No outline on the blue; months set round the arc; a note in italic with a hanging indent. Before any chart of areas: [reference/areas.md](reference/areas.md) |
| Minard, 1869 | Width as number, along a journey | One flesh tint, one black; figures written across the band. Before any flow or map: [reference/maps.md](reference/maps.md) |
| Snow, 1855 | A mark for each death, where it happened | Bars piled back from the street; street names letterspaced; almost no colour |
| Marey, 1885 | A train is a line, and its slope is its speed | Hours along, stations down at their true distances, two weights of grid |
| Du Bois, 1900 | A shape that answers a plain question | Crimson, gold, green and black; figures lettered on the colour |
| Humboldt, 1807 to 1817 | A section or a map with scales down each side | Names written on the slope at their heights; tints that fade away from their line. By hand |

## In what order

1. **Say the plate's one idea in a sentence, and check it against the table** before anything is lettered. See below.
2. Choose the form by the idea, and the manner by the form.
3. Set the size, 2,400 to 3,600 wide, then the panel. Leave a fifth of the height under it for the axis, the note and the credit, and as much over it for `Chart(title=...)`. A `Title` among the parts stands inside the grid and needs none: put it where the data is not.
4. With a `Frame`, give the axes `ruled=False`. If the frame has a `room_px`, their `gap_px` is that and 20 more, or the figures stand on the border.
5. Measures with round ends past the data. Then the parts, in any order: colour goes under ink, and ink under words.
6. Paint it with `charts.paint_chart(chart, scale=1/3, seed=...)`. Every line is where the print has it.
7. **Look at what catches the eye, and look it up in the table.** It is the finding, or a slip in the figures.
8. Move the words that meet, with `off` on a `Note`. Nothing moves them for you. A `name` runs along its curve, so on a ragged one use a `Note` with an `off`.
9. Paint it whole, and read the values back.

## A part of your own

`charts.Drawn` is a part, and goes in the list with the rest: the grid gives way to it, and colour keeps off colour. Put places in it with `panel.at(across, up)` or `dial.at(turn, amount)`, in full-size pixels.

```python
def marked(on: charts.Panel, year: float, amount: float) -> charts.Drawn:
    """A ring round one value."""
    turn = np.linspace(0, 2 * np.pi, 40)
    ring = on.at(year, amount) + 14 * np.stack([np.cos(turn), np.sin(turn)], 1)
    return charts.Drawn(lines=[charts.Inked([ring], "outline", "exact")])
```

It takes `Coloured` shapes, `Striped` lines, `Inked` lines, `words` as `pyntpot.letters.Setting`, and `clear`, ground that hairlines stop at. A part can also be taken to pieces: `grid.drawn(manner)` gives its `Drawn`, to change with `replace`. For more than that, `charts.chart_layers` gives the paint, the ink and the words before they are put together.

## Today's figures in an old form

- **Check the claim, not only the figures.** Playfair is remembered for wages against wheat, and it is easy to write that the wages overtook it. They never do: at the nearest, 1785, the quarter of wheat is still 1.8 weeks' wages. Work each sentence out from the table, in the script or beside it.
- **One idea a plate.** The rest of the table is another plate, or is left out and said to be.
- **Keep the old graphics, and not the old words for people.** Say it in today's language, or the source's own where that is today's, and letter a note that it is reworded, as `examples/pictures/du_bois_kit.py` does.
- **Letter the source's credit line as its licence gives it**, word for word, in `credit`. The README beside each table has it.
- **Read values back off the finished plate**, and give the worst error in the units of the table and how many were read. Take the column of pixels at `panel.at`, find the thing in it by its colour, and turn the row into a value with `panel.read`. A bar is read at its end, a wedge along rays, and marks are counted: the references say how. A curve is read at its ink, since the stripe strays, and only where it is not steep: `read_back` in the example does it.
- **Say what the figures cannot say**: whom they leave out, what was estimated, what is our choice. On the plate if a reader would be misled without it, else in the `data` of its entry.

## Worked examples

`scripts/boys_and_girls.py OUT`, a third of a print, 800 pixels wide in about five seconds of processor time: two curves, the space between them, and the values read back. Of 164 values 82 lie where a curve is level enough to read; half of the boys' are within 18 christenings, half of the girls' within 35, and the worst is 137 off, where a pixel is 24. Weak points: the lines are ragged, so Playfair's calm is not in it, and at this size the credit can hardly be read. In the gallery:
- `examples/pictures/house_and_wages.py`: Playfair's wheat with houses for it, bars in two colours by `np.where`, and the credit of an open licence.
- `examples/pictures/deaths_by_month.py`: 24 months once round a dial, two causes end to end, a line for the usual.
- `examples/pictures/windermere_overflows.py` and `examples/pictures/electricity_by_cable.py`: marks and flows on a map.
- `examples/pictures/wealth_by_race.py`: one share as two fields of body colour, lettered by the kit for Du Bois, and a line of what the share would be if it were even.
- `examples/pictures/paris_lyon_trains.py`: 308 trains, and a grid in pens of its own.
- `examples/pictures/other_suns.py`: a round scheme almost all of its own parts, on a `Log`.

Widths, strays and grains, measured off the plates: [reference/lines-and-tints.md](reference/lines-and-tints.md). Letter sizes: `paint-a-picture/reference/lettering.md`.

## Gotchas

- **The deepest notch on a plate looks to be a copying slip.** 1704 in Arbuthnot's table has the figures of 1674 again, boys and girls both. The plate showed it. It is drawn as it stands, with a note.
- **"Boys" lettered along a ragged curve came out upright on a spike.** The figures of the axes stood on the frame, too. Both cures are in the order above.
- **Minard's places are where his plate has them, not at their true latitudes.** Plotted truly, the retreat lies over the advance and the picture is unreadable. Say whose places they are, and spell them as he does: `Moscou`.
- **A train graph with a dense grid wants three strengths**, or the grid drowns the trains. They are in the numbers.
