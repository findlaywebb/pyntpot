# 038: Charts drawn by hand, from a table of figures

Follows specs 029 (the draughtsman's lines) and 034 (data by hand). ADR 0117.

## Problem

The gallery's data pictures look right and cost too much to make. `wheat_and_wages.py` is 371 lines for one chart. Each script works out its own
sums from data to pixels, its own order of colour, ink and words, its own loops of ticks and its own places for labels. None of that is
the picture's subject. Someone with a table should get a chart that looks engraved in 25 to 40 lines, and be able to reach under it.

## What a user writes

A **chart** is a value: a size, a list of parts, a title and a **manner**. One function paints it and another gives its layers.

```python
years, shillings = charts.Linear(1565, 1825), charts.Linear(0, 100)
plate = charts.Panel((222, 392, 2886, 1620), across=years, up=shillings)
wages = charts.Curve(plate, table["Year"], table["Wages"], colour="#b3243c")
chart = charts.Chart(
    size=(3200, 1980),
    parts=[
        charts.Frame((182, 168, 3018, 1652)),
        charts.Grid(plate, across=years.every(5), up=shillings.every(5)),
        charts.Bars(plate, table["Year"], table["Wheat"], foot=wages, colour="#e0a838"),
        charts.Between(wages, 0, "#4f86a0"),
        wages,
        charts.Spans(charts.Panel((222, 200, 2886, 324), across=years), names, starts, ends),
        charts.Axis(plate, "foot", at=years.every(10), large=years.every(50)),
        charts.Axis(plate, "right", at=shillings.every(5), name="Shillings."),
        charts.Title("Chart\nshewing at one view\nthe Price of Wheat", at=(1232, 466)),
    ],
    note="The Bars are the Price of a Quarter of Wheat; the Red Line, the Wages of a good Mechanic.",
    manner=charts.COPPER_ENGRAVING,
)
save_image(charts.paint_chart(chart, seed=1821), Path("wheat.png"), seed=1821)
```

The whole of it is `examples/wheat_from_a_table.py`.

A round chart, a wedge's area carrying the number:

```python
dial = Dial((2352, 668), radius=900, most=1023, start_deg=180)
chart = Chart(
    size=(3200, 1790),
    parts=[
        Wedges(dial, [disease, wounds, other], ["#7ba3b4", "#cf8f82", "#6d625c"], names=MONTHS),
        Note(dial, "Each wedge is measured\nfrom the centre.", to=(0.4, 900), off=(-330, -330)),
    ],
    title="Diagram of the Causes of Mortality\nin the Army in the East",
    manner=LITHOGRAPH,
)
```

A flow, on a panel whose measures are longitude and latitude, over a table that shares its width:

```python
road = Panel((90, 480, 3130, 1130), across=Linear(24, 37.7), up=Linear(53.8, 55.9))
cold = Panel((90, 1320, 3130, 1500), across=road.across, up=Linear(-30, 0))
chart = Chart(
    size=(3400, 1760),
    parts=[
        FlowBand(road, going, men_going, colour="#cf8a70", px_each=0.0016, figures=True),
        FlowBand(road, coming, men_coming, colour="#231c18", px_each=0.0016, figures=True),
        *(Note(road, name, to=place) for name, place in towns.items()),
        Grid(cold, across=(), up=(0, -10, -20, -30)),
        Curve(cold, longitudes, degrees),
        Axis(cold, "right", at=(0, -10, -20, -30)),
    ],
    title="Carte Figurative des pertes successives en hommes de l'Armée Française",
    manner=LITHOGRAPH,
)
```

## Words

`pyntpot.letters.Mark` is a stroke of the nib, `pyntpot.ink.Flow` is a wash's rim, `scale` is a proof's size and a `field` in `ink` is an array
of values over the paper. So a thing a chart shows is a **part**, a band whose width is a number is a `FlowBand`, what maps numbers to a side is a **measure**
(`Linear`, `Log`, `Dates`, `Categories`), and a box with two measures is a **panel**. ADR 0117 has the reasons for the others.

## Acceptance criteria

- [x] The measures map both ways, give round ticks, and refuse what they cannot hold. A `Panel` and a `Dial` give points as arrays and take them back.
- [ ] `Grid`, `Axis`, `Curve`, `Between`, `Bars`, `Spans`, `Note`, `Title`, `Frame`; `Wedges`, `FlowBand`, `Tallies`, `Coil`, `Dabs`. Each is a frozen
      dataclass that gives what it wants drawn as shapes, lines and words, in full-size pixels, without a sheet. A caller's own object with the same one method is a part too.
      All of them are built but `Dabs`, one dab of colour for each cell of a table. Built besides: `Lines`, `Shapes`, `ScaleBar`, `Paragraph` and `Key`.
- [ ] Four manners: a copper engraving, a lithograph, a gouache drawing board and an observer's notebook. `dataclasses.replace` changes any field.
      There are three, `COPPER_ENGRAVING`, `LITHOGRAPH` and `GOUACHE`, and `replace` changes any field of them. The notebook was not made.
- [x] `paint_chart` lays colour, then ink, then words; stops a grid at a bar and round words; and a proof at a `scale` is the same picture.
- [x] `chart_layers` gives the same colour, ink and words as pigment layers, to add to before they are composited.
- [x] A value read back off a painted line is within the manner's `stray_px`. A wedge's area, a band's width and a coil's length are the numbers.
- [x] A chart in 25 to 40 lines looks like a sibling of the gallery's plates at 1:1.
- [x] One finished picture is ported to it as a script in `examples/` of half its length or less, from the same data file. The gallery's own is unchanged.
- [x] The how-to begins with the short way.
- [x] No runtime dependency is added. No golden, docs image or pin moves. Five docs images are new.

## Out of scope

- Statistics, legends worked out for the caller, interaction, and reading files or data frames.
- What belongs to one picture: folds, the ghost of ink in a closed book, a cartouche's flourishes. They stay in the gallery's kits.
