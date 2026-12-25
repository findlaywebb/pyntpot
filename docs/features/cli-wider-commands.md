# The command line could reach more of the library

GitHub issue: [#68](https://github.com/findlaywebb/pyntpot/issues/68)

**What exists today.** `pyntpot map` paints a GPX track as a map PNG, with options for the
theme, the size, the route ink, a landmarks file, the fetch margin, working offline and
the attribution. `pyntpot theme list`, `pyntpot theme check` and `pyntpot theme new` list
the packaged themes, check that a theme loads and start a theme file. A failure the user
can put right is one line and an exit status, not a traceback. The names are decided in
ADR 0080, and [the command line reference](../reference/cli.md) lists every option.
Painting pictures, lettering, and the swatch and brush sheets are reached from Python only.

**What the feature would add.** Further commands, each of which waits on a library
function that does not exist yet. The command line is a thin layer over public calls
(ADR 0080), so the library function comes first:

- painting the reference sheets (pigments, brushes, nibs) to choose from. Today each is an
  example script (`examples/pigments.py`, `examples/brush_sheet.py`,
  `examples/glyph_sheet.py`); a command needs a public function that paints the sheet;
- lettering a word or a place card. The wordmark is `examples/word.py`, and the place card
  is `examples/place_card.py`, which is `pyntpot map` with `--style`, `--size` and
  `--landmarks` apart from its per-place fetch margins;
- painting a drawing from an SVG file. The reader now exists, `pyntpot.ink.read_svg`
  (ADR 0087), but no public function paints what it reads: which brush a stroke takes and how
  overlapping washes are laid are still a script's choices
  (`examples/how_to_svg_drawing.py`).

Smaller gaps in the commands that exist:

- `pyntpot map` has no option for the land cover margin, for `card.supersample`, or for
  `Annotations.places`, `roads` and `spans`; a landmarks file holds `landmarks` and `notes`
  only;
- `--contact` is required with `--offline`, although it is never sent;
- `pyntpot theme new` writes a theme that overrides nothing. A theme written out in full,
  every field of the theme it extends, needs a serialiser from a `Style` to YAML.

**Why it is not a defect.** The command line covers the main use, a route map, and its
common variations. The rest is shown as Python in the docs.

**Possible shape.** Under ADR 0080's scheme a new noun takes a verb: `pyntpot sheet
pigments`, `pyntpot letter WORD`. Each command is a thin call into the public API in its
own `maps/cli_<command>.py`, with a test that runs it through `pyntpot.maps.cli.main` on a
fixture, a row in the reference page and an amendment to ADR 0080 for its name. A sheet or
a word is not a map, so a command for one may belong beside `ink` or `letters`: where the
entry point lives then is a boundary question for that ADR.
