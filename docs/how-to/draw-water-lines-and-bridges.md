# Draw water-lines and bridges

Give the water on your map a hand-drawn finish: fading lines that follow each shore out into
the water, and roads that pass over a river instead of tangling with it. Both are fields in a
theme's `basemap` group, and both are off until you set them.

**Before you start:** you need a theme file. [Write a theme](write-a-theme.md) shows how to
make one.

## Line the shores

Set `water_lines` to the number of lines you want. Four suits a coast, and two or three a
card of small lakes:

```yaml
basemap:
  water_lines: 4
```

![The same stretch of Grasmere and Rydal Water twice. Above, the lakes are plain blue washes. Below, dark lines follow each shore and the island a little way out into the water.](../images/how-to/water-lines.webp)

*Painted by `examples/how_to_water.py` (figure lines, theme `examples/themes/ambleside.yaml`). The cells are named no water-lines and four water-lines.*

The first line lies `water_line_gap_px` out from the shore, 5 display pixels by default. Each
gap after it is `water_line_growth` times the one before, and each line is thinner and fainter
than the last. To draw them closer together and evenly spaced:

```yaml
basemap:
  water_lines: 5
  water_line_gap_px: 3.5
  water_line_growth: 1.0
```

![Rydal Water twice. Above, one or two dark lines follow the shore, wide apart. Below, up to four finer lines follow it close together and evenly spaced.](../images/how-to/water-lines-close.webp)

*Painted by `examples/how_to_water.py` (figure close-lines, theme `examples/themes/ambleside.yaml`). Above is `water_lines: 4` alone. The lake is too narrow for four lines at that spacing, so it gets two.*

`water_line_width_px` is the width of the first line, and `water_line_brush` the brush it is
drawn with, whose ink colour the lines take. [Brushes](../reference/brushes.md) lists the ids.

What to expect:

- A line needs open water beyond it, so a tarn or a narrow bay gets fewer lines than you
  asked for, or none, and a line stops where the water narrows on it.
- Lakes and the sea are lined. A river drawn as a stroke is not.
- A lake is lined as far as the ribbon paints it. The sea is lined to the card's edge.
- The lines are painted into the wash plate, so changing any of these fields paints the
  plates again. Nothing is fetched again.

## Carry the roads over the water

Set `bridge_gap_px` to the bare paper you want on each side of the road, in display pixels.
Three suits most cards:

```yaml
basemap:
  bridge_gap_px: 3
```

![The west side of Oxford twice. Above, the river runs over the roads that cross it. Below, the water stops short of each bridge and a short pen line marks each of its edges.](../images/how-to/water-bridges.webp)

*Painted by `examples/how_to_water.py` (figure bridges, theme `examples/themes/oxford.yaml`). The cells are named no bridges and bridges.*

Where OpenStreetMap maps a road as a bridge and the drawn road crosses painted water, the
water stops short of the road on both sides, and a short pen line marks each edge of the
bridge. The road keeps its own colour.

What to expect:

- A bridge needs water the map draws. One over a railway, a road or a stream the map leaves
  out is not marked, and a road mapped without a bridge still crosses as it did.
- A bridge shorter than one display pixel at the card's scale is left out, so a map of a whole
  island shows only its long bridges.
- Where several bridges stand a few pixels apart, as at a harbour, their lines crowd. A smaller
  gap or a [larger card](change-the-card-size.md) helps.
- In a script, set the field before you call `fetch`: the bridges are read into the basemap
  only for a style that draws them. The cached payloads already hold them, so nothing is
  requested again.

[Style fields](../reference/style-fields.md#basemap) lists every field with its default and
range.
