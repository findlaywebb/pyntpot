# Write a provider of your own

Feed the map from somewhere other than the public servers: files you saved, a database, a
server with another interface. You write two small classes, one for the map features and
one for the elevation, and hand them to `fetch` where the shipped providers went.

This guide builds the pair in `examples/how_to_own_provider.py`, which reads three saved
files and never touches the network. To point the shipped providers at another server
instead, see [Self-host the providers](self-host-providers.md).

**Before you start:** you need a GPX track and data that covers it. A features provider
returns a `FeaturePayload`: records of nodes, ways and relations tagged with
OpenStreetMap's keys and values. This guide reads them from saved files; step 2 builds
them by hand from any other source. The quickest source of all three files is the cache
directory of a map you have already painted
([Work offline and reuse the cache](work-offline-and-reuse-the-cache.md)).

## Steps

1. Write the features provider. It has an `id`, a `credit` and two methods, `features` and
    `landcover`, each taking the box the map wants and returning a `FeaturePayload`.
    There is nothing to inherit from: any class with those four members will do.

    <!-- from examples/how_to_own_provider.py -->
    ```python
    class SavedFeatures:
        """A features provider that reads two saved features files.

        Attributes:
            id: The source's name in the fetch cache key, from `file_id`.
            credit: The attribution the files' data is owed.
        """

        def __init__(self, features: Path, landcover: Path, credit: Credit = OSM_CREDIT) -> None:
            """Name the two files and take the id from what they hold now.

            Args:
                features: The saved answer to a feature query: an Overpass reply, or a
                    features file from a fetch cache.
                landcover: The saved answer to a land cover query, in the same format.
                credit: The attribution the data is owed.

            Raises:
                ProviderError: When either file cannot be read.
            """
            self._features = features
            self._landcover = landcover
            self.id = file_id("saved-features", features, landcover)
            self.credit = credit

        def features(self, box: BoundingBox) -> FeaturePayload:
            """Return the feature file's payload, whatever the box.

            Raises:
                ProviderError: When the file is not a features payload.
            """
            del box
            return saved_payload(self._features)

        def landcover(self, box: BoundingBox) -> FeaturePayload:
            """Return the land cover file's payload, whatever the box.

            Raises:
                ProviderError: When the file is not a features payload.
            """
            del box
            return saved_payload(self._landcover)
    ```

    The box is south, west, north and east in degrees. `landcover` is asked for a wider box
    than `features`. A provider that queries something passes the box on; this one answers
    with its whole file, so the files must cover the track.

2. Build the payload. `FeaturePayload.from_json` reads a saved Overpass reply, or a
    features file from a fetch cache, as it is:

    <!-- from examples/how_to_own_provider.py -->
    ```python
        try:
            return FeaturePayload.from_json(path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise ProviderError(f"{path} is not a features payload: {exc!r}") from exc
    ```

    Data in any other format needs no Overpass JSON: build the records yourself. A
    `FeatureWay` is a line or a ring of `(lat, lon)` points, a `FeatureNode` a point, and
    a `FeatureRelation` an area of several rings, each a `FeatureMember` whose `role` is
    `inner` for a hole:

    ```python
    from pyntpot.maps import FeatureNode, FeaturePayload, FeatureWay

    payload = FeaturePayload(
        elements=(
            FeatureWay(
                id=1,
                points=((54.4319, -2.9640), (54.4335, -2.9632)),
                tags={"highway": "primary", "ref": "A591"},
            ),
            FeatureNode(id=2, lat=54.4320, lon=-2.9631, tags={"place": "town", "name": "Ambleside"}),
        )
    )
    ```

    The tags are OpenStreetMap's, because the map decides what a thing is from them:
    `highway`, `waterway`, `natural`, `landuse`, `place`, `name` and `ref`. The map keeps
    the order of the elements, and reads an `id` only to tell two unnamed roads or streams
    apart, so give each way its own.

3. Choose an `id` that changes when the data does. The id goes into the fetch cache key,
    and a payload already cached under a key is never fetched again. An id that stays the
    same while the data changes leaves the old map in the cache. Here the id is made from
    the bytes of the files:

    <!-- from examples/how_to_own_provider.py -->
    ```python
        digest = hashlib.sha256()
        for path in files:
            try:
                digest.update(path.read_bytes())
            except OSError as exc:
                raise ProviderError(f"{path} cannot be read: {exc}") from exc
        return f"{prefix}-{digest.hexdigest()[:12]}"
    ```

    For a server, name the service and the dataset or its version, as the shipped
    `opentopodata-srtm30m` does. Keep addresses, contacts and secrets out of it: the id is
    written into file names.

4. Give each provider the `credit` its data is owed. A `Credit` holds the full `text`, a
    link in `url` and the `short` line drawn on the map:

    <!-- from examples/how_to_own_provider.py -->
    ```python
    OSM_CREDIT = Credit(
        text="© OpenStreetMap contributors",
        url="https://www.openstreetmap.org/copyright",
        short="© OpenStreetMap contributors (openstreetmap.org/copyright)",
    )
    ```

    The credit follows the data, not the class that serves it: OpenStreetMap data read from
    your own file is still owed OpenStreetMap's credit.
    [Credit the map data](credit-the-map-data.md) says what each source asks for.

5. Write the elevation provider. It has an `id`, a `credit` and one method, `grid`, which
    takes the box and a number of samples a side and returns an `ElevationGrid`. When it
    cannot answer it raises `ProviderError`:

    <!-- from examples/how_to_own_provider.py -->
    ```python
            del n
            try:
                saved = ElevationGrid.from_json(self._grid.read_text(encoding="utf-8"))
            except (OSError, KeyError, TypeError, ValueError) as exc:
                raise ProviderError(f"{self._grid} is not an elevation grid: {exc!r}") from exc
            covered = (
                saved.box.south <= box.south + EDGE_SLACK_DEG
                and saved.box.west <= box.west + EDGE_SLACK_DEG
                and saved.box.north >= box.north - EDGE_SLACK_DEG
                and saved.box.east >= box.east - EDGE_SLACK_DEG
            )
            if not covered:
                raise ProviderError(f"{self._grid} covers {tuple(saved.box)}, not {tuple(box)}")
            return saved
    ```

    `ElevationGrid.from_json` reads the format the cache writes its elevation file in. To
    build a grid from your own numbers, make an `ElevationGrid` directly: `n` samples a
    side, the box, the `n` latitudes from the south, the `n` longitudes from the west, and
    the `n * n` elevations in metres, row by row from the south.

6. Hand the pair to `fetch`. Everything after it is the same as with the shipped providers:

    <!-- from examples/how_to_own_provider.py -->
    ```python
        gps_track = Track.from_gpx(track)
        cache = Cache(cache_dir)
        style = Style.default()
        basemap = fetch(gps_track, cache, features, elevation, style)
        plates = paint(basemap, style, cache.plates_dir(basemap.key))
        lettering = letter(plates, basemap, None, style)
        route_map = compose(plates, lettering, basemap, style)
    ```

7. Run it with your track, the three files, a cache directory and an output directory:

    ```bash
    uv run python examples/how_to_own_provider.py route.gpx features.json landcover.json elevation.json cache/ out/
    ```

## Result

`out/own-provider.png` is the map, painted from your files, with your credits at the
bottom right. The cache directory holds the three payloads under a key made from your two
ids, so a second run calls neither provider. Change a file and its id changes, the key
with it, and the next run fetches and paints afresh.

The same pair works wherever a provider is taken: `fetch`, `Cache.key` and `Cache.ensure`.

## When it goes wrong

- `FetchError: a provider could not answer: ...`: one of your providers raised
  `ProviderError`, and the rest of the line is its message. `fetch` turns only
  `ProviderError` and `ProviderBudgetExceededError` into `FetchError`; any other exception
  from your provider reaches you as it was raised.
- The map is one pale wash with only the route on it: the payload holds no ground under
  the track, or its ways carry no points. A saved Overpass reply needs its geometry, which
  Overpass writes with `out geom`; a record built by hand needs tags the map knows.
- The map did not change after you changed the data: the id did not change, so the cache
  answered. Make the id follow the data, or call `Cache.ensure` with `force=True`.
- A type checker refuses your class where a provider is wanted: a member is missing or has
  another signature. The protocols are checked statically and never at run time, so a
  wrong class otherwise fails only when `fetch` calls it.

## See also

- [`Features`](../reference/maps.md#pyntpot.maps.Features),
  [`Elevation`](../reference/maps.md#pyntpot.maps.Elevation),
  [`FeaturePayload`](../reference/maps.md#pyntpot.maps.FeaturePayload) and
  [`ElevationGrid`](../reference/maps.md#pyntpot.maps.ElevationGrid): what each member
  promises.
- [Cache layout](../reference/cache-layout.md): the payload files and how the key is made.
