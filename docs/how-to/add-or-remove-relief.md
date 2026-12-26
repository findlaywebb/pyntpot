# Add relief or turn it off

Shade the hills on your map more heavily, or leave them flat. Three style fields have
"relief" in their names, and only two of them paint anything on the card. This guide says
which, so you change the right one.

**Before you start:** you need a track you can already map, with
[`pyntpot map`](map-from-the-command-line.md) or a script that calls `fetch`, `paint`,
`letter` and `compose`. A style change is a theme for the command line
([Write a theme](write-a-theme.md)) and a `Style` copy for a script.

## How the three fields relate

| Field | Default | What it does |
| --- | --- | --- |
| `cover.relief` | `true` | Whether the painted card has shaded relief under its washes. |
| `cover.relief_strength` | `1.0` | How dark that shading is. `0` is the same card as `relief: false`. |
| `basemap.hillshade_mode` | `off` | Which relief `vector_layers` carries: `contours`, `hachures`, `bands`, `raster` or `off`. |
| `basemap.contour_interval` | `50.0` | The metres between contour lines, when the mode is `contours`. |

`cover.relief` and `cover.relief_strength` shade the painted map. `basemap.hillshade_mode`
and `basemap.contour_interval` do not. They choose what the layers hold when you draw your
own map from them ([Draw your own map from vector layers](draw-your-own-map-from-vector-layers.md)),
and the painter never reads them. On the Ambleside card, painting with each of the five
modes gives the same pixels as painting with `off`, so none of them draws contour lines,
hachures or bands on the painted card.

## Steps

1. To turn the shading off on the painted map, set the strength to 0 in a theme. Save this
    as `flat.yaml`:

    ```yaml
    cover:
      relief_strength: 0
    ```

    `relief: false` paints the same card, so use whichever reads better. To shade more
    heavily, give a number above 1. [Write a theme](write-a-theme.md#strengthen-or-soften-the-relief)
    shows where the shading stops growing darker.

    ![Loughrigg Fell four times without its route. At strength 0 the brown wash is flat and pale. At 1 it is very slightly darker. At 2 and at 4 it grows darker still, and at 4 the slopes stand apart from the paler ground between them.](../images/how-to/relief-fell.webp)

    *Painted by `examples/map_comparisons.py` (figure relief). The default is 1, and it is faint: compare 0 with 4 to see what the shading does. The route and the names are left out.*

2. Pass the file to `--style`:

    ```bash
    pyntpot map route.gpx -o out/flat.png --cache cache/ --contact you@example.org --style flat.yaml
    ```

    The plates are painted again, and nothing is fetched again.

3. In a script, copy the style with a new `cover` group, as the card-size guide does for the
    `card` group:

    <!-- from examples/how_to_relief.py -->
    ```python
    def with_relief(style: Style, strength: float) -> Style:
        """Return the style with the shaded relief under the washes at `strength`; 0 paints none."""
        return style.model_copy(update={"cover": replace(style.cover, relief_strength=strength)})
    ```

4. To have contour lines to draw yourself, ask `vector_layers` for them. The mode makes the
    layer, and the interval spaces it:

    <!-- from examples/how_to_relief.py -->
    ```python
    def contours(
        route: Track, cache: Cache, key: str, style: Style, interval_m: float
    ) -> VectorLayers | None:
        """Return the track's vector layers with contour lines drawn every `interval_m` metres."""
        basemap = replace(style.basemap, hillshade_mode="contours", contour_interval=interval_m)
        return vector_layers(route, cache, key, style.model_copy(update={"basemap": basemap}))
    ```

    `layers.contours` then holds one `VectorLine` for each line, with its `level_m`, and
    `cls` says whether it is a `major` or a `minor` line. Each mode fills one layer and
    leaves the others empty: `contours` fills `contours`, `hachures` fills `hachures`,
    `bands` fills `hillshade_bands` and `raster` gives a `hillshade_image`. With `off` all
    four are empty.

    ![The country round the Ambleside loop as brown contour lines with the route in crimson, twice. On the left a few widely spaced lines. On the right many close lines, some of them heavier, that pack together on the steep ground.](../images/how-to/contours.webp)

    *Painted by `examples/map_comparisons.py` (figure contours). The script draws these lines itself from `layers.contours`, with the `major` ones heavier. A painted map never shows them.*

## Result

Run `examples/how_to_relief.py` with your track, a cache directory, an output directory and
a contact:

```bash
uv run python examples/how_to_relief.py route.gpx cache/ out/ you@example.org
```

It paints the map three times, with no shading, the default's own and twice it, and writes
`out/relief-0.png`, `out/relief-1.png` and `out/relief-2.png`. `relief-1.png` is the map as
`pyntpot map` paints it. For the Ambleside loop it then logs how many contour lines the
elevation grid gives at two intervals:

```text
INFO:__main__:28 contour lines every 100 m
INFO:__main__:90 contour lines every 25 m
```

At the default 50 m the same grid gives 47 lines, 6 of them major.

## When it goes wrong

- The map did not change although you set `hillshade_mode`: that is expected. Only the
  layers `vector_layers` returns change.
- `layers.contours` is empty: the mode is not `contours`. Another mode fills its own layer.
- Setting `hillshade_mode` made the plates paint again: the field is part of the style's
  fingerprint, so the plates are rebuilt, and come out the same.
- `vector_layers` returns `None`: neither the features nor the elevation payload is in the
  cache under that key. Fetch the track first.
- The shading is very dark: `relief_strength` is large. Past about 8 it stops growing
  darker.
