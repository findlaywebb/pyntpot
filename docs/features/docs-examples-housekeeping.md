# The example scripts could be copied out and run anywhere

GitHub issue: [#174](https://github.com/findlaywebb/pyntpot/issues/174)

**What exists today.** `examples/` holds the scripts, seven place themes, `places.toml` and
a `README.md` that splits the teaching scripts from the docs build scripts. A script reads
a theme by name or from a `.yaml` file in the working directory, as `pyntpot map --style`
does; `map_styles.py` writes `map-<theme>.png` and `place_card.py` `<place>.png`; the fern
family is `fern.py --figure family`; `out/`, `cache/` and `ambleside/` at the top of the
clone are ignored by git. Two things are left:

- **`social_preview.py` has no fast test.** It paints the Ambleside card at 1280 pixels and
  takes most of a minute, and its sizes are module constants, so it runs only through the
  golden-marked docs pin. It also loads `place_card.py` with `runpy.run_path`, a sibling
  import no reader should copy; `tests/architecture/test_examples.py` allows only the two
  grid helpers as sibling modules.
- **Example code names.** `route = Track.from_gpx(track)`, `card = compose(...)`, `crest`
  and `WASH_BODY` for a wash body, and example docstrings that call the picture a card.
  The docs quote these scripts verbatim, so a rename here moves the pages' quotes with it.

**What the feature would add.** A `size` for `social_preview.py`, with its patch and
wordmark in proportion, and a small-size smoke test beside the ones in
`tests/examples/test_map_examples.py`; `place_card` imported by name once the sibling
allowlist takes it; one name for each of the things above, checked against `GLOSSARY.md`.

**Related.** `docs-examples-review.md` (#63), `tests-shared-lynmouth-paint.md` (#90).
