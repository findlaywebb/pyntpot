# Every example could be reviewed for clarity and code smells

GitHub issue: [#63](https://github.com/findlaywebb/pyntpot/issues/63)

**What exists today.** The examples in `examples/` paint every image in the docs, and the
tutorials quote them. They were written and critiqued for the pictures they make, and the
prose round fixed the pages around them, but no pass has read every script as code a
newcomer copies: its names, its nesting, how its settings are grouped, and whether a hard
passage is hard because of the prose, the code or the terms.

**What the feature would add.** One review of every example script and the page that
quotes it, recording for each unclear passage whether the cause is the prose, the code or
the terminology, then fixing it where it lies: smells in the code (long functions, deep
nesting, loose module constants that belong together, magic numbers), weak prose, or a term
that needs a better name or a glossary entry.

**Why it is not a defect.** The examples run, are tested and paint the pinned images; this
is about how well they teach.

**Possible shape.** A checklist per script (names say what a thing is, three to four levels
of nesting at most, settings grouped in a small dataclass or a dict where they belong
together, no unexplained numbers), a findings table under `specs/`, and fixes in small
slices that keep every docs image pin exact unless a picture is meant to change.

## The sweep onto the new calls (010b)

ADR 0073 added `Canvas.pixels`, a default `display_px` on `paper_plate`, and keyword
arguments for `Sheet`, `wash` and `brush_from_id`. The examples and tutorials still spell
the older long forms, which spec 010's change leaves untouched so that no image moves. The
sweep belongs here:

- the 42 `Canvas(0, 0, w, h, w, h)` in 25 example files, and the watercolour tutorial's 12,
  move onto `Canvas.pixels`;
- the 35 `display_px` arguments are dropped where they equal the canvas width;
- the nine nib round trips and `labelled_grid.letter_over` move onto `pyntpot.letters.letter_over`
  (#165, decided by ADR 0073), and `NIB_SCALE` goes from the 12 scripts that define it;
- the 9 `cache.plates_dir(cache.key(...))` lines in 7 scripts and the three docs pages
  (`docs/tutorials/first-map.md`, `docs/how-to/change-the-route-ink.md`,
  `docs/how-to/self-host-providers.md`) move onto `basemap.key` (#167, decided by ADR 0073);
- the tutorial and `paint-your-own-shapes.md` teach `letter_over`, and
  `tests/examples/test_letters_examples.py`'s plate-file pin is retired with the plate files;
- the grid scripts' `gran_px` (`labelled_grid.LABELS.gran_px`, 12.0) is in plate pixels and
  halves on the sweep, because `letter_over` takes the image's grain; `(g / 2) * 2 == g`
  exactly, so no pixel moves;
- tidy ruff's reflow of `_sky` in `examples/derwentwater.py` (`rgb(\n PIGMENTS["sand"]\n)`).
