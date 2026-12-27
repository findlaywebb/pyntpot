# The command line

The `pyntpot` command paints a GPX track as a map PNG, works with themes and compares where two maps put their names. It also paints the reference sheets, a word and an SVG drawing. It is the entry point `pyntpot.maps.cli.main`. This page lists each command and every option the parser holds.

## Synopsis

```text
pyntpot [-h] {map,theme,sheet,letter,drawing,placement} ...
pyntpot map [-h] -o OUTPUT --cache CACHE --contact CONTACT [--style THEME] [--size PX] [--route-colour COLOUR] [--route-width PX] [--landmarks FILE] [--place NAME] [--road NAME] [--margin-m MARGIN_M] [--offline] [--no-attribution] [--placement-report] track
pyntpot theme [-h] {list,check,new} ...
pyntpot theme list [-h]
pyntpot theme check [-h] theme
pyntpot theme new [-h] [--extends THEME] file
pyntpot sheet [-h] {pigments,brushes} ...
pyntpot sheet pigments [-h] -o OUTPUT
pyntpot sheet brushes [-h] -o OUTPUT
pyntpot letter [-h] -o OUTPUT [--type-size PX] [--ink COLOUR] [--font FACE] [--seed N] text
pyntpot drawing [-h] -o OUTPUT [--width PX] [--height PX] [--brush CLASS=ID] [--recipe FILE] [--seed N] drawing
pyntpot placement [-h] {compare} ...
pyntpot placement compare [-h] -o OUTPUT before after
```

`{map,theme,sheet,letter,drawing,placement}` is the command. The parser names it `command`, and it is required. `{list,check,new}` is the command under `theme`, which the parser names `theme_command`, and `{pigments,brushes}` is the command under `sheet`, which it names `sheet_command`. `{compare}` is the command under `placement`, named `placement_command`. Each is required too.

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

### `sheet`

- Help text: paint every pigment or every brush, named, to choose from
- Description: holds two commands, `pigments` and `brushes`. Each writes one image and reads nothing.

### `sheet pigments`

- Help text: each pigment as three washes, light to deep, with its transparency
- Description: writes what `pyntpot.letters.paint_pigment_sheet()` paints, 720 pixels wide: a row for each of the 25 pigments that do not cover, with its name, its washes at strengths 0.3, 0.6 and 0.9, its transparency and its Colour Index code where it has one. The names are the ones a theme and `PIGMENT_REGISTRY` take.

### `sheet brushes`

- Help text: each brush id stroked once
- Description: writes what `pyntpot.letters.paint_brush_sheet()` paints: a row for each prefix and ink, named by its first id, and a column for each treatment, 1 to 8. The brush in the row `MAJ1-a` and the column `5` is `MAJ5-a`. Each is stroked 7 pixels wide.

### `letter`

- Help text: write a word in the hand on paper
- Description: writes one line of text with `pyntpot.letters.paint_word`, on a piece of paper cut to fit it. A sign the font lacks is set as a plain likeness where it has one; any other character it lacks is left as a gap, with a warning.

### `drawing`

- Help text: paint an SVG drawing
- Description: reads an SVG file with `pyntpot.ink.read_svg` and paints it with `pyntpot.ink.paint_drawing`: each fill a wash in the nearest pigment, each stroke inked with a brush. Given `--recipe`, it paints it with `pyntpot.ink.paint_by_recipe`. The drawing keeps its proportions, is centred, and has a twelfth of the picture's shorter side left bare round it.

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
- Description: the file holds `landmarks`, a list of tables with `name`, `lat` and `lng`, and optionally `notes`, a list of tables with `text`, `lat` and `lng`. It is one place's table of `examples/places.toml`. They are passed to `letter` as an `Annotations` value. Any other key is refused. Without the option the map letters the landmarks it picks.

### `--place`

- Argument: `NAME`, a settlement's name
- Required: no
- Help text: letter this settlement whatever its rank; give it once a settlement
- Description: adds the name to the `places` of the `Annotations` value `letter` takes. The name matches in either case. A settlement the map has no candidate for, or one more than 1.5 km from the route, is left out, and a line in the log says so. The exit status is still 0.

### `--road`

- Argument: `NAME`, a road's number or name
- Required: no
- Help text: letter this road, by number or name, in place of the roads the map picks; give it once a road
- Description: adds the name to the `roads` of the `Annotations` value `letter` takes. A road the map does not draw is refused with status 2, after the plates are painted. A road too short to carry its name is left out, and a line in the log says so.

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

## Arguments and options of `pyntpot sheet pigments` and `pyntpot sheet brushes`

### `-o`, `--output`

- Argument: `OUTPUT`, a path
- Required: yes
- Help text: the image to write
- Description: where the picture is saved. Its suffix chooses the format, such as `.png` or `.webp`, which is written lossless. Missing parent directories are created. `letter` and `drawing` take the same option.

## Arguments and options of `pyntpot letter`

It takes `-o` as the sheets do, and:

### `text`

- Form: positional
- Argument: one line of text
- Required: yes
- Help text: the word or the line to write; quote one with spaces
- Description: text the font draws nothing for is refused with status 2.

### `--type-size`

- Argument: `PX`, a number of pixels above zero
- Required: no
- Help text: the size of the letters in pixels (default: 104); the paper fits the word
- Description: the type size, not the picture's.

### `--ink`

- Argument: `COLOUR`, a `#` and six hexadecimal digits
- Required: no
- Help text: the ink's colour as #rrggbb (default: the nib's dark ink)
- Description: quote the value, because a shell reads `#` as the start of a comment.

### `--font`

- Argument: `FACE`, a path to a `.ttf` file or a name that [`face_names`](letters.md#period-lettering) lists
- Required: no
- Help text: the face to write in: the path of a .ttf, or the name of one pyntpot ships, such as copperplate (default: print-hand)
- Description: the pen writes the face along its strokes' centre lines. A file that is missing or is not a font ends the command with status 1, and a name that is not one of ours with status 2.

### `--seed`

- Argument: `N`, a whole number, 0 or more
- Required: no
- Help text: another number is another writing of the same word (default: 0)
- Description: seeds the hand and the paper. The same number writes the same file.

## Arguments and options of `pyntpot drawing`

It takes `-o` as the sheets do, and:

### `drawing`

- Form: positional
- Argument: a path to an SVG file
- Required: yes
- Help text: the SVG file to paint
- Description: the [`ink` reference](ink.md#drawings) lists what the reader takes and refuses. A file it refuses ends the command with status 1, and the message names the line.

### `--width`, `--height`

- Argument: `PX`, a whole number of pixels, at least 1
- Required: no
- Help text: the picture's width in pixels (default: 720)
- Help text: the picture's height in pixels (default: 480)
- Description: the picture's size, whatever the drawing's own proportions.

### `--brush`

- Argument: `CLASS=ID`, a class in the drawing and a [brush id](brushes.md)
- Required: no
- Help text: ink the strokes of a class with a brush id, as beck=RIV1-a; give it once a class
- Description: a stroke whose `class` holds a name given here takes that brush, in the stroke's own nearest pigment. Any other stroke takes `MAJ6-e`, a pen. An id the brush sheet lacks is refused with status 2.

### `--recipe`

- Argument: `FILE`, a path to a TOML file
- Required: no
- Help text: paint each class as a TOML recipe says; it names the brushes, so it takes no --brush
- Description: `pyntpot.ink.read_recipe` reads it: a table for each class or id, with the settings of [`Handling`](ink.md#drawings) by their own names. [Redraw and paint a drawing](../how-to/redraw-and-paint-a-drawing.md) has one. A file that is no recipe ends the command with status 1, and the message names the file, the part and the key. Beside `--brush` it is refused with status 2.

### `--seed` of `drawing`

- Argument: `N`, a whole number, 0 or more
- Required: no
- Help text: another number is another painting of the same drawing (default: 0)
- Description: seeds the paper and the bristles. The same number writes the same file.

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
| 0 | The command did its work: the picture or the theme file was written, the names were listed, the theme loads, or the two maps were compared. |
| 1 | The run failed on a file or a fetch: the GPX file or the landmarks file is missing or cannot be read as what it should be, a journal note has no seat on the card, a font, an SVG file or a recipe cannot be read as one, a picture of `sheet`, `letter` or `drawing` cannot be written, a provider could not answer or `--offline` refused a fetch, the file `theme new` would write exists, or a map or its report for `placement compare` is missing, unreadable or of another size. One line says why, after the command's name and `error: `, such as `pyntpot map: error: `. |
| 2 | A required argument is missing or an argument is not understood, as `argparse` exits; an option's value is refused, a road the map does not draw and a text the font draws nothing for among them; or a theme does not load, and each of its problems is printed on its own line, after `pyntpot map: `, `pyntpot theme check: ` or `pyntpot theme new: `. |

An error raised while painting or composing is a defect, not one of these. It ends in a Python traceback and status 1.

## Standard output and standard error

`pyntpot theme list` writes the names to standard output, and `pyntpot placement compare` the moves and the metrics. Everything else, progress and problems alike, is logged to standard error.

## What the command does not take

`pyntpot map` takes no spans, no separate land cover margin and no provider options. The pixels of the PNG for each pixel of `--size` are a theme's `card.supersample`. No command writes over a picture of yours ([Letter a title on your own picture](../how-to/letter-a-title-on-your-picture.md)), paints a sheet of nibs or writes a theme out in full. Nothing is read from the environment.
