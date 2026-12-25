# Draw water-lines and bridges

Give the water on your map a hand-drawn finish: fading lines that follow each shore out into
the water. It is a set of fields in a theme's `basemap` group, and it is off until you set it.

**Before you start:** you need a theme file. [Write a theme](write-a-theme.md) shows how to
make one.

## Line the shores

Set `water_lines` to the number of lines you want. Four suits a coast, and two or three a
card of small lakes:

```yaml
basemap:
  water_lines: 4
```

The first line lies `water_line_gap_px` out from the shore, 5 display pixels by default. Each
gap after it is `water_line_growth` times the one before, and each line is thinner and fainter
than the last. To draw them closer together and evenly spaced:

```yaml
basemap:
  water_lines: 5
  water_line_gap_px: 3.5
  water_line_growth: 1.0
```

`water_line_width_px` is the width of the first line, and `water_line_brush` the brush it is
drawn with, whose ink colour the lines take. [Brushes](../reference/brushes.md) lists the ids.

What to expect:

- A line needs open water beyond it, so a tarn or a narrow bay gets fewer lines than you
  asked for, or none, and a line stops where the water narrows on it.
- Lakes and the sea are lined. A river drawn as a stroke is not.
- A lake is lined as far as the ribbon paints it. The sea is lined to the card's edge.
- The lines are painted into the wash plate, so changing any of these fields paints the
  plates again. Nothing is fetched again.

[Style fields](../reference/style-fields.md#basemap) lists every field with its default and
range.
