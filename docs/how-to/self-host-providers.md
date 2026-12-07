# Self-host the providers

Point pyntpot at your own Overpass and OpenTopoData servers instead of the public ones:
for heavy use, a private network, or to stay clear of the public servers' limits.

This covers the two providers pyntpot ships, `OverpassFeatures` and `OpenTopoData`.
Writing a provider of your own works too: `fetch`, `Cache.key` and `Cache.ensure` each take
a features provider that satisfies `Features` and an elevation provider that satisfies
`Elevation`, both from `pyntpot.maps`, and any pair that does will serve; this page covers
only the two that ship.

**Before you start:** you need an Overpass server whose data covers your track, and an
OpenTopoData server with a dataset loaded (the default is `srtm30m`). Their own
documentation covers setting them up.

## Steps

1. Build the two providers with your servers' addresses. Overpass takes the full URL of its
   interpreter, in a tuple because it tries them in order. OpenTopoData takes the base URL
   up to the version, without the dataset, and then the dataset's name:

   ```python
   contact = "https://example.org/your-project"
   features = OverpassFeatures(
       contact,
       ("http://localhost:12345/api/interpreter",),
       budget=10_000,
   )
   elevation = OpenTopoData(
       contact,
       "http://localhost:5000/v1",
       "srtm30m",
       budget=10_000,
       sleep=lambda seconds: None,
   )
   ```

   The contact is still required. It goes in the `User-Agent` of each request, so your own
   server's logs show who asked. The `budget` is the most queries or calls one provider
   instance sends. The defaults, 100 and 1000, match the public servers' limits and are too
   low for a busy day on your own server. `sleep` is what OpenTopoData calls to pause 1.1
   seconds after each call, a pause the public server asks for. A function that does
   nothing, as here, removes the pause and takes about 70 seconds off a map.

   The credit lettered on the map follows the dataset's name: `srtm30m` and `srtm90m` are
   credited to NASA SRTM, and any other dataset under its own name. When your server holds
   other data, say whose it is with `with_credit`, which returns the provider owed the
   credit you give. For EU-DEM, for example:

   ```python
   elevation = OpenTopoData(contact, "http://localhost:5000/v1", "eudem25m").with_credit(
       Credit(
           text="Elevation: EU-DEM, produced with funding by the European Union",
           url="https://www.opentopodata.org/datasets/eudem/",
           short="elevation: EU-DEM (Copernicus)",
       )
   )
   ```

   `text` is the full attribution, `url` is where the source or its licence is published,
   and `short` is the line lettered on the map. Take the wording from your dataset's
   licence: pyntpot does not check it.

2. Use the providers where the script used the public ones. `examples/route_map.py`'s `main`
   takes them as arguments. In your own script they go to `fetch` and to `Cache.key`:

   ```python
   route = Track.from_gpx(Path("route.gpx"))
   cache = Cache(Path("cache"))
   style = Style.default()
   basemap = fetch(route, cache, features, elevation, style)
   plates = paint(basemap, style, cache.plates_dir(cache.key(route, features, elevation)))
   lettering = letter(plates, basemap, None, style)
   card = compose(plates, lettering, basemap, style)
   Path("out").mkdir(exist_ok=True)
   card.save("out/self-hosted.png")
   ```

   The imports are `Cache`, `Credit` (if you give one), `OpenTopoData`, `OverpassFeatures`,
   `Style`, `Track`, `compose`, `fetch`, `letter` and `paint` from `pyntpot.maps`, and `Path`
   from `pathlib`.

3. To send the requests through authentication, a proxy or your own certificate authority,
   build an `httpx.Client` set up that way and pass it as `client=` to either provider.
   Every request goes through it. You own the client and close it yourself.

4. Run the script. One map sends two queries to Overpass and 64 calls to OpenTopoData. The
   elevation grid is 80 by 80 points, at 100 points a call.

## Result

The map is painted from your servers' data. The cache directory holds the same three
payload files as a public run. The credit on the map is the same too, unless you gave
another dataset or called `with_credit`.

The cache key has two consequences. It is made from the track's box and the providers'
ids. An id is `overpass` or `opentopodata-<dataset>`, never an address. So your server reuses a
payload cached from the public server, and the other way round. To fetch again from your own
server, delete the payload files or call `Cache.ensure(..., force=True)`. A different dataset
has a different id, so it gets its own key.

## When it goes wrong

- `FetchError: a provider could not answer: every Overpass endpoint refused the query`: the
  log line above it, `overpass <url> refused the query: ...`, gives the reason httpx
  reports. `[Errno 111] Connection refused` means nothing is listening. A status such as
  `Client error '404 Not Found'` means a wrong path. The URL must be the interpreter's,
  ending in `/api/interpreter` on a standard install.
- `FetchError: a provider could not answer: opentopodata-srtm30m request failed: ...`: the
  reason follows. A `404` is usually the dataset's name, which must be the one your server
  loads, or a base URL that already ends in the dataset.
- `FetchError: a provider could not answer: opentopodata-srtm30m said 'INVALID_REQUEST'`:
  the server answered but refused the request. pyntpot asks for 100 locations a call, so a
  server set to allow fewer refuses it. Raise its limit to 100 or more.
- `FetchError: a provider could not answer: opentopodata-srtm30m answered something unreadable`:
  the reply was not the JSON an OpenTopoData server sends. A proxy that answers with a
  login page causes this.
- `FetchError: a provider could not answer: Overpass budget of 100 queries spent on this
  provider`, or `opentopodata-srtm30m would pass its budget of 1000 calls`: the instance
  has spent its budget. Pass a larger `budget=`. The count is per instance, so a new
  instance starts at zero again.
- `ValueError: Overpass needs at least one endpoint`: the endpoints tuple is empty. A
  single address needs its trailing comma, `("http://...",)`. Without it you have a string.
- The map has no relief, or the land is flat: OpenTopoData's reply had no elevation for
  those points, and pyntpot reads that as `0.0`, sea level. Check that your dataset covers
  the track.
- The map says "elevation: NASA SRTM" over other data: your server holds it under the
  name `srtm30m` or `srtm90m`, and pyntpot credits those two names to NASA SRTM. Give the
  right credit with `with_credit`, as in step 1. See
  [Credit the map data](credit-the-map-data.md).
- The map says "elevation: " and a dataset's name, such as "elevation: eudem25m": pyntpot
  has no wording for that dataset and `with_credit` was not called. Call it, as in step 1.
