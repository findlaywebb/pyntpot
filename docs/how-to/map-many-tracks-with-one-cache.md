# Map many tracks with one cache

Paint a map for each of a folder of GPX files, and keep everything they fetch and paint in
one cache directory. Run it again later and nothing is fetched or painted twice.

**Before you start:** map one track first, with
[`pyntpot map`](map-from-the-command-line.md), so you know it works.

## Steps

1. Give every track a GPX file with its own name. A map is named for its file.

2. From the command line, run `pyntpot map` once for each file, with the same `--cache`.
    A shell loop does it:

    ```bash
    for f in tracks/*.gpx; do
      pyntpot map "$f" -o "out/$(basename "$f" .gpx).png" --cache cache/ --contact you@example.org
    done
    ```

    Each track is saved in the cache under a key of its own, made from its box, the margin and
    the two providers' ids, so the tracks do not disturb each other. For two tracks, the cache
    holds this:

    ```text
    cache/
    ├── elevation-31d229011257f9fa.json
    ├── elevation-f0a137ce97afcb43.json
    ├── landcover-31d229011257f9fa.json
    ├── landcover-f0a137ce97afcb43.json
    ├── overpass-31d229011257f9fa.json
    ├── overpass-f0a137ce97afcb43.json
    └── plates/
        ├── 31d229011257f9fa/
        └── f0a137ce97afcb43/
    ```

3. In a script, make one `Cache` and one pair of providers, and loop. The providers are made
    once so that their pauses and their budgets hold across the whole run:

    <!-- from examples/how_to_many_tracks.py -->
    ```python
        cache = Cache(cache_dir)
        style = style or Style.default()
        out_dir.mkdir(parents=True, exist_ok=True)
        written: list[Path] = []
        for gpx in tracks:
            route = Track.from_gpx(gpx)
            basemap = fetch(route, cache, features, elevation, style)
            log.info("%s is cached under %s", gpx.name, basemap.key)
            plates = paint(basemap, style, cache.plates_dir(basemap.key))
            card = compose(plates, letter(plates, basemap, None, style), basemap, style)
            path = out_dir / f"{gpx.stem}.png"
            card.save(path)
            written.append(path)
            log.info("wrote %s", path)
        return written
    ```

4. Run it a second time. Every payload and every plate is in the cache, so nothing is
    fetched and nothing is painted again. Each track's map is composed in a few seconds.

## Result

Run `examples/how_to_many_tracks.py` with a cache directory, an output directory, a contact
and your tracks:

```bash
uv run python examples/how_to_many_tracks.py cache/ out/ you@example.org ambleside.gpx y-fenni.gpx
```

It writes `out/ambleside.png` and `out/y-fenni.png`, and logs the key each track is cached
under:

```text
INFO:__main__:ambleside.gpx is cached under f0a137ce97afcb43
INFO:__main__:wrote out/ambleside.png
INFO:__main__:y-fenni.gpx is cached under 31d229011257f9fa
INFO:__main__:wrote out/y-fenni.png
```

## What a long list costs

A new track costs two Overpass queries and, for its 80 by 80 grid of elevations at 100 points
a call, 64 OpenTopoData calls, which the provider spaces 1.1 seconds apart: a little over a
minute. A provider counts its own calls. The defaults are 100 queries for `OverpassFeatures`
and 1000 calls for `OpenTopoData`, which is about 15 new tracks on one `OpenTopoData`. The
sixteenth stops the run with a `FetchError` that says the budget is spent. Tracks already in the cache cost
nothing, so run again and the loop picks up where it stopped. The budgets are a guard you can
raise, and the public server's own limits are the ones that matter: a new provider does not
make the server any more generous.

Two tracks share payloads only when their boxes match to about a tenth of a metre, so for
tracks that merely overlap, each fetches its own.

## When it goes wrong

- One map overwrote another: two tracks have the same file name. Give them different names.
- The run stopped on one track and the rest were not mapped: a fetch failed. What was fetched
  is kept, so run it again ([Handle a failed fetch](handle-a-failed-fetch.md)).
- Two runs at once are painting into one cache: the cache takes no lock. Run one at a time.
- The run is slow although the cache is full: the tracks differ in their margin or their
  providers from the run that filled it, so each has a new key.
  [Work offline and reuse the cache](work-offline-and-reuse-the-cache.md) explains the key.
