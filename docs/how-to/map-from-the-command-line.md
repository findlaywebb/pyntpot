# Map from the command line

Turn a GPX file of a walk, ride or run into a painted PNG map with one command,
`pyntpot map`. No Python needed. The commands that paint without a track are in
[Paint a word, a drawing or a sheet of colours](paint-from-the-command-line.md).

**Before you start:** install pyntpot, and have a GPX file with at least two track points
(`trkpt` elements). The first run needs a network connection; later runs do not.

## Steps

1. Run the command with your track, an output file, a cache directory and a contact:

    ```bash
    pyntpot map route.gpx -o out/route.png --cache cache/ --contact https://example.org/your-project
    ```

    `--contact` lets the operators of the public Overpass and OpenTopoData servers reach you
    if your requests cause them trouble. Give a web address for your project, or an email
    address. pyntpot sends it in each request's `User-Agent` and keeps it nowhere else. From
    a checkout of the repository, write `uv run pyntpot` for `pyntpot`.

2. Wait for the first run. It asks Overpass for the map features and the land cover, asks
    OpenTopoData for a grid of elevations, and paints the plates. That takes a minute or
    two, mostly pauses that the public servers ask for. The log goes to standard error:

    ```text
    cached overpass-edf326cc49d5cc52.json, 2374957 bytes
    cached landcover-edf326cc49d5cc52.json, 2572484 bytes
    elevation 100/6400
    elevation 200/6400
    ...
    cached elevation-edf326cc49d5cc52.json, 41901 bytes
    wrote out/route.png
    ```

    The 16 characters in the file names are the cache key for your route's box. The byte
    counts differ for every route. These are the sizes of the Oxford track's payloads as
    the repository stores them, trimmed to what pyntpot reads, so a fresh fetch of the same
    route reports larger ones.

3. Open `out/route.png`. It is the route map: washes for the land, pen lines for roads
    and water, names lettered by hand, your route in pink and the data credit at the bottom
    right.

    ![The Oxford route map: a pink route over washes of green and stone, with the rivers, roads and names lettered by hand.](../images/how-to/command-line.webp)

    *Painted by `examples/route_map.py`, which makes the same map as the command.*

4. Run the same command again. The cache holds the payloads and the painted plates, so
    nothing is fetched or repainted. The map is composed in a few seconds:

    ```text
    plates in cache/plates/edf326cc49d5cc52 are current, nothing repainted
    wrote out/route.png
    ```

## Options

Add any of these to the command. [The command line reference](../reference/cli.md)
describes each, and `pyntpot map --help` lists them with their defaults.

- `--style sepia` paints in a packaged theme, and `--style my-theme.yaml` in your own
  ([Write a theme](write-a-theme.md)). `pyntpot theme list` prints the packaged names.
- `--size 1200` sets the card's display width in pixels. The PNG is twice that wide.
- `--route-colour '#6a2c91'` and `--route-width 6.5` change the route's ink
  ([Change the route ink](change-the-route-ink.md)).
- `--landmarks landmarks.toml` letters the names you choose
  ([Letter your own landmarks](letter-your-own-landmarks.md)).
- `--place Clappersgate` letters a settlement the map left out, and `--road A593` a road in
  place of the ones it picks ([Letter a settlement or choose the roads](letter-places-and-roads.md)).
- `--offline` sends no request, and fails if the cache lacks a payload
  ([Work offline and reuse the cache](work-offline-and-reuse-the-cache.md)).
- `--no-attribution` leaves the credit off the map. Read
  [Credit the map data](credit-the-map-data.md) first, because the duty to credit is then
  yours.

## When it goes wrong

Find the line that matches your error. An error you can put right is one line that
starts `pyntpot map: error: `, and the command exits with status 1 or 2.

- `pyntpot map: error: the following arguments are required: track, -o/--output, --cache, --contact`: You left out a required argument. The track, `-o`, `--cache` and `--contact` are all needed. `pyntpot map --help` lists them, and [the command line reference](../reference/cli.md) describes each.
- `pyntpot: error: the following arguments are required: command`: You ran `pyntpot` alone. Add a command: `map`, for a map. `pyntpot --help` lists the others.
- `pyntpot map: error: route.gpx: No such file or directory`: The track path is wrong for the directory you ran the command in. Paths are relative to where you run it.
- `pyntpot map: error: route.gpx is not a GPX file: syntax error: line 1, column 0`: The file is not GPX, or not XML at all. Open it in a text editor. A GPX file starts with `<?xml` or `<gpx`.
- `pyntpot map: error: route.gpx: a track needs at least two points`: The file has fewer than two `trkpt` elements. pyntpot reads track points only, so a planned route (`rte`) or waypoints (`wpt`) count as no track. Export the recorded track instead.
- `pyntpot map: error: route.gpx: GPX time '2026-10-24T09:30:00' has no time zone`: A point's `time` has no zone. GPX times end in `Z` or an offset such as `+01:00`. Add one, or remove the `time` elements.
- `pyntpot map: error: a provider could not answer: every Overpass endpoint refused the query`: Overpass was busy or unreachable. The log above the error says why, for example a 429 for too many requests. After a 429 pyntpot waits 30 seconds before it tries the next server. Run the same command again later. Payloads fetched before the failure are in the cache, so the rerun fetches only what is missing.
- `pyntpot map: error: a provider could not answer: opentopodata-srtm30m ...`: OpenTopoData failed after Overpass had answered. Rerun the command. The features and land cover are not fetched again. The public OpenTopoData server allows 1000 calls a day and one map takes 64, so a day of heavy use can spend them.
- `pyntpot map: error: Overpass needs a contact string, such as an email address`: `--contact` was empty. Give a web address or an email address.
- `pyntpot map: /home/you/maps/my-theme.yaml:4: wash.blom: unknown key; did you mean blooms?`: Your `--style` theme has a problem. The command prints one line per problem, each with the file, the line and the dotted key, and exits with status 2 before it fetches anything. [Write a theme](write-a-theme.md#when-a-theme-does-not-load) reads the messages.
- `pyntpot map: nope: no theme named 'nope'; available: bold, default, pen-and-ink, sepia, winter`: `--style` was given a name that is not a packaged theme. A theme file must end in `.yaml`.
- `pyntpot map: error: a provider could not answer: Overpass budget of 0 queries spent on this provider`: You passed `--offline` and the cache lacks a payload for this track. Run once without `--offline`, or copy the cache the track was fetched into ([Work offline and reuse the cache](work-offline-and-reuse-the-cache.md)).
- `pyntpot map: error: route colour 'red' is not a # and six hexadecimal digits`: `--route-colour` takes `#rrggbb` only, in quotes.
- `pyntpot map: error: no road the map draws is numbered or named 'A470'`: No road on the card has the number or name you gave `--road`. Look for it on the map you painted without the option.
- `pyntpot map: error: landmarks.toml: landmarks.0.nme: Extra inputs are not permitted`: A table in your `--landmarks` file has a key that is not `name`, `lat` or `lng`. [Letter your own landmarks](letter-your-own-landmarks.md#when-it-goes-wrong) lists the file's messages.
- The map has no credit at the bottom right: You passed `--no-attribution`, or the picture was scaled down until you cannot read the credit. [Credit the map data](credit-the-map-data.md) says where else to put it.
