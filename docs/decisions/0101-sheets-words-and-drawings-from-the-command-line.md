# 0101 — Sheets, words and drawings from the command line

Status: accepted

Issue: #68, which this closes. Spec: `specs/012a-sheets-words-and-drawings/`. It amends ADR
0068 (public names are added to `pyntpot.ink` and `pyntpot.letters`; none is removed or
renamed), ADR 0080 (its table of commands and its "Not decided here") and ADR 0087 (a command
now paints a drawing). No pinned image moves.

## Context

ADR 0080 allows a command only where it is a call into the library, and left three out because
the code was in `examples/`: the reference sheets, a word, and a drawing read from SVG. It also
refused `Annotations.places` and `roads`, because nothing had asked for them; the guide to
lettering a settlement then had to tell its reader to misuse a landmarks file.

## Decision

### Commands and options

| Command | Calls |
|---|---|
| `pyntpot sheet pigments -o FILE` | `pyntpot.letters.paint_pigment_sheet` |
| `pyntpot sheet brushes -o FILE` | `pyntpot.letters.paint_brush_sheet` |
| `pyntpot letter TEXT -o FILE [--type-size PX] [--ink COLOUR] [--font FILE] [--seed N]` | `pyntpot.letters.paint_word` |
| `pyntpot drawing FILE.svg -o FILE [--width PX] [--height PX] [--brush CLASS=ID] [--seed N]` | `pyntpot.ink.read_svg`, `paint_drawing` |
| `pyntpot map ... [--place NAME] [--road NAME]` | `Annotations.places`, `Annotations.roads` |

- `sheet` takes a second word, as `theme` does. `letter` and `drawing` have one thing to do and
  take none, as `map` has none.
- `--type-size` and not `--size`: on `pyntpot map` that is the picture's width, and here the
  picture is cut to the word.
- `--place`, `--road` and `--brush` are given once for each value. A single option of many
  values would swallow the track that follows it, and a comma can be part of a name.
- Exit statuses and messages are ADR 0080's. A road the map does not draw is a refused option
  value, status 2. For that to be told from a journal note without a seat, which is the
  landmarks file's failure and status 1, `named_roads` raises `RoadNotDrawnError`, a
  `ValueError` that is not exported. A place that is not lettered is no error to `letter`, so
  the command logs it and exits 0.

### Library

- **`letters` gains the lettering step the example scripts shared**: `write_over`, `label_grid`
  and `LabelStyle`, moved from `examples/labelled_grid.py`. A sheet of swatches is no use
  without names, so the sheets need them, and thirteen scripts already did. Two things
  changed on the way: `write_over` takes `NibGroups`, so its hand can write in another face, and its
  `ground` is `dark`, `letter_over`'s word for it. No marks is a `ValueError`. The layout of
  a grid, `GridSpec`, and the paint helpers stay in the example.
- **`paint_pigment_sheet` and `paint_brush_sheet` are in `letters`**, though what they paint is
  `ink`'s, because they letter it, and `ink` may not import `letters`. The pigment sheet is the
  code of `pigment_gallery.py`'s `roles` and `painters` figures, which now call it and are the
  same bytes. The brush sheet replaces the `sheet` figure of `brush_sheet.py`, which no page
  showed: it now has names, and strokes 7 pixels wide in place of 4, because 4 hides what a
  treatment does.
- **`paint_word`** is new: one line on paper cut to fit it.
- **`paint_drawing`**, in `ink`, is the code of `how_to_svg_drawing.py`, which now calls it and
  writes the same bytes.

### Where the commands live

All of it stays in `pyntpot.maps`, with the entry point at `pyntpot.maps.cli:main`, one module
for each command. One command needs one parser, and `maps` is the only layer that may import
the other two. The new modules import nothing of `maps` but `cli_support`, which holds what the
commands share.

## Left out, and why

- **A sheet of nibs.** There is no catalogue of nibs to choose from: a nib is a few continuous
  numbers of a theme. The glyph sheet, `examples/glyph_sheet.py`, paints the one default nib and
  face, and is on the reference page. `pyntpot letter` with `--font` answers the question a
  command for it would: what does my text look like in this face.
- **The glaze pairs and the palettes** of `pigment_gallery.py`: the pairs are an explanation of
  glazing, and the page shows both.
- **A place card.** It is `pyntpot map` with `--style`, `--size` and `--landmarks`.
- **A word over the caller's picture.** Where a name goes, how large and how dark it is depend
  on the picture. The guide's script is three calls.
- **A drawing's washes tuned from the shell.** One strength for every wash is the plain case.
  More than that is a script over `wash` and `stamp`.
- **`--spans`.** A stretch has a name, a kind and two ends stated in one of three units: a table,
  not an option. Python has it, and nobody has asked for it in a file.
- **A land cover margin of its own.** `--margin-m` already widens it past its floor.
- **`card.supersample`.** A theme file sets it, and `--style` takes the file.
- **`--contact` optional with `--offline`.** ADR 0080 decided it, and nothing has changed.
- **A theme written out in full.** ADR 0080 gives the reason: a theme is the fields it changes,
  and a full copy is the wrong file to start from.

## Rejected

- **A `pyntpot.cli` layer above `maps`.** It would say more plainly that the command line is not
  all maps. It would also move the entry point and every module of ADR 0080, and add a layer to the
  contract, to change nothing a user or an importer can see.
- **The label step kept private in `letters`.** Examples import public names only, so the
  scripts would need a second copy.
- **Sheets returned without names, the ids printed beside.** Matching a line of text to a
  swatch by counting rows is the work the sheet is there to save.

## Consequences

- `pyntpot sheet`, `letter` and `drawing` load `maps` and its dependencies to start.
- A new pigment or brush id is on its sheet without a change here.
- `paint_word` and the sheets each fix their own paper, seeds and layout. They are pictures, not
  parts: a caller who wants another layout has `label_grid`.
