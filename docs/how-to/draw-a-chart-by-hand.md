# Draw a chart by hand

Make a chart that looks engraved, printed from stone or painted on a board, from a table of figures. You say what is on
it, as a list of parts, and `pyntpot.charts` draws the parts as a hand would. The figures stay true: a line passes within
three pixels of its values.

To rule, colour and letter each line yourself, go to
[When you want to draw it yourself](#when-you-want-to-draw-it-yourself).

![A chart in the manner of 1786, on cream paper in a heavy black border. An ochre line for imports rises, dips in 1755 and climbs steeply; a red line for exports stays low until 1733, almost meets it in 1755, then rises above 1,400 and falls away. The space between them is tinted rose and lettered as the balance against England. A fine grid, years along the foot, thousands of pounds down the right side, and a title in spaced capitals and a running hand.](../images/how-to/chart-from-a-table-finished.webp)

*Painted by `examples/how_to_chart_from_a_table.py`, seed 1786: England's trade with the East Indies, 1700 to 1780, after William Playfair.*

## Steps

The table is three columns: `Year`, `Imports` and `Exports`.

1. Say where a value goes. A measure runs along each side, and a `Panel` is a box of the page, in pixels, with one measure
    across it and another up it. Then rule it. Each part takes the panel first:

    <!-- from examples/how_to_chart_from_a_table.py -->
    ```python
    years, pounds = charts.Linear(1700, 1780), charts.Linear(0, 2000)
    plate = charts.Panel((70, 60, 850, 520), across=years, up=pounds)
    RULED = [
        charts.Frame(plate, room_px=12),
        charts.Grid(plate, up=pounds.every(200)),
        charts.Axis(plate, "foot", gap_px=26),
        charts.Axis(plate, "right", pounds.every(200), gap_px=26),
    ]
    ```

    `Log`, `Categories` and `Dates` are the other measures. A grid or an axis with no values of its own takes round ones.

    ![The empty chart: a heavy border with a fine line inside it, a grid, years along the foot and figures from 0 to 2000 down the right side.](../images/how-to/chart-from-a-table-ruled.webp)

    *Painted by `examples/how_to_chart_from_a_table.py` with `--step 1`, seed 1786.*

2. Draw the figures. A `Curve` takes the two columns, a colour for the stripe that runs beside its line, and a name, which is
    lettered along it:

    <!-- from examples/how_to_chart_from_a_table.py -->
    ```python
    imports = charts.Curve(
        plate, TABLE["Year"], TABLE["Imports"], "#c98f1f", name="Line of Imports", name_at=0.45
    )
    exports = charts.Curve(
        plate, TABLE["Year"], TABLE["Exports"], "#b3243c", name="Line of Exports", name_at=0.2
    )
    CURVES = [imports, exports]
    ```

    ![The same chart with an ochre line and a red one, each with a broad stripe of colour on its upper side and its name along it. The grid stops round the names.](../images/how-to/chart-from-a-table-curves.webp)

    *Painted by `examples/how_to_chart_from_a_table.py` with `--step 2`, seed 1786.*

3. Colour what matters. `Between` fills the space between two curves, in one colour where the first is on top and in another
    where the second is. Here the second colour never shows: imports are always the larger.

    <!-- from examples/how_to_chart_from_a_table.py -->
    ```python
    AGAINST = [charts.Between(imports, exports, "#d98f8a", "#8fae7a")]
    ```

    ![The same chart with a rose tint between the two lines and the grid ruled over it.](../images/how-to/chart-from-a-table-coloured.webp)

    *Painted by `examples/how_to_chart_from_a_table.py` with `--step 3`, seed 1786.*

4. Letter it. A `Title` stands on clear paper, and a `Note` says something about one value. Give a note an `off` to set it to
    one side, with a line to what it is about:

    <!-- from examples/how_to_chart_from_a_table.py -->
    ```python
    WORDS = [
        charts.Title(
            "Imports & Exports\nto and from the East Indies\nfrom 1700 to 1780", (300, 96), size=0.85
        ),
        charts.Note(plate, "The Balance\nagainst England", to=(1735, 640)),
    ]
    ```

    A `Chart` puts the parts on a page. Their order does not matter: colour goes under ink, and ink under words. Its `note` and
    `credit` are set under everything:

    <!-- from examples/how_to_chart_from_a_table.py -->
    ```python
        return charts.Chart(
            size=(960, 660),
            parts=[part for parts in STEPS[:step] for part in parts],
            note=NOTE if done else "",
            credit=CREDIT if done else "",
            manner=MANNERS[manner],
        )
    ```

    `paint_chart` gives an RGB array. This is the chart at the top of the page:

    <!-- from examples/how_to_chart_from_a_table.py -->
    ```python
        save_image(charts.paint_chart(chart(step, manner), seed=1786), path, seed=1786)
    ```

5. Choose how it is made. A manner is the paper, the pens, the way colour goes on and the faces. Three are ready:

    <!-- from examples/how_to_chart_from_a_table.py -->
    ```python
    MANNERS = {
        "engraving": charts.COPPER_ENGRAVING,
        "lithograph": charts.LITHOGRAPH,
        "gouache": charts.GOUACHE,
    }
    ```

    `dataclasses.replace` changes one: another paper, a wider pen, other colours. A part with no colour of its own takes the
    manner's next one.

    ![The same chart as if painted on a drawing board: opaque rose between the lines, streaked by the brush, square-cornered capitals, and a title between ruled pencil lines on a grey-cream board.](../images/how-to/chart-from-a-table-gouache.webp)

    *Painted by `examples/how_to_chart_from_a_table.py` with `--manner gouache`, seed 1786.*

## Result

```bash
uv run python examples/how_to_chart_from_a_table.py out/
```

It writes `out/chart.png`, 960 by 660 pixels. For a quick look at a large chart, give `paint_chart` a `scale` of 0.3: it is the
same chart, smaller. [`wheat_from_a_table.py`](https://github.com/findlaywebb/pyntpot/blob/main/examples/wheat_from_a_table.py)
makes the whole of Playfair's plate of wheat and wages in under 80 lines.

## Which parts make which chart

| An old chart | Its parts |
| --- | --- |
| William Playfair's imports and exports, 1786 | two `Curve`s and `Between` |
| His price of wheat and wages of labour, 1821 | `Bars` with a `Curve` for their `foot`, `Between`, and `Spans` for the reigns |
| Joseph Priestley's chart of lives, 1765 | `Spans` |
| John Snow's deaths about Broad Street, 1855 | `Tallies` over streets drawn with `Lines`, on `Panel.to_scale`, with a `ScaleBar`. Lakes and coasts are `Shapes`, with `lined=8` for water |
| Florence Nightingale's causes of mortality, 1858 | `Wedges` on a `Dial`, in `LITHOGRAPH`. Hers are each measured from the centre; `stacked=True` lays them end to end |
| Charles Minard's march on Moscow, 1869 | `FlowBand` over rivers drawn with `Lines`, on `Panel.of_map`, and a `Key` |
| Étienne-Jules Marey's train graph, 1885 | `Lines` over two `Grid`s, with the stations as an `Axis`'s `texts` |
| W. E. B. Du Bois's spirals and fans, 1900 | `Coil`, and `Wedges` with `by="angle"`, in `GOUACHE` |

What no part does, draw in a `Drawn`: shapes, lines and words of your own, placed with the panel's `at`. It goes in the list
with the others, and the grid stops at its words and its solid shapes. The [reference](../reference/charts.md#what-no-part-does) says how
for the things that are asked for most.

## When it goes wrong

- A `ValueError` names a part and a row: a value is missing, or is off the end of its measure. The message says which.
- `Bars` says that a bar is under half a pixel wide: there are more rows than the panel has room for. Add them up into weeks or years, or draw a `Curve`.
- `Dates` says that 1910 is a number: write a year in quotes, `"1910"`.
- A warning in the log says that the last row of `Bars` is not drawn: with no `wide` each bar runs to the next row, so the last only ends the one before it.
- Two names lie on each other: words are never moved for you. Change `name_at`, or a note's `off`.
- Lines look too heavy on a small copy: the chart was painted large and then shrunk. Paint it at the `scale` you want.

## When you want to draw it yourself

Rule, colour and letter the chart line by line. The lines are your own data, as points in pixels. The same steps suit a
diagram, a table or the frame of any picture.

Work through [Paint a watercolour](../tutorials/paint-a-watercolour/index.md) first. This part does not teach `Sheet`,
`composite` or washes again.

![A chart in the manner of 1786, on cream paper in a heavy black border. Two curves cross twice, in March and in September. A broad stripe of colour runs beside each, red-brown for the day and blue for the dark. Between them the paper is ochre in summer and grey-blue at both ends of the year, the blue crossed by slanting white lines. A fine grid, months along the foot, hours down the right side, and a note with an arrow to the place where day and dark are equal.](../images/how-to/hand-drawn-chart.webp)

*Painted by `examples/how_to_hand_drawn_chart.py`: the hours of day and of dark at Ambleside through a year.*

1. Rule the grid. `grid_lines` places the lines, `ruled` draws each as a hand draws it along a straight edge, a
    little off true and a little past its ends, and `ink_lines` inks them with a `Pen`:

    <!-- from examples/how_to_hand_drawn_chart.py -->
    ```python
        grid = ruled(grid_lines(box, drawn.months[1:-1], drawn.hours[1:-1]), over_px=2, seed=5)
    ```

    <!-- from examples/how_to_hand_drawn_chart.py -->
    ```python
        fine = ink_lines(grid, division, sheet, seed=5)
    ```

2. Draw the curves freehand. `redraw_line` strays from your points by under a pixel and lifts the pen now and then:

    <!-- from examples/how_to_hand_drawn_chart.py -->
    ```python
        hand = Looseness(sway_px=0.7, pull_px=320, pull_gap_px=2)
        both = (drawn.day, drawn.dark)
        curves = [stroke for line in both for stroke in redraw_line(line, hand, seed=7)]
    ```

    A pixel here is worth about 80 seconds of daylight. Choose a sway that your readers will not take for data.

3. Give outlines and divisions pens of different weights. On a plate the eye goes to the heavy lines, so a grid as
    dark as the curves hides them:

    <!-- from examples/how_to_hand_drawn_chart.py -->
    ```python
    OUTLINE_PX, DIVISION_PX = 1.6, 0.7
    ```

    <!-- from examples/how_to_hand_drawn_chart.py -->
    ```python
        # A curve is pushed as often as it is pulled: a nib that swells less keeps its weight both ways.
        outline = replace(Pen.pointed(OUTLINE_PX), swell=0.15, speed=0.05)
    ```

    | Line | Pen | Width in pixels |
    | --- | --- | --- |
    | A curve, an outline, the line that matters most | `Pen.pointed` | 1.6 |
    | Ticks, a leader | `Pen.ruling`, `Pen.pointed` | 1.0 to 1.2 |
    | A grid, the divisions inside an outline | `Pen.ruling` | 0.7 |
    | Pencil guide lines | `Pen.pencil` | 2 |

    A pencil line 1.4 pixels wide, laid at a strength of 0.34, has places 1 to 8 pixels long that are so pale they
    read as gaps. Use a pencil of 2 pixels, or a strength of about 0.5.

4. Colour the shapes by hand. A colourist worked on a dry print, so make the sheet nearly dry. At the usual `damp` of 1
    the edge of a wash fades over 6 pixels and looks sprayed; at 0.15 it stops within 2:

    <!-- from examples/how_to_hand_drawn_chart.py -->
    ```python
        sheet = Sheet(w=W, h=H, gran_px=4.0, seed=SEED, damp=0.15)
    ```

    `hand_colour` lays a flat, pale wash that misses the outline by up to `miss_px`:

    <!-- from examples/how_to_hand_drawn_chart.py -->
    ```python
        light = hand_colour(summer, sheet, body=0.26, miss_px=3, seed=1)
        dark = hand_colour(np.maximum(winter, autumn), sheet, body=0.32, miss_px=3, seed=2)
    ```

    `summer`, `winter` and `autumn` are masks of the space between the curves, from `filled`. For a printed tint in place
    of a wash, give the mask to `tint`, which has a crayon's grain, dots, ruled lines and a mezzotint.

5. Lay a broad line of colour beside each curve, as Playfair did, so that a reader can follow it past the place
    where the two cross. It is the same points drawn again by a looser hand with a wide pen, 2 pixels off the ink:

    <!-- from examples/how_to_hand_drawn_chart.py -->
    ```python
        broad = replace(Pen.ruling(5), skip=0.05, vary=0.18)
        day, night = (
            ink_lines(redraw_line(line - (2, 2), LOOSE, seed=n), broad, sheet, seed=n)
            for n, line in enumerate((drawn.day, drawn.dark))
        )
    ```

6. Leave white lines in a wash, if you want them. Ink the lines as you would in black, then give them to `resist`,
    which keeps the wash off them:

    <!-- from examples/how_to_hand_drawn_chart.py -->
    ```python
        white = ink_lines(ruled(slant, slack_px=0.4, seed=3), Pen.ruling(1.8), sheet, seed=3)
        dark = resist(dark, white, sheet)
    ```

7. Frame it. `engraved_border` rules a heavy line with a fine one inside it, and neither is even:

    <!-- from examples/how_to_hand_drawn_chart.py -->
    ```python
        frame = engraved_border(BORDER, sheet, seed=8)
    ```

8. Add the axes and a note. `axis` gives the ticks as lines to ink and the labels as settings to letter. Labels come
    at distances along the axis, and `ticks_at` puts the ticks elsewhere, here at the ends of the months:

    <!-- from examples/how_to_hand_drawn_chart.py -->
    ```python
        months = axis(
            list(zip(middles, calendar.month_abbr[1:], strict=True)),
            [(drawn.months[0], bottom), (drawn.months[-1], bottom)],
            words,
            ticks_at=[x - drawn.months[0] for x in drawn.months],
            style=TickStyle(tick_px=7),
        )
    ```

    `leader` draws the line from a note to what it names, and `arrow` puts a head on it:

    <!-- from examples/how_to_hand_drawn_chart.py -->
    ```python
        led = leader(note, (x, y + 14), bend_px=9)
    ```

    <!-- from examples/how_to_hand_drawn_chart.py -->
    ```python
        pointer = ink_lines(arrow(led.rules[0], 9), Pen.pointed(1.2), sheet, seed=10)
    ```

9. Put the washes on the paper first and the ink over them, then letter it. `inscribe` sets each label in the face it
    names:

    <!-- from examples/how_to_hand_drawn_chart.py -->
    ```python
        out = composite([*coloured(drawn, sheet), (0.93 * black, rgb(INK))], paper, style)
    ```

    `black` is every density of ink combined with `np.maximum`, so lines that cross are no darker where they meet.

```bash
uv run python examples/how_to_hand_drawn_chart.py out/
```

It writes `out/chart.png`, 960 by 720 pixels. Look at it at its full size: shrunk to fit a window, a line of
0.7 pixels looks far more broken than it is.

When a line or a colour looks wrong:

- A line is dashed when you wanted it whole: look for a `dashes` in your own code. A ruling pen or a pointed pen
  1 pixel wide or more shows paper for a pixel here and there, but does not break. At 0.7 pixels it breaks about once in
  1,600 pixels, for 3 at most.
- A curve is thin on one side of a hill and heavy on the other: the nib swells when it is pulled. Lower its `swell`, as
  in step 3.
- The lines look right on the picture and too heavy on a small proof: give the `Sheet` a `scale` and multiply your points
  by it. Pens follow the sheet's scale by themselves.
- The colour looks sprayed on: the sheet is wet. Lower its `damp`, as in step 4.
- The colour runs over a neighbour: lower `miss_px`, or give each shape a different `seed`.
