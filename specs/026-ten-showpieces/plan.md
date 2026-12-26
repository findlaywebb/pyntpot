# 026 — plan

## Approach

Scripts and docs only: no engine code. Each picture was tried first as a throwaway sketch; the
scripts are written fresh against the public API once 022 to 025 are in. Every length is a share
of `size` (the picture's width), so a small `size` is a quick proof of the same picture.

**Data**, in `examples/data/`, small and derived, with a `README.md` of sources and licences and
`make_data.py`, which rebuilds each file from its public source:
- `sky.json`: stars to magnitude 6 north of -38 degrees (right ascension, declination, magnitude,
  colour index), constellation lines and the Milky Way's outlines, from d3-celestial (BSD 3-Clause).
- `prelude.json`: BWV 846 prelude's notes, bar by bar, from the music21 corpus's MusicXML.
- `yr-wyddfa.npz`: SRTM heights inside the Yr Wyddfa fixture's box; `cuillin.json`: the skyline from
  Elgol by distance band, computed from SRTM. Both from the public Terrain Tiles.
- Sun and Moon are computed in `sky_positions.py`, a sibling helper, from the Astronomical
  Almanac's low-precision formulas.

**Docs**: one page, `docs/showpieces.md`, in the nav after the gallery: each picture, what it shows,
how it was painted and which functions it leans on. `gallery.md` lists them. Registry entries in
a new `tests/support/docs_images_026.py`, share 1,000,000 bytes, each at most 900 px wide and lossy;
the 7,000,000 total is not raised.

## Files to touch

- `examples/*.py` (ten and the helper), `examples/data/`, `examples/README.md`
- `tests/examples/test_showpieces.py`, `tests/examples/test_sky_positions.py`
- `tests/support/docs_images_026.py`, `docs_images.py`, `docs_budgets.py`; masters in `tests/golden/docs/`
- `tests/architecture/test_examples.py`: `sky_positions` joins the sibling modules
- `docs/showpieces.md`, `docs/gallery.md`, `mkdocs.yml`, `docs/images/showpieces/`
- `docs/features/*.md`: the gaps found

## Files to leave alone

- `src/`: a gap found here is a note, or goes back to the spec that owns it.
- Existing examples and images.

## Test plan

One parametrised test paints each script small and checks a file of the right shape comes back,
twice alike. The sky's positions against pinned almanac values. The existing docs, architecture
and golden tests cover the registry, captions, links and imports.

## Delegation

The pictures stay in the main context: they are judged by eye, one after another, and share a hand.
A fresh-context review of the whole diff at the end.

## Decisions

- Painted at full size and brought down for the docs, because the engine's edges and grain are
  in pixels: a picture painted small is another picture.
- The coordinates of the two places stay inside their fixtures' boxes.
