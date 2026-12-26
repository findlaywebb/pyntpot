# Map a planned route

Paint the map of a route you have planned and not yet walked, or of points that are not in
a GPX track at all. `Track.from_gpx` reads only recorded track points (`trkpt`), so a
planned route (`rtept`) reads as no track. Build the `Track` yourself from the points.

**Before you start:** you need the route's points as latitudes and longitudes, in order:
a GPX route exported from a planner, or a text file with one `latitude,longitude` pair on
each line. `pyntpot map` reads recorded tracks only, so this needs a script.

## Steps

1. Read the points into a `Track`. It takes the latitudes and the longitudes as two lists
    of the same length. For a GPX route, read the `rtept` elements with the standard
    library:

    <!-- from examples/how_to_planned_route.py -->
    ```python
    def planned_route(path: Path) -> Track:
        """Read a GPX file's route points, in file order, as a track."""
        points = [el for el in ET.parse(path).iter() if el.tag.rsplit("}", 1)[-1] == "rtept"]
        return Track(
            lat=[float(point.attrib["lat"]) for point in points],
            lng=[float(point.attrib["lon"]) for point in points],
        )
    ```

    For a text file of `latitude,longitude` lines, split each line:

    <!-- from examples/how_to_planned_route.py -->
    ```python
    def points_file(path: Path) -> Track:
        """Read a text file of `latitude,longitude` lines, blank lines skipped, as a track."""
        pairs = [line.split(",") for line in path.read_text().splitlines() if line.strip()]
        return Track(lat=[float(lat) for lat, _ in pairs], lng=[float(lng) for _, lng in pairs])
    ```

2. Pass that track to the stages, where the script passed the one `Track.from_gpx` read:

    <!-- from examples/how_to_planned_route.py -->
    ```python
        basemap = fetch(track, cache, features, elevation, style)
        plates = paint(basemap, style, cache.plates_dir(basemap.key))
        lettering = letter(plates, basemap, None, style)
        route_map = compose(plates, lettering, basemap, style)
    ```

3. Run the script. The first run fetches for the route's box, as for any new track.

## Result

Run `examples/how_to_planned_route.py` with your route, a cache directory, an output
directory and a contact. A file ending in `.gpx` is read as a GPX route, and any other
file as lines of points:

```bash
uv run python examples/how_to_planned_route.py plan.gpx cache/ out/ you@example.org
```

It logs how many points it read and writes `out/planned.png`. The map draws the route
through your points in order, with straight lines between them, so a route planned with
few points looks angular. Export the route with more points to follow the paths closely.

## When it goes wrong

- `ValidationError: ... a track needs at least two points`: the file gave fewer than two
  points. A GPX file with only waypoints (`wpt`) has no route. For a text file, check that
  each line is `latitude,longitude`.
- `ValidationError: ... lat and lng must have equal lengths`: you built the two lists from
  different sources. Build both from the same points.
- `ValueError: could not convert string to float`: a line of the text file is not two
  numbers. Remove any header line.
- The map shows open sea, or the fetch finds nothing: the latitudes and longitudes are
  swapped. In Britain the latitude is the number between 50 and 61.
- A stretch marked in seconds does not appear: a planned route has no times. Mark it in
  kilometres ([Mark a stretch of the route](mark-a-stretch-of-the-route.md)).
