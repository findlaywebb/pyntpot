# Draw a chart by hand

Rule, colour and letter a chart so that it looks drawn and not plotted. The lines are your own data, as points
in pixels. The same steps suit a diagram, a table or the frame of any picture.

**Before you start:** work through [Paint a watercolour](../tutorials/paint-a-watercolour/index.md) first. This guide
does not teach `Sheet`, `composite` or washes again.

![A chart in the manner of 1786, on cream paper in a heavy black border. Two curves cross twice, in March and in September. A broad stripe of colour runs beside each, red-brown for the day and blue for the dark. Between them the paper is ochre in summer and grey-blue at both ends of the year, the blue crossed by slanting white lines. A fine grid, months along the foot, hours down the right side, and a note with an arrow to the place where day and dark are equal.](../images/how-to/hand-drawn-chart.webp)

*Painted by `examples/how_to_hand_drawn_chart.py`: the hours of day and of dark at Ambleside through a year.*

## Steps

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

## Result

```bash
uv run python examples/how_to_hand_drawn_chart.py out/
```

It writes `out/chart.png`, 960 by 720 pixels. Look at it at its full size: shrunk to fit a window, a line of
0.7 pixels looks far more broken than it is.

## When it goes wrong

- A line is dashed when you wanted it whole: look for a `dashes` in your own code. A ruling pen or a pointed pen
  1 pixel wide or more shows paper for a pixel here and there, but does not break. At 0.7 pixels it breaks about once in
  1,600 pixels, for 3 at most.
- A curve is thin on one side of a hill and heavy on the other: the nib swells when it is pulled. Lower its `swell`, as
  in step 3.
- The lines look right on the picture and too heavy on a small proof: give the `Sheet` a `scale` and multiply your points
  by it. Pens follow the sheet's scale by themselves.
- The colour looks sprayed on: the sheet is wet. Lower its `damp`, as in step 4.
- The colour runs over a neighbour: lower `miss_px`, or give each shape a different `seed`.
