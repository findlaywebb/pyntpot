# 034: plan

## Approach

The numbers come from `examples/pictures/data/history/`. The places come from scans of the plates, because no
file has them right, and are kept in the scan's own pixels with one function that puts them on the page.

`data_by_hand_kit.py` has what the charts share: a `Plate` designed in full-size pixels and painted at any scale, streaks of a
loaded brush, and a century and a half of age. `Plate.letter` is the one place that calls `inscribe`, so a face is changed in one edit.
`block_letters.py` has capitals in single strokes, for months, streets and Du Bois's titles, which no face in the library fits.

Each picture is read back: a script outside the repository measures widths, radii or lengths on the finished PNG and turns them into
numbers again.

## Files

- `examples/pictures/data_by_hand_kit.py`, `block_letters.py`: shared helpers
- `examples/pictures/march_on_moscow.py`, with `minard_plate.py` (places) and `minard_words.py` (lettering)
- `examples/pictures/causes_of_mortality.py`
- `examples/pictures/broad_street.py`, with `snow_plate.py` (kerbs and names) and `snow_walks.py` (walking distances)
- the Du Bois plates
- `examples/pictures/data-by-hand.toml`: their entries
- `examples/pictures/data/history/README.md`: the unit of `snow.npz`, which was given wrongly
- `docs/pictures/`, `tests/golden/pictures/`, `mkdocs.yml`: written by `make_pictures.py`

## Left alone

`src/`, every other family, and the data files themselves.
