# Every example could be reviewed for clarity and code smells

GitHub issue: [#63](https://github.com/findlaywebb/pyntpot/issues/63)

**What exists today.** The examples in `examples/` paint every image in the docs, and the
tutorials quote them. A review read every script as code a newcomer copies; its findings
are in `specs/005-feature-scoping/review/04-examples.md`. Most are fixed: the scripts build
a blank canvas with `Canvas.pixels`, leave `display_px` to `paper_plate`, letter with
`pyntpot.letters.letter_over`, take the plates directory from `basemap.key`, and name their
logger `logger`. The grid scripts share `labelled_grid.py`, whose `write_over` has one hand
write the settings and `letter_over` lay them.

**What is left.** Each of these is still true of the scripts as they are:

- **Two nib plates still go through a file.** `nib_stages.py` (`_lay_plate`) and
  `glyph_sheet.py` (`_ink`) write a plate with `nib_plate`, reopen it and shrink it, and keep
  their own `NIB_SCALE`. The first strokes its plate at a scale that is not a whole number
  and grows its ground by repeating pixels; the second wants the shrunk plate itself, not a
  picture with the plate laid on. `letter_over` does neither, and `letters` exports no way
  to shrink a plate, so both wait on the API.
- **Map-role pigments used as paint colours** (finding F5). `composition.py`,
  `derwentwater.py`, `fern.py`, `kaleidoscope.py`, `how_to_own_shapes.py`, `wash.py`,
  `word.py` and three build scripts paint with `PIGMENTS["water"]`, `"wood"` and the like,
  where the glossary gives the painter's pigments for a picture that is not a map. Moving
  them changes every one of those docs images, so it belongs to a golden regeneration.
- **Unnamed numbers** (F10). `trees.py`'s `paint_tree` holds about 25 bare fractions, and
  the file is at the line budget, so naming them means splitting it. `composition.py`,
  `lettering.py` and `how_to_own_shapes.py` lack the `#:` comments `paper.py` gives its
  constants.
- **Naming drift** (F11). Output names mix `brush_grid.png` with `grid-<figure>.png`; the
  `argparse` description is the docstring's first line in eight scripts and a literal in the
  rest; figures are validated against a `FIGURES` tuple, a `SIZES` dict or a `_PAINTERS`
  dict; `_disc` and `_cover` mean different things in different scripts. Renaming an output
  file moves the pages that name it.
- **A path is unpacked into tuples** (F14). Seven places build a `Setting`'s path in numpy
  and convert it with `tuple((float(px), float(py)) for ...)`, because `Setting.path` is a
  tuple of points. Taking an array there is a public-API change.
- **A style group is changed two levels deep** (F3). Four places write
  `style.model_copy(update={"card": replace(style.card, display_px=...)})`; only the route
  ink has a helper.
- **`brush_sheet.BRUSH_IDS` copies a private table** (F8), kept in step by an architecture
  test, because `pyntpot.ink` exports no list of brush ids.

**Possible shape.** Small slices, each keeping every docs image pin exact
(`tests/golden/output_hashes.py check`) unless a picture is meant to change: the API ones
each with their ADR, the pigment one inside a golden regeneration.

**Related.** `docs-examples-housekeeping.md` (#174), `ink-one-pigment-registry` (#72).
