# Choose names from the candidates

See every landmark the map data holds beside your route, choose the ones you want, and
letter those. `candidate_export` lists the candidates, and `Annotations.landmarks` carries
your choice to `letter`.

**Before you start:** you need a script that calls `fetch`, `paint`, `letter` and
`compose`, such as `examples/route_map.py` from the [First map](../tutorials/first-map.md)
tutorial. To letter a place the map data does not hold, see
[Letter your own landmarks](letter-your-own-landmarks.md) instead.

## Steps

1. Call `candidate_export` after `fetch`. It reads the payloads `fetch` cached under the
    basemap's key and sends no request:

    <!-- from examples/how_to_choose_names.py -->
    ```python
        basemap = fetch(gps_track, cache, features, elevation, style)
        export = candidate_export(gps_track, cache, basemap.key)
    ```

2. Look at `export["candidates"]`. Each is a dictionary with a `name`, a `class` such as
    `summit`, `bridge` or `worship`, its `distance_m` from the route and its `lat` and
    `lng`. The script logs them. For the Ambleside loop the list starts:

    ```text
    INFO:__main__:Pelter Bridge (bridge), 4 m from the route
    INFO:__main__:Loughrigg Fell (summit), 193 m from the route
    INFO:__main__:St Mary's (worship), 36 m from the route
    INFO:__main__:Miller Bridge (bridge), 14 m from the route
    ```

3. Choose. Any rule of your own will do, or pick by hand from the log. This one takes the
    candidates of one class within a distance of the route, nearest first, and makes each a
    `Landmark` at the candidate's own point:

    <!-- from examples/how_to_choose_names.py -->
    ```python
    def nearest(export: dict[str, Any], wanted: str, within_m: float) -> tuple[Landmark, ...]:
        """Choose the export's candidates of one class within a distance of the route, nearest first."""
        chosen = [
            candidate
            for candidate in export["candidates"]
            if candidate["class"] == wanted and candidate["distance_m"] <= within_m
        ]
        chosen.sort(key=lambda candidate: candidate["distance_m"])
        return tuple(
            Landmark(name=candidate["name"], lat=candidate["lat"], lng=candidate["lng"])
            for candidate in chosen
        )
    ```

    Put the names you most want first. The order of `landmarks` is your order of
    preference.

4. Pass the choice to `letter` in an `Annotations` value, where the script passed `None`:

    <!-- from examples/how_to_choose_names.py -->
    ```python
        annotations = Annotations(landmarks=nearest(export, CLASS, WITHIN_M))
        plates = paint(basemap, style, cache.plates_dir(basemap.key))
        lettering = letter(plates, basemap, annotations, style)
    ```

## Result

Run `examples/how_to_choose_names.py` with your track, a cache directory, an output
directory and a contact:

```bash
uv run python examples/how_to_choose_names.py route.gpx cache/ out/ you@example.org
```

It writes `out/chosen.png`. With the script's rule, summits within 600 metres, the
Ambleside loop's choice is Todd Crag, Loughrigg Fell, Fox How and Lanty Scar, in that
order. The default theme letters at most three landmarks, so the first three are tried
and Lanty Scar is left out.

![The Ambleside loop twice. Above, the map's own landmarks: Pelter Bridge, Loughrigg Fell and St Mary's. Below, the chosen summits: Todd Crag, Loughrigg Fell and Fox How.](../images/how-to/names-chosen.webp)

*Painted by `examples/how_to_names_on_the_map.py` (figure chosen). The lower map has the script's choice and the upper one has no annotations. The settlements, the river and the road are the same on both.*

The map letters the settlement the route starts in without being asked, when one is mapped
within a kilometre of its first point.

The export holds more than landmarks. `export["route"]["settlements"]` lists the
settlements the route passes, and `export["climbs"]` the climbs of a track that carries
elevations, each with its `start_km` and `end_km`, ready for
[Mark a stretch of the route](mark-a-stretch-of-the-route.md).

## When it goes wrong

- `export["candidates"]` is empty: nothing is cached under that key. Call
  `candidate_export` after `fetch`, with `basemap.key`.
- A name you chose is missing from the map: the map letters at most `label_max` landmarks,
  and the placer drops a name that cannot be set without crossing the route or another
  name. Put it first, or raise `label_max` in your theme ([Write a theme](write-a-theme.md)).
- `export["climbs"]` is empty: the track has no elevations, so no climb can be found. A GPX
  track needs an `ele` on every point.
- `ValidationError: ... Extra inputs are not permitted`: you passed a whole candidate
  dictionary as a landmark. A `Landmark` takes `name`, `lat` and `lng`, so copy those
  three.
