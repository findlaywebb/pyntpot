# 032: plan

## Approach

**Scripts** move to `examples/pictures/`, one flat directory, with `painting_kit.py`, `sky_positions.py` and
`data/`. Flat, because a script run as `python examples/pictures/koi.py out/` finds what sits beside it and nothing else:
a directory for each family would need a copy of the kit in each, or a script that edits `sys.path`. A helper one family shares is
`<something>_kit.py` beside the scripts, so that four hands do not all edit one kit. A script may import any module
beside it that is not itself a picture; the architecture test works that out from the registry, so there is no list to keep.

**The registry** is one TOML file for each family beside the scripts, `examples/pictures/<family>.toml`: the family's title and
opening paragraph and its place in the gallery, and a `[[picture]]` for each picture, in the page's order. A new family is a new file. TOML and not Python, because an entry is mostly
prose. `tests/support/pictures.py` reads it with pydantic, which refuses an unknown key or a missing one,
and holds the paths and the budgets.

**Files**: the picture at `docs/pictures/<family>/<name>.webp`, its thumbnail at
`docs/pictures/<family>/thumbnails/<name>.webp`, 240 pixels high, made from the picture's own file. Outside `docs/images/`, so that every
rule of that directory stands as it is.

**Budgets** (decimal): 350,000 bytes a picture, 25,000 a thumbnail, 4,500,000 a family, 25,000,000 in all: about eighty pictures.

**The pin** (`tests/golden/test_pictures.py`, marks `golden` and `picture`) paints each script at full size. The command that paints a picture also keeps
the mean of each 16-pixel block of the paint, before it is encoded, as a small PNG in `tests/golden/pictures/`. With
`--golden-tolerance` a fresh paint's means must be within 1.0 level of those. Exact mode requires equal means and equal pixels in the file. A fast test holds the committed
file to the means within 10 levels. The first plan compared the two lossy files; the plan review showed that a real 2% change of density passes that, and ADR 0115 has the measurements.

**CI**: `golden.yml`'s two jobs select `golden and not picture`, and a third, on Linux alone, selects `picture`. It runs beside them
when a change can move a picture. The mean paint is 27 s here, so eighty take some 9 minutes on
four workers. That change is a commit of its own, touching only `.github/workflows/`, and everything else passes without it.

**The small test** paints each script once at 260 pixels, not twice. That it paints the same again is what the pin
proves; the architecture test refuses the usual causes (a clock, an unseeded generator) in every run. On CI one of the two Python versions paints them.

**The pages** are written by `tests/support/picture_pages.py`: `docs/pictures/index.md` (the contact sheet), a page for each family that has a
picture, and the nav's lines between two comments in `mkdocs.yml`. `docs/gallery.md` stays at its address, as the last page of the
section, for the figures of the docs' other pages.

**The command**: `PYTHONPATH=tests uv run python tests/golden/make_pictures.py [SCRIPT ...]` paints the named pictures into
`docs/pictures/` and writes the pages. With no name it writes the pages alone; `--all` paints every one; `--out DIR` lays the paints
out as the repository is, for `diff_images.py`.

**The look loop**: `examples/look.py WHAT OUT`, where `WHAT` is a script or an image. It writes `<name>-whole.png` (900 wide) and
`<name>-crops.png`: seven crops at 1:1 (corners, centre, the busiest and the emptiest part) and a key, 1,500 pixels wide so that a viewer does not
shrink it. `--beside REFERENCE` adds the same seven of the reference under them.

## Files to touch

- `examples/`: the ten, two helpers and `data/` move to `examples/pictures/`; six family files and `README.md` there; `look.py`; `README.md`
- `tests/support/`: `pictures.py`, `picture_pages.py`, `block_means.py` new; `examples.py` (run any script by path);
  `docs_images.py`, `docs_budgets.py` lose spec 026's entries; `docs_images_026.py` deleted; `golden_shards.py` a cost
- `tests/golden/`: `make_pictures.py`, `test_pictures.py`, `test_make_pictures.py`, `test_block_means.py` and `pictures/` new; `make_docs_images.py` (two helpers made public);
  `diff_images.py` (looks in `docs/pictures`); `test_golden_shards.py`; the ten masters deleted
- `tests/examples/test_pictures.py` new, for `test_showpieces.py`; `test_look.py`; two data tests follow the move
- `tests/docs/test_pictures.py` new; `test_docs_images.py` knows the pictures too
- `tests/architecture/test_examples.py`, `test_picture_scripts.py` new
- `docs/pictures/` generated; `docs/showpieces.md` goes; `gallery.md`, `mkdocs.yml`, `docs/README.md`, `CONTRIBUTING.md`,
  `GLOSSARY.md`, notes that name a moved file, ADR 0115 and its row
- `.github/workflows/golden.yml`, `pyproject.toml` (the mark, ty's root), `docs/runbooks/performance.md`

## Files to leave alone

- `src/`. The other examples, `docs/images/` but its `showpieces/`, every other master, and every budget there is.
- The ten scripts' own lines, but the path in each docstring's command.

## Test plan

- The reader: a good family file, and each way of being wrong, on text in a temporary directory.
- The demonstration: a family of one tiny picture in a temporary directory, painted, shown small, put on its pages and pinned; then its script
  changes and the pin fails.
- The measure: a shift of a pixel and ink 2% stronger fail it; the last bit of the paint passes.
- The gallery: files, entries, pages, nav, budgets and thumbnails agree.
- The showpieces' pixels: each committed file decoded before and after the move, and a fresh paint of each from its new place.

## Decisions

- The showpieces move because they have not been released: no published link names them.
- The five new families have their files, with an opening paragraph, and no picture. A family with none has no page and no line in the nav.
