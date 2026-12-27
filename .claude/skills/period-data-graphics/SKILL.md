---
name: period-data-graphics
description: Use when drawing data so that it looks engraved, ruled and coloured by hand, after Playfair, Nightingale, Minard, John Snow, Marey, Du Bois or Humboldt, with old figures or with today's. Triggers include "chart in the style of Playfair", "coxcomb", "flow map like Minard", "19th-century infographic", "make this graph look hand drawn", "a train graph", "modern data in an old form", "geological section", "our charts look plotted", "pyntpot.charts". Not for a chart in a dashboard or a report, and not for the route maps pyntpot.maps paints.
---

# period-data-graphics

Load `paint-a-picture` first: the look loop, true data and the gallery are there.

## The one principle

**A period plate is two crafts that miss each other.** An engraver ruled lines that are nearly perfect; a colourist, paid by the sheet, filled them afterwards and strayed. `pyntpot.charts` does both of those. What is left to you is what the plate says, and whether it is so.

## The package, or by hand

`pyntpot.charts` is the way to draw a chart. The script is a list of what the chart shows, and the manner does the rest: the colour misses, the grid stops at a bar and round a word, ink goes over colour. Start from `examples/how_to_chart_from_a_table.py`, five steps and three manners.

```python
from pyntpot import charts
```

A script may take this one package whole. Every name is on `docs/reference/charts.md`; the docstrings say what each part refuses.

| The picture | Draw it |
| --- | --- |
| Values on a side, on a map, round a dial or along a ribbon | With the parts below |
| The same, and one thing no part does | The parts, and a `Drawn` for that thing |
| A landscape or an object that carries measures | By hand, on a `charts.Panel`: [reference/by-hand.md](reference/by-hand.md) |

It sums, bins and sorts nothing. Give it columns that are ready.

## Which parts make which chart

| After | The idea | Parts |
| --- | --- | --- |
| Playfair, trade, 1786 | A line, and the space between two lines | two `Curve`, `Between` with a colour for each side, `Title` inside the grid |
| Playfair, wheat, 1821 | Amounts over a slower amount | `Bars` with a `Curve` for `foot`, `Between(curve, 0)`, `Spans` for the reigns |
| Nightingale, 1858 | Area as deaths, wedge by wedge | `Dial`, `Wedges`, `Key`, `Paragraph` with a `hang` |
| Minard, 1869 | Width as number, along a journey | `FlowBand` on a `Panel.of_map`, and a second `Panel` under it with the same `across` |
| Snow, 1854 | A mark for each one, where it happened | `Shapes`, `Lines`, `Tallies` with `away` along a street |
| Marey, 1885 | A train is a line and its slope is its speed | `Lines` on a `Panel` whose `up` is kilometres, and a `Grid` in each of two pens |
| Du Bois, 1900 | A shape that answers a plain question | `Coil`; `Wedges` with `by="angle"` on a `Dial` with a `sweep_deg`; `Bars` on `Categories` |

Ruled round any of them: `Frame`, `Grid`, `Axis`. A measure is `Linear`, `Log`, `Dates` or `Categories`, and `every` gives its round values: `years.every(10)`.

**The manner is one word.** `COPPER_ENGRAVING`: a burin's flickering line, bars shaded with ruled lines, thin washes, a plate mark. `LITHOGRAPH`: a whole line and tints with a stone's grain. `GOUACHE`: streaked body colour, pencil rules, capitals ruled with a set square. `dataclasses.replace` changes any of it: `replace(charts.LITHOGRAPH, type_px=34)`.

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
- **Read values back off the finished plate**, and give the worst error in the units of the table and how many were read. Take the column of pixels at `panel.at`, find the thing in it by its colour, and turn the row into a value with `panel.read`. A bar is read at its end. A curve is read at its ink, since the stripe strays, and only where it is not steep: `read_back` in the example does it.
- **Say what the figures cannot say**: whom they leave out, what was estimated, what is our choice. On the plate if a reader would be misled without it, else in the `data` of its entry.
- **Nothing overlaid that adds up.** `Wedges` measures every row from the centre, as Nightingale did. In one month of two years of deaths drawn so, 975 a day would have covered more than half of 1,793 and passed for a part of them. Where causes add to a whole, give it running sums, so that they stand end to end.

## Worked examples

`scripts/boys_and_girls.py OUT`, a third of a print, 800 pixels wide in about five seconds of processor time: two curves, the space between them, and the values read back. Of 164 values 82 lie where a curve is level enough to read; half of those are within 35 christenings and the worst is 137 off, where a pixel is 24. Weak points: the lines are ragged, so Playfair's calm is not in it, and at this size the credit can hardly be read. In the gallery:
- `examples/pictures/house_and_wages.py`: Playfair's wheat with houses for it, bars in two colours by `np.where`, and the credit of an open licence.
- `examples/pictures/paris_lyon_trains.py`: 308 trains, and a grid in pens of its own.
- `examples/pictures/other_suns.py`: a round scheme almost all of its own parts, on a `Log`.

Widths, strays and grains, measured off the plates: [reference/lines-and-tints.md](reference/lines-and-tints.md). Letter sizes: `paint-a-picture/reference/lettering.md`.

## Gotchas

- **The deepest notch on a plate looks to be a copying slip.** 1704 in Arbuthnot's table has the figures of 1674 again, boys and girls both. The plate showed it. It is drawn as it stands, with a note.
- **"Boys" lettered along a ragged curve came out upright on a spike.** The figures of the axes stood on the frame, too. Both cures are in the order above.
- **Minard's places are where his plate has them, not at their true latitudes.** Plotted truly, the retreat lies over the advance and the picture is unreadable. Say whose places they are, and spell them as he does: `Moscou`.
- **A train graph with a dense grid wants three strengths**, or the grid drowns the trains. They are in the numbers.
