# Handle a failed fetch in a script

Make a script of your own cope when the public servers do not answer: catch the error
`fetch` raises, tell a spent budget from a server failure, and stop cleanly so that the
next run picks up where this one left off.

**Before you start:** you need a script that calls `fetch`, such as
`examples/route_map.py` from the [First map](../tutorials/first-map.md) tutorial. For the
same errors as `pyntpot map` prints them, see
[Map from the command line](map-from-the-command-line.md#when-it-goes-wrong).

## Steps

1. Wrap the call to `fetch` in a `try` and catch `FetchError`, from `pyntpot.maps`.
    `fetch` raises it whenever a provider could not answer.

2. Read the error's cause to see which kind of failure it was. A
    `ProviderBudgetExceededError` means the provider refused the call because it would pass
    its usage budget, before any request was sent. Any other cause means the servers failed
    or sent a reply that could not be used:

    <!-- from examples/how_to_fetch_failures.py -->
    ```python
    def fetch_or_explain(
        track: Track, cache: Cache, features: Features, elevation: Elevation, style: Style
    ) -> Basemap | None:
        """Fetch a track's basemap, or log why the fetch failed and return `None`."""
        try:
            return fetch(track, cache, features, elevation, style)
        except FetchError as error:
            if isinstance(error.__cause__, ProviderBudgetExceededError):
                log.warning("out of budget, nothing was sent: %s", error.__cause__)
                log.warning("run again with a new provider, or tomorrow")
            else:
                log.warning("the fetch failed: %s", error)
                log.warning("run again later; what was fetched is kept in %s", cache.directory)
            return None
    ```

3. Stop when there is no basemap, and paint when there is one:

    <!-- from examples/how_to_fetch_failures.py -->
    ```python
        basemap = fetch_or_explain(gps_track, cache, features, elevation, style)
        if basemap is None:
            return None
        plates = paint(basemap, style, cache.plates_dir(basemap.key))
    ```

4. Give the script an exit status another program can read. The example exits with 1
    when `main` returned no path.

5. Run it again after a failure, with the same cache directory. Each payload is written
    to the cache as soon as it arrives, so the rerun asks only for what is missing.

## Result

Run `examples/how_to_fetch_failures.py` with your track, a cache directory, an output
directory and a contact:

```bash
uv run python examples/how_to_fetch_failures.py route.gpx cache/ out/ you@example.org
```

When the fetch succeeds it writes `out/map.png` and exits with status 0. When a provider
is out of budget it writes nothing, exits with status 1 and logs:

```text
WARNING:__main__:out of budget, nothing was sent: Overpass budget of 0 queries spent on this provider
WARNING:__main__:run again with a new provider, or tomorrow
```

A budget belongs to one provider object, so a long-running program that makes many maps
should make its providers once and pass the same ones to every `fetch`.
[Work offline and reuse the cache](work-offline-and-reuse-the-cache.md) uses a budget of 0
on purpose, to prove a run sends nothing.

## When it goes wrong

- The script still stops with a traceback ending in `ProviderError`: you called a provider
  yourself, outside `fetch`. `fetch` wraps a provider's error in `FetchError`; a direct
  call such as `features.features(box)` raises the provider's own. Catch `ProviderError`,
  from `pyntpot.maps`, there.
- `FetchError: no cached features for key ...`: the cause is `None`, so the script takes
  the second branch. A payload was removed from the cache while the run was in progress.
  Run it again.
- The rerun fetches everything again: it used another cache directory, another track or
  another provider, so its cache key differs. Keep all three the same.
- `ValueError: Overpass needs a contact string, such as an email address`: this is raised
  when the provider is made, before `fetch`, and is not a fetch failure. Give a contact.
