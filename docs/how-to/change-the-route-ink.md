# Change the route ink

Change the route's colour or width and leave the rest of the map as it is. You do not
need a whole theme: the command line has two options for it, and in Python
`Style.with_route_ink` returns a copy of a style with a new route ink.

**Before you start:** you need a track you can already map, with
[`pyntpot map`](map-from-the-command-line.md) or with a script that calls `fetch`, `paint`,
`letter` and `compose`, such as `examples/route_map.py` from the
[First map](../tutorials/first-map.md) tutorial.

## From the command line

Add `--route-colour`, `--route-width` or both to the `pyntpot map` command. Quote the
colour, because a shell reads `#` as the start of a comment:

```bash
pyntpot map route.gpx -o out/route.png --cache cache/ --contact https://example.org/your-project --route-colour '#6a2c91' --route-width 6.5
```

The colour is `#` and six hexadecimal digits, and the width is in display pixels. Leave
either out to keep the theme's value. The options call `Style.with_route_ink`, so the rest
of this page holds for them too: what the colour and the width change, what is repainted
and the messages under [When it goes wrong](#when-it-goes-wrong), which the command prints
after `pyntpot map: error: `.

## Steps in a script

1. Build the style as before, then ask it for a copy with your ink. The colour is `#`
    and six hexadecimal digits. The width is in display pixels:

    ```python
    style = Style.default().with_route_ink(colour="#6a2c91", width_px=6.5)
    ```

    Leave out either argument to keep the theme's value. The default theme's route is
    pink, `#c22050`, 5.4 pixels wide.

    A fed colour is the colour of the route's "start" and "finish" markers too. It
    overrides a theme's marker shade, such as the one `bold` or `sepia` sets in
    `nib.label_route_ink`. A fed width changes only the route.

2. Pass that `style` to every stage, where the script passed `Style.default()`:

    ```python
    basemap = fetch(gps_track, cache, features, elevation, style)
    plates = paint(basemap, style, cache.plates_dir(basemap.key))
    lettering = letter(plates, basemap, None, style)
    route_map = compose(plates, lettering, basemap, style)
    ```

    `Style` is frozen, so `with_route_ink` does not change the style you call it on. The
    stages need the new one it returns.

3. Run the script. If you had already painted the map in the old ink, the plates in the
    cache are still current. `paint` logs that it repainted nothing, and the run takes
    seconds. The first `letter` after a new colour strokes the nib plate again, which takes
    about 4.5 seconds, because the markers' ink changed. A new width alone does not:

    ```text
    INFO:pyntpot.maps.pipeline:plates in cache/plates/f0a137ce97afcb43 are current, nothing repainted
    INFO:__main__:wrote out/route-ink.png
    ```

    No base plate is painted from the route ink. `paint` reads the width only to decide how
    near two passes of a retraced route have to come to be drawn as one stroke, and `compose` draws the route over the plates.

## Result

![The east of the Ambleside map twice. On the left the route and the word start are the default pink. On the right they are deep violet, and the route is a little heavier. Everything else is the same.](../images/how-to/route-ink.webp)

*Painted by `examples/how_to_route_ink.py` (figure pair). Both cells are composed over the same plates.*

Without `--figure`, the script paints the whole map in the violet ink. It is `examples/route_map.py`
with only the route's ink changed. Run it with your track, a cache directory, an output directory and a
contact:

```bash
uv run python examples/how_to_route_ink.py route.gpx cache/ out/ https://example.org/your-project
```

Pick a colour that stands apart from the washes under it. Maroon and violet show up against
the greens and the blue water. A blue route would be lost among the rivers.

## Try the styles and the colours

The theme's `route_ink` table also sets how the route is drawn, by `drawn_as`: a plain
`solid` line, the default, or a `pen` stroke, tinted from a plate the pen painted. The pen's brush changes the line: a wet brush lays a heavy, even line,
and a dry one lays a thinner, paler line.

![Six small copies of the Ambleside map, each cropped to the loop, in two rows of three. The columns are the route in maroon, indigo and burnt sienna. The top row is a wet pen line, heavy and even. The bottom row is a dry pen line, thinner and paler, and it fades in places. Rows and columns are lettered.](../images/how-to/route-ink-grid.webp)

*Painted by `examples/how_to_route_ink.py`, `figure="grid"`, in `examples/themes/ambleside.yaml`. The rows are a wet pen (brush `MAJ1-e`) and a dry pen (brush `MAJ3-e`). The columns are the maroon `#7b2335`, indigo and burnt sienna, the last two from `PAINTERS_PIGMENTS`.*

A few `ribbon` fields crop each cell to the loop. The route uses the theme's `normal` blend.
A `multiply` route would darken over a river until every colour read as black. A `for` loop
paints the grid. The pen's brush is part of what `paint` draws, so the plates are painted
once for each brush, each in its own directory. The six cells are six `compose` calls over
them, and `with_route_ink` sets the colour:

<!-- from examples/how_to_route_ink.py -->
```python
    for _, brush in ROWS:
        row = _row_style(small, brush)
        plates = paint(basemap, row, key_dir / brush)
        cells.append(
            [
                compose(
                    plates,
                    unlettered,
                    basemap,
                    row.with_route_ink(colour=colour),
                    attribution=False,
                )
                for _, colour in COLOURS
            ]
        )
```

`drawn_as` is `pen` or `solid`; a theme with any other value does not load.

## When it goes wrong

- `ValueError: route colour 'red' is not a # and six hexadecimal digits`: `with_route_ink`
  takes `#rrggbb` only. It refuses colour names and the short `#abc` form. Upper-case
  digits are fine, and are stored in lower case.
- `ValueError: route width 0 px is not a finite number above zero`: The width must be above
  zero, and not infinite or `nan`. A `bool` is refused too.
- The route did not change colour: you passed the original `Style.default()` to a stage
  instead of the copy `with_route_ink` returned. Pass the copy to every stage.
- The width changed nothing you can see: the route ink's `drawn_as` is `pen`. It tints the
  painted pen plate, and that plate's stroke width is the `route` group's
  `route_pen_width_px`. The width you pass then only sets how near two passes of a
  retraced route have to come to be drawn as one stroke. The default theme's route is `solid`, so there the
  width is the line's width.
- The picture repainted everything: you changed something besides the ink, such as a group
  of your theme. Only a change to the route ink leaves the plates current.
