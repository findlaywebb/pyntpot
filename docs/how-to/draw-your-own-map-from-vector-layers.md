# Draw your own map from vector layers

Draw the map with your own code: your own colours, your own line widths, an SVG you can
edit in a vector editor. `vector_layers` hands you the basemap's woods, lakes, rivers,
roads and contours as SVG path data, and paints nothing.

**Before you start:** the track must be fetched, so that its payloads are in the cache. Run
it once with [`pyntpot map`](map-from-the-command-line.md) or a script that calls `fetch`.
The command line cannot draw vector layers; you need a script.

## Steps

1. Ask for the layers. `vector_layers` takes the track, the cache, the cache's key and a
    style, reads the payloads the fetch left, and returns `VectorLayers`. The style's
    `basemap` group says what is drawn. To have contour lines, set the mode and the interval:

    <!-- from examples/how_to_vector_layers.py -->
    ```python
    def contour_style(style: Style, interval_m: float) -> Style:
        """Return the style with contour lines asked for, one every `interval_m` metres."""
        basemap = replace(style.basemap, hillshade_mode="contours", contour_interval=interval_m)
        return style.model_copy(update={"basemap": basemap})
    ```

    Why these two fields, and not the relief of the painted map, is in
    [Add relief or turn it off](add-or-remove-relief.md).

2. Read the layers from the cache. It returns `None` when neither the features nor the
    elevation payload is there:

    <!-- from examples/how_to_vector_layers.py -->
    ```python
        layers = vector_layers(route, cache, basemap.key, style)
        if layers is None:
            raise LookupError(f"nothing is cached under {basemap.key}")
    ```

3. Know what you were given. Every path is SVG path data in card metres, to a tenth of a
    metre: x runs east and y runs north, and the south-west corner of the track's box is
    0, 0. The layers are:

    | Layer | Holds |
    | --- | --- |
    | `sea`, `mapped_sea`, `park`, `wood`, `lakes` | a `VectorArea`: a `path` and the `inner` rings a wash dries back to |
    | `rivers`, `coastline`, `roads` | `VectorLine` values: a `path`, a `cls` and a `name`. A road's `cls` is `major` or `minor` and a watercourse's is `river` or `stream` |
    | `contours`, `hachures`, `hillshade_bands`, `hillshade_image` | the relief, filled as the mode says |
    | `landmarks`, `points_of_interest` | read-only mappings with a name `n`, a class `cls` and a point `x`, `y` |
    | `clip`, `bounds` | the box the map is drawn in and the track's own box, as west, south, east, north |

    `clip` reaches 900 m beyond the track's own box. Every layer stops at it but
    `contours`, `hillshade_bands` and `hillshade_image`, which cover all the ground whose
    elevation was fetched, 1500 m beyond the track's box by default.

4. Lay the paths in an SVG. SVG's y runs down the page, so flip it once, on a group, and set
    the view box from `clip`. `basemap.track` holds the track's points in the same frame, so
    the route is a polyline with no conversion. Give the SVG a height as well as a width, in the
    view box's own proportions, so that the contours are cut off at the edge of `clip`:

    <!-- from examples/how_to_vector_layers.py -->
    ```python
    def svg_map(layers: VectorLayers, route: tuple[tuple[float, float], ...]) -> str:
        """Return an SVG of the layers and the route, 1000 units wide, with north at the top."""
        west, south, east, north = layers.clip
        unit = (east - west) / 1000
        parts = [_area(name, getattr(layers, name), fill) for name, fill in AREAS]
        for tag, lines, ink, width in (
            ("contour", layers.contours, CONTOUR_INK, 0.5),
            ("river", layers.rivers, RIVER_INK, 2.0),
            ("road", layers.roads, ROAD_INK, 2.0),
        ):
            parts += [
                f'<path class="{tag}" d="{line.path}" fill="none" stroke="{ink}" '
                f'stroke-width="{width * unit:.1f}"/>'
                for line in lines
            ]
        points = " ".join(f"{x:.1f},{y:.1f}" for x, y in route)
        parts.append(
            f'<polyline id="route" points="{points}" fill="none" stroke="{ROUTE_INK}" '
            f'stroke-width="{4 * unit:.1f}" stroke-linejoin="round"/>'
        )
        return (
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{west:.1f} {-north:.1f} '
            f'{east - west:.1f} {north - south:.1f}" width="1000" height="{(north - south) / unit:.0f}">'
            f'<g transform="scale(1,-1)">{"".join(parts)}</g></svg>'
        )
    ```

    Widths are in card metres, so they are written as a share of the map's width. The
    areas go down first, the lines over them and the route last, which is the order you
    want them to cover each other in.

## Result

Run `examples/how_to_vector_layers.py` with your track, a cache directory, an output
directory and a contact:

```bash
uv run python examples/how_to_vector_layers.py route.gpx cache/ out/ you@example.org
```

For the Ambleside loop it logs what it drew and writes `out/own_map.svg`:

```text
INFO:__main__:114 roads, 43 rivers, 47 contours
INFO:__main__:wrote out/own_map.svg
```

Open the file in a browser or a vector editor. It shows pale green woods, blue lakes and
rivers, brown roads, thin tan contour lines and the route in crimson, north at the top. It
is plain geometry: no wash, no paper, no lettering. Colours, widths and what to leave out are
yours.

## When it goes wrong

- The map is upside down: the y flip is missing. Card metres run north, and SVG runs down.
- The route sits somewhere else on the map: `vector_layers` was given an `origin`, which
  moves the track's first point there. Pass none, as the script does, and the layers and
  `basemap.track` share one frame.
- `layers.contours` is empty: the style's `hillshade_mode` is not `contours`.
- The layers carry OpenStreetMap data, and an SVG made from them owes the same credit as a
  painted map ([Credit the map data](credit-the-map-data.md)).
