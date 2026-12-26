# Letter your own landmarks

Choose the names on your map yourself: the bridge you crossed, the café you stopped at,
or a shop the map data has no name for. Give `pyntpot map` a landmarks file, or pass
`letter` an `Annotations` value, and the map letters your landmarks, even where its own
ranking would have picked something else.

**Before you start:** you need a track you can already map, with
[`pyntpot map`](map-from-the-command-line.md) or with a script that calls `fetch`, `paint`,
`letter` and `compose`, such as `examples/route_map.py` from the
[First map](../tutorials/first-map.md) tutorial.

## Steps

1. Write the landmarks down. A landmark is a name, lettered exactly as you write it, and the
    latitude and longitude of the thing. Take the point from OpenStreetMap: a node's own
    point, or the centre of a way. The example place maps keep theirs in
    [`examples/places.toml`](https://github.com/findlaywebb/pyntpot/blob/main/examples/places.toml),
    one table per place. This is Oxford's:

    ```toml
    [oxford]
    landmarks = [
        { name = "Radcliffe Camera", lat = 51.753461, lng = -1.254001 },
        { name = "Magdalen Bridge", lat = 51.750908, lng = -1.24568 },
        { name = "Christ Church", lat = 51.75016, lng = -1.255386 },
        { name = "The Bridge of Sighs", lat = 51.754478, lng = -1.253782 },
    ]
    ```

    ![A hand-painted map of central Oxford: washes for the city and the meadows, the rivers as blue strokes and a maroon route, with Radcliffe Camera, The Bridge of Sighs, Christ Church and Magdalen Bridge lettered and joined to their points by leader lines.](../images/places/oxford.webp)

    *Painted by `examples/place_card.py` with `examples/themes/oxford.yaml`. All four names are lettered because that theme sets `label_max` to 4.*

    Put the landmarks in priority order. The theme's `label_max` caps how many names the map
    letters, so the first ones win. The default is 3, so in the default theme this list
    letters at most three. The placer can also drop a name that has nowhere to sit without
    crossing the route.

2. From the command line, put the place's `landmarks` list in a file of its own, with no
    `[oxford]` heading above it, and name the file with `--landmarks`:

    ```toml
    landmarks = [
        { name = "Radcliffe Camera", lat = 51.753461, lng = -1.254001 },
        { name = "Magdalen Bridge", lat = 51.750908, lng = -1.24568 },
    ]
    ```

    ```bash
    pyntpot map route.gpx -o out/route.png --cache cache/ --contact https://example.org/your-project --landmarks landmarks.toml
    ```

    The file may also hold `notes`, a list of journal notes, each a `text` of at most 60
    characters with a `lat` and a `lng`. It holds nothing else. That is the last step from
    the command line. The remaining steps are for a script.

3. In a script, pass them to `letter` as an `Annotations` value, where the script passed
    `None`:

    ```python
    annotations = Annotations.model_validate({"landmarks": landmarks})
    lettering = letter(plates, basemap, annotations, style)
    ```

    `landmarks` is the list of tables from the file, read with `tomllib`. `Annotations`
    refuses a field it does not know, so a misspelt key stops the run at this line.
    `examples/place_card.py` does this, reading its place's table from `examples/places.toml`
    by the `place` option.

    `Annotations` checks each table as a `Landmark`, from `pyntpot.maps`.

4. Run the script. The plates are current in the cache, so nothing is repainted. Only the
    lettering and the composition run.

## A name the map data does not hold

A landmark does not need to be in OpenStreetMap under that name. The Y Fenni map letters
"Tŷ Melin", a bakery that the data holds only as a vacant shop at its street address. Its
entry is a name and a point like any other, with the point set by hand:

```toml
[y-fenni]
landmarks = [
    { name = "Tŷ Melin", lat = 51.8238632, lng = -3.0202249 },
    { name = "Castell y Fenni", lat = 51.819851, lng = -3.017884 },
    { name = "Angel Bakery", lat = 51.8213392, lng = -3.0171742 },
]
```

The map letters the name in the entry, accents included. A landmark with no coordinates is
looked up by name among the map's own candidates. Use that to ask for a landmark the map
already knows, without placing it yourself.

## Result

![The Y Fenni route map: a maroon route looping through the town's streets over orange and green washes, with six names lettered by hand and joined to their points by leader lines.](../images/places/y-fenni.webp)

*Painted by `examples/place_card.py` with `examples/themes/y-fenni.yaml`. The landmarks are
Tŷ Melin, Castell y Fenni, Angel Bakery, Bean & Bread, Rate of Rise and Shepherd's Ice
Cream, read from `examples/places.toml`. That theme sets `label_max` to 6, so all six are
lettered.*

Run it with your track, a cache directory, an output directory and a contact. Name the
place and the theme:

```bash
uv run python examples/place_card.py y-fenni/track.gpx y-fenni/ out/ you@example.org --theme examples/themes/y-fenni.yaml --place y-fenni --size 720
```

## When it goes wrong

- `ValidationError: ... Extra inputs are not permitted`: a landmark has a key
  `Annotations` does not have. The name and the point are `name`, `lat` and `lng`. The
  command line prints it as
  `pyntpot map: error: landmarks.toml: landmarks.0.nme: Extra inputs are not permitted`,
  where `landmarks.0` is the first landmark of the file.
- `pyntpot map: error: landmarks.toml: unknown key oxford; a landmarks file holds landmarks and notes`:
  the file still has a place's heading, such as `[oxford]`, or another key. Remove the
  heading, so that `landmarks` is at the top of the file.
- `pyntpot map: error: landmarks.toml is not TOML: ...`: the file does not parse. The
  message gives the line and the column.
- `pyntpot map: error: landmarks.toml: journal note '...' is off the card`: a note's point
  is outside the map. Check its latitude and longitude. A note that `has no seat on the
  paper` is on the map but has no room: shorten it, or paint the map larger with `--size`.
- A landmark is missing from the map: the map letters at most `label_max` names, and the
  placer drops a name that cannot be set without crossing the route or another name. Put
  the names you most want first, or raise `label_max` in your theme
  ([Write a theme](write-a-theme.md)).
- A name sits in the wrong place: the point is where the leader line ends. Check the
  latitude and longitude against the thing itself, and that you have not swapped them.
