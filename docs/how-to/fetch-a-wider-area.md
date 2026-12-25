# Fetch a wider area

Fetch the ground further out from your track, so that the map has data right up to the
edge of its card. The command line option is `--margin-m`, and a script gives its `Cache`
a `FetchMargins`.

**Before you start:** you need a track you can already map, with
[`pyntpot map`](map-from-the-command-line.md) or a script that calls `fetch`. A wider fetch
asks the public servers again, so it needs a network connection the first time.

## When you need it

The features and the elevation are fetched for the track's own box plus a margin, 1500 m by
default, and the land cover for the box plus 2600 m. The card is larger than the track's
box, and it reaches further past the box of a bigger track. When the card reaches further
than the margin does, the features and the elevation stop before the card's edge, with
nothing fetched for the last stretch.

`overhang_m` measures it: how far the card reaches past the track's own box on its widest
side.

<!-- from examples/how_to_wider_area.py -->
```python
def overhang_m(basemap: Basemap) -> float:
    """Return how far, in metres, the card reaches past the track's own box on its widest side."""
    card_west, card_south, card_east, card_north = basemap.card.box
    west, south, east, north = basemap.bounds
    return max(west - card_west, south - card_south, card_east - east, card_north - north)
```

For the Ambleside loop it is 1356 m, inside the default 1500 m. For the Yr Wyddfa loop it is
1957 m, which is why that fixture was recorded at 3000 m, and for the tour of Skye, a track
of 283 km, it is 16 871 m, which is why that one was recorded at 18 000 m.

## Steps

1. Choose a margin in metres a little above the overhang, since a theme with a wider ribbon
   or a larger card makes it larger. Each margin is from 0 to 20 000 m.

2. From the command line, add `--margin-m`:

   ```bash
   pyntpot map route.gpx -o out/route.png --cache cache/ --contact you@example.org --margin-m 3000
   ```

   The land cover is fetched over the larger of 2600 m and your margin, so a margin above
   2600 m widens it too.

3. In a script, give the `Cache` the margins. The land cover's margin may not be less than
   the features' margin:

   <!-- from examples/how_to_wider_area.py -->
   ```python
   def wider(cache_dir: Path, margin_m: float) -> Cache:
       """Return a cache in `cache_dir` that fetches `margin_m` metres round the track.

       The land cover is fetched at the larger of `margin_m` and its own 2600 m. Write the
       margin with a decimal point: `3000` and `3000.0` make different cache keys.
       """
       return Cache(cache_dir, FetchMargins(margin_m, max(margin_m, 2600.0)))
   ```

4. Wait for the fetch. The margin is part of the cache key, so a margin that differs from the
   one your cache was filled with fetches everything again, and the new payloads sit beside
   the old ones. The plates are painted again for the new key.

## Result

Run `examples/how_to_wider_area.py` with your track, a cache directory, an output directory
and a contact. `--margin-m` sets the margin, 3000 by default:

```bash
uv run python examples/how_to_wider_area.py route.gpx cache/ out/ you@example.org --margin-m 3000
```

It logs how far the card reaches and how far it fetched, and writes `out/wider.png`:

```text
INFO:__main__:the card reaches 1957 m past the track; fetched 3000 m
INFO:__main__:wrote out/wider.png
```

The card is the same size as before, because ground beyond it is clipped and never painted.
What changes is the data under its edges. The elevation grid keeps 80 samples a side, so over
a wider box they are spaced further apart.

A wider fetch makes larger payloads and a longer build:
[Time and memory](../reference/time-and-memory.md) lists Yr Wyddfa, fetched at 3000 m, and
Skye, at 18 000 m.

## When it goes wrong

- `pyntpot map: error: a provider could not answer: Overpass budget of 0 queries spent on
  this provider`, with `--offline`: the cache has no payloads for this margin. The cache key
  changes with the margin, so a cache filled at 1500 m has nothing for 3000 m. Run once
  online with the margin, then offline.
- In a script, the cache seems empty for a margin you copied from a command line: write the
  margin as `3000.0` and not `3000`. The two make different keys, and the command line's
  margin is the decimal one.
- `ValueError: margin 25000.0 m is outside 0 to 20000 m`: the margin is above the largest
  allowed.
