# The command line

The `pyntpot` command paints a GPX track as a map PNG, works with themes and compares where two maps put their names. It is the entry point `pyntpot.maps.cli.main`. This page lists each command and every option the parser holds.

## Synopsis

```text
pyntpot [-h] {map,theme,placement} ...
pyntpot map [-h] -o OUTPUT --cache CACHE --contact CONTACT [--style THEME] [--size PX] [--route-colour COLOUR] [--route-width PX] [--landmarks FILE] [--margin-m MARGIN_M] [--offline] [--no-attribution] [--placement-report] track
pyntpot theme [-h] {list,check,new} ...
pyntpot theme list [-h]
pyntpot theme check [-h] theme
pyntpot theme new [-h] [--extends THEME] file
pyntpot placement [-h] {compare} ...
pyntpot placement compare [-h] -o OUTPUT before after
```

`{map,theme,placement}` is the command. The parser names it `command`, and it is required. `{list,check,new}` is the command under `theme`. The parser names it `theme_command`, and it is required too. `{compare}` is the command under `placement`, named `placement_command` and required.

## Commands

### `map`

- Help text: paint a GPX track as a map PNG
- Description: reads a GPX file and writes one PNG. It reads the track, fills the fetch cache for any payload it lacks, paints the plates into the cache's plates directory for the track's key, letters the map and composes the PNG. It fetches from Overpass and OpenTopoData when the cache lacks a payload, and identifies itself to them with `--contact`. A cache that already holds the payloads sends no request. See [Cache layout](cache-layout.md) for the files it writes.

### `theme`

- Help text: list, check or start a theme
- Description: holds three commands, `list`, `check` and `new`. None of them fetches or paints.

### `theme list`

- Help text: list the packaged themes, one name a line
- Description: writes the names `Style.themes()` returns to standard output, sorted, `default` among them. Each is a value `--style` and `--extends` take.

### `theme check`

- Help text: check that a theme loads, without painting
- Description: loads a theme with `Style.from_theme`. A theme that loads logs `<theme> loads` and exits with status 0. A theme with a problem prints each problem on its own line, after `pyntpot theme check: `, and exits with status 2.

### `theme new`

- Help text: start a theme file that extends another theme
- Description: writes a theme file of two lines: the directive that names the theme schema for an editor, and an `extends` line. The new theme is the theme it extends until you add a key. The file's missing parent directories are created.

### `placement`

- Help text: compare where two maps put their names
- Description: holds one command, `compare`. It fetches, paints and letters nothing.

### `placement compare`

- Help text: show the names that moved between two maps
- Description: compares two maps of one track, each painted with `--placement-report`. It writes a line for each name that moved, came or went, then each of the card's metrics before and after, and saves a sheet of crops round the moved names, the earlier map on the left. When no name moved it says so and saves nothing.

## Options of `pyntpot`

### `-h`, `--help`

- Argument: none
- Required: no
- Help text: show this help message and exit
- Description: prints the usage and exits with status 0. Every command takes it and prints its own usage.

## Arguments and options of `pyntpot map`

### `track`

- Form: positional
- Argument: a path to a GPX file
- Required: yes
- Help text: the GPX file to map
- Description: the route to paint. The track's bounding box, with the margin, decides what is fetched.

### `-o`, `--output`

- Argument: `OUTPUT`, a path
- Required: yes
- Help text: the PNG to write
- Description: where the composed map is saved. Missing parent directories are created.

### `--cache`

- Argument: `CACHE`, a path
- Required: yes
- Help text: the cache directory
- Description: the directory the fetch cache lives in. Created when missing. Relative paths are taken as given, relative to where you run the command.

### `--contact`

- Argument: `CONTACT`, a string
- Required: yes
- Help text: how the data providers' operators can reach you, such as an email address
- Description: sent to Overpass and OpenTopoData to identify the caller. It is not sent when the cache already holds every payload, or with `--offline`, but it is still required.

### `--style`

- Argument: `THEME`, a theme name or a path
- Required: no
- Help text: a theme name or a .yaml theme file; the default look when absent
- Description: a packaged theme by name (`pyntpot theme list` lists them) or a `.yaml` theme file, loaded with `Style.from_theme`. A theme with a problem prints each problem and exits with status 2.

### `--size`

- Argument: `PX`, a whole number of pixels, at least 1
- Required: no
- Help text: the card's display width in pixels (default: the theme's, 900 unless it says otherwise)
- Description: sets the theme's `card.display_px`. The height follows the card's aspect, and the PNG is the display size times the theme's `supersample`, so 900 writes a PNG 1800 pixels wide. A new size repaints the plates.

### `--route-colour`

- Argument: `COLOUR`, a `#` and six hexadecimal digits
- Required: no
- Help text: the route's colour as #rrggbb (default: the theme's)
- Description: inks the route, and its "start" and "finish" markers, through `Style.with_route_ink`. Quote the value, because a shell reads `#` as the start of a comment. A colour name or the short `#abc` form is refused with status 2.

### `--route-width`

- Argument: `PX`, a number of display pixels above zero
- Required: no
- Help text: the route's width in display pixels (default: the theme's)
- Description: the width of the route line, through `Style.with_route_ink`. In a theme whose route is `drawn_as: pen` the width changes nothing drawn. A width that is not above zero is refused with status 2.

### `--landmarks`

- Argument: `FILE`, a path to a TOML file
- Required: no
- Help text: a TOML file of the landmarks and journal notes to letter
- Description: the file holds `landmarks`, a list of tables with `name`, `lat` and `lng`, and optionally `notes`, a list of tables with `text`, `lat` and `lng`. It is one place's table of `examples/places.toml`. They are passed to `letter` as an `Annotations` value. Any other key is refused. Without the option the map is lettered with no annotations.

### `--margin-m`

- Argument: `MARGIN_M`, a number of metres
- Required: no
- Help text: metres of ground fetched around the track's extent (default: 1500); land cover is fetched at no less than 2600
- Description: how far beyond the track's bounding box the features and the elevation grid are fetched, 1500 by default. The land cover is fetched over the larger of 2600 and this margin. Each margin is at most 20 000. A margin that differs from the default gives a different cache key, so the payloads are fetched afresh. The card clips every layer to its own box, so ground fetched beyond the card is never painted.

### `--offline`

- Argument: none
- Required: no
- Help text: send no request: fail when the cache lacks a payload
- Description: builds both providers with a budget of 0. A provider with no budget refuses before it sends a request, so a payload the cache lacks stops the run with status 1.

### `--no-attribution`

- Argument: none
- Required: no
- Help text: leave the data attribution off the map
- Description: composes the map without the credit line. The duty to credit the data then moves to the caller.

### `--placement-report`

- Argument: none
- Required: no
- Help text: also write why each name went where it did, as JSON and drawn over the map
- Description: for `-o map.png`, writes `map.placement.json`, the `PlacementReport` of the map, and `map.placement.png`, the map with each name's seat in blue and its runners-up in orange, each with its cost. The map itself is the same with the option and without it.

## Arguments of `pyntpot theme check`

### `theme`

- Form: positional
- Argument: a theme name or a path
- Required: yes
- Help text: a theme name or a .yaml theme file to check
- Description: read as `--style` reads it. A relative path is read from where you run the command.

## Arguments and options of `pyntpot theme new`

### `file`

- Form: positional
- Argument: a path ending `.yaml`
- Required: yes
- Help text: the .yaml theme file to write; never overwritten
- Description: the theme file to start. A file that exists is left as it is, and the command exits with status 1. A name that does not end `.yaml` is refused with status 2.

### `--extends`

- Argument: `THEME`, a theme name or a path
- Required: no
- Help text: the theme name or .yaml theme file the new theme extends (default: default)
- Description: the theme the new file stands on. It is loaded first, so a theme with a problem prints each problem, after `pyntpot theme new: `, and nothing is written. A `.yaml` path is written relative to the new file's directory, which is where a theme's `extends` is read from.

## Arguments and options of `pyntpot placement compare`

### `before`

- Form: positional
- Argument: a path to a map PNG
- Required: yes
- Help text: the earlier map PNG, its report beside it
- Description: a map painted with `--placement-report`. For `map.png` the command reads `map.placement.json`.

### `after`

- Form: positional
- Argument: a path to a map PNG
- Required: yes
- Help text: the later map PNG, its report beside it
- Description: the same track's map at the same size, painted with other prices, another theme or another version.

### `-o`, `--output` of `placement compare`

- Argument: `OUTPUT`, a path
- Required: yes
- Help text: the PNG of side by side crops to write
- Description: where the sheet is saved. Missing parent directories are created.

## Exit status

| Status | Meaning |
| --- | --- |
| 0 | The command did its work: the PNG or the theme file was written, the names were listed, the theme loads, or the two maps were compared. |
| 1 | The run failed on a file or a fetch: the GPX file or the landmarks file is missing or cannot be read as what it should be, a journal note has no seat on the card, a provider could not answer or `--offline` refused a fetch, the file `theme new` would write exists, or a map or its report for `placement compare` is missing, unreadable or of another size. One line says why, after `pyntpot map: error: `, `pyntpot theme new: error: ` or `pyntpot placement compare: error: `. |
| 2 | A required argument is missing or an argument is not understood, as `argparse` exits; an option's value is refused; or a theme does not load, and each of its problems is printed on its own line, after `pyntpot map: `, `pyntpot theme check: ` or `pyntpot theme new: `. |

An error raised while painting or composing is a defect, not one of these. It ends in a Python traceback and status 1.

## Standard output and standard error

`pyntpot theme list` writes the names to standard output, and `pyntpot placement compare` the moves and the metrics. Everything else, progress and problems alike, is logged to standard error.

## What the command does not take

`pyntpot map` takes no places, roads, spans or provider options. No command paints a reference sheet, letters a word or reads a drawing. Nothing is read from the environment.
