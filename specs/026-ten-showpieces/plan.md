# 026 — plan

## Approach

Scripts and docs only: no engine code. Each picture was tried first as a throwaway sketch; the
scripts are written fresh against the public API once 022 to 025 are in. Every length is a share
of `size` (the picture's width), so a small `size` is a quick proof of the same picture.

**Data**, in `examples/data/`, small and derived, with a `README.md` of sources and licences and
`make_data.py`, which rebuilds each file from a downloaded copy of its public source. Coordinates go in `.npz`, not in text:
the coordinate rule reads every text file under `examples/`, and star places are not places.
- `sky.npz`: stars to magnitude 6 north of -38 degrees (right ascension, declination, magnitude,
  colour index), constellation lines, and the Milky Way's outlines
  as a grid of half degrees, from d3-celestial 0.7.35, whose
  BSD 3-Clause notice is committed beside it as `LICENSE-d3-celestial`.
- `prelude.json`: the prelude in C, BWV 846, all 549 notes of its 35 bars as start, MIDI pitch and
  length, as written, from the Mutopia Project's edition, which is in the public domain. Whole
  numbers, so JSON. Bars 1 to 32 are five voices; 33 and 34 run through more notes than that and 35 is one held
  chord, so there the picture draws the bass, the tenor and the lowest, middle and highest of the run, and says so.
- `yr-wyddfa.npz`: heights inside the Yr Wyddfa fixture's box. `cuillin.npz`: the skyline by
  distance band, computed from heights inside the Skye fixture's box. Both from NASA's SRTM at one
  arc second (SRTMGL1), public domain, as the European Space Agency's archive serves it.
- Sun and Moon are computed in `sky_positions.py`, a sibling helper, from the Astronomical
  Almanac's low-precision formulas.

**Docs**: one page, `docs/showpieces.md`, in the nav after the gallery: each picture, what it shows,
how it was painted and which functions it leans on. `gallery.md` shows each picture under a heading for the page, as it does for every
page. Registry entries in a new `tests/support/docs_images_026.py`: 760 to 960 px wide, lossy,
a quality for each so that it is near 100 kB, the ten under a share of 1,000,000 bytes. The 7,000,000 total is not raised
(5,971,756 are used).

## Files to touch

- `examples/*.py` (ten and two helpers: `sky_positions.py`, and `painting_kit.py`, which holds the page,
  the fields and the command line that all ten share), `examples/data/`, `examples/README.md`
- `tests/examples/test_showpieces.py`, `tests/examples/test_sky_positions.py`
- `tests/support/docs_images_026.py`, `docs_images.py`, `docs_budgets.py`; masters in `tests/golden/docs/`
- `tests/architecture/test_examples.py`: `sky_positions` and `painting_kit` join the sibling modules
- `docs/showpieces.md`, `docs/gallery.md`, `mkdocs.yml`, `docs/images/showpieces/`
- `tests/examples/test_showpiece_data.py`: what the data files hold
- `docs/features/*.md`, `docs/issues/*.md`: the gaps found, each with its GitHub issue

## Files to leave alone

- `src/`: a gap found here is a note, or goes back to the spec that owns it.
- Existing examples and images. The coordinate rule and the image budgets.

## Test plan

One parametrised test paints each script small and checks a picture of the right shape comes back,
twice alike. The sky's positions against the United States Naval Observatory's sunset, sunrise and full
moon times, pinned. The
data files: 549 notes, five voices in each of bars 1 to 32 and no more, heights in range, magnitudes under 6. The existing docs, architecture
and golden tests cover the registry, captions, links and imports.

## Delegation

The pictures stay in the main context: they are judged by eye, one after another, and share a hand.
A fresh-context review of the whole diff at the end.

## Decisions

- Painted at full size and brought down for the docs, because the engine's edges and grain are
  in pixels: a picture painted small is another picture.
- The two places' heights stay inside their fixtures' boxes. The viewpoint of the poster is chosen inside the Skye box, near the shore.
- One branch for all five specs, one commit series each: the branch is given, and 026 needs the other four.
