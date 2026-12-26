# 021: plan

A scaffold commit by the main session, then four slices with disjoint files, each in its own worktree,
then one integration by the main session.

**Scaffold (done before the slices start).** This spec; the four registry modules
`tests/support/docs_images_021{a,b,c,d}.py`, wired in, with their shares; `examples/map_stages.py`
and its two images, `explanation/map-stages.webp` and `explanation/map-plates.webp`, registered and in the
gallery. A page that shows one captions it ``*Painted by `examples/map_stages.py` (figure stages).*``, or
`plates`, with any sentence after. A slice first checks that `examples/map_stages.py` exists in its
worktree; if not, it resets its own worktree to the commit its brief names.

## Rules for every slice

- The standard is `docs/how-to/write-a-theme.md` with `examples/how_to_theme.py`; the docs image contract
  is in `tests/support/docs_images.py`. New figures come from `examples/` scripts, by a new `figure=` on
  the page's own script where its `main` already fits the contract (keywords in, one `Path` out) and its
  default output does not change; else a new script. The `opening_*.py` scripts do not change at all.
- A slice registers its images in its own `tests/support/docs_images_021<slice>.py`, and edits neither
  `docs_images.py` nor `docs_budgets.py`. Its share is set there and is not raised.
- Nothing is added to `examples/themes/how-to/`: a test holds it to exactly what `how_to_theme.py`
  paints. A figure's fields are set in code.
- **A repair** keeps its image path, script and options where it can, and replaces the image and its
  master. If its options or labels must change, the slice edits that one entry where it is registered and
  hands back the new gallery caption.
- New tests go in new files. An existing test is changed only where the page or script it checks changes.
- A slice does **not** edit `docs/gallery.md`, `examples/README.md`, `tests/support/golden_shards.py`, or a
  page of another slice. It hands back the gallery entries (page, image, alt, caption), script rows and
  measured seconds.
- Map figures paint at a `display_px` near 450 unless a crop needs more. A figure costs under 40 s.
- Paint with `tests/golden/make_docs_images.py OUT NAME`, copy the image and its master in, **look at it**,
  and change the crop, base or values until it shows its point. If it will not, drop it and say so.
- 720 px wide, `page`, `webp-lossy` (or `webp-lossless` for pen and lettering), under 90 KB.
- No font is added. Focus places only. New scripts get one non-golden refusal or contract test and at most one golden test,
  as `tests/examples/test_how_to_theme.py`.

## Slice a: tutorials and front pages

Files: `docs/index.md`, `docs/tutorials/**`, `docs/releases/0.3.0.md`, their scripts.

1. The result of each `opening_*.py`, straight after its program, on the six Painting with Python pages.
2. `symmetry.md`: motif, mirrored, turned. `fractals.md`: one fern coloured by which map made each part,
   labelled. `pictures.md`: Derwentwater in four stages.
3. `first-map.md`: show `docs/images/explanation/map-stages.webp`.
4. Thumbnails from existing images on the tutorials' three index pages and `docs/index.md`.
5. `lay-a-wash.md`: reuse `explanation/wash-pool-sweep.webp`. `curves.md`: the spirograph picture moves to
   its own section. (`README.md` is left alone: its images load from the last tag.) Release notes: reuse `water-bridges`, `theme-themes` for the single bold map,
   `line-effects-presets` for `line-effects`, and `theme-pins`.
6. Errors: `fractals.md` (`Shape` and `LAST_BRUSHED` are in `tree_limbs.py`; what `1.60` changes);
   `first-map.md` (which lake is where); `vector-drawing.md` (the track's dashes, against the picture).

## Slice b: how-tos about what is on the map

1. `mark-a-stretch-of-the-route`: the page's spans, cropped; the four `intent` values in a grid, a cell each,
   because a map carries at most three spans. Its snippet's name stops repeating the landmark's, and
   `test_how_to_map_tasks.py` follows it.
2. `move-a-name`: Y Fenni before and after `wrap_cost`, cropped.
3. `letter-places-and-roads`, `choose-names-from-the-candidates`: before and after.
4. `pin-journal-notes`: the page's own two notes, reworded so that they sit clear.
5. `use-the-plates-in-another-tool`: show `docs/images/explanation/map-plates.webp`.
6. `letter-your-own-landmarks`: reuse `places/oxford.webp`, saying which theme allows four names; the
   command gains `--size 720`. `map-from-the-command-line`: its picture moves up to step 3.
7. Errors: `draw-your-own-map-from-vector-layers` (contours reach past `clip`: give the SVG its height and
   say so); `mark-a-stretch` (the log sample); `fetch-a-wider-area` (land can be missing too).

## Slice c: how-tos about how it looks

1. `use-another-font`: Patrick Hand by `centreline` and by `outline`, large and small. No other text font
   is in the repository, so the page says the pictures use the hand's own face.
2. `paint-an-svg-drawing`: reuse `svg-flat` and `svg-drawing`. `change-a-wash-colour`: the script's output,
   labelled. `paint-your-own-shapes`: plain, `stamp_along`, blooms; the snippet gains its `wprof`.
3. `get-another-variation`: three seeds on Ambleside, cropped to water and a name.
4. `add-or-remove-relief`: strengths on the fell without the route; contours at 100 m and 25 m, drawn by the script from
   `vector_layers`, since a painted map never shows them; the caption says so.
5. `letter-a-title-on-your-picture`: light and dark ink on light and dark. `paint-from-the-command-line`:
   one strip of the lettered words, and reuse of the sheets.
6. `draw-water-lines-and-bridges`: the second snippet. `change-the-card-size`: three widths.
   `change-the-route-ink`: the default beside the violet route (repairs `route-ink.webp`).
7. `case-light-or-shadow-a-line`: reuse `theme-unions`; `casing-sweep` moves to its step.
8. Error: seeds can move a name, because the placer reads the painted darkness (`src/pyntpot/maps/lettering/pipeline.py:169`); the
   page and `how_to_seeds.py`'s docstring both deny it. Write "can move"; `test_how_to_look.py` stays.

## Slice d: explanation and reference

1. (`map_stages.py` is in the scaffold.)
2. `the-painters-order.md`: a painting built up layer by layer by a new script (not
   `composition.py`, which a tutorial quotes), `map-stages`, `map-plates`, and reuse per section.
3. `how-the-wash-works.md`: backrun, bleed, separation and shallow water, off and on, the caption saying
   the values are exaggerated.
4. `reference/line-effects.md`: reuse the sweeps, presets, union and draw order. `reference/style-fields.md`:
   reuse per visual group, and new pictures for `roads` and `rivers`, `land_cover`, `ribbon_mult`.
   `cache-layout.md`: `map-plates`. `GLOSSARY.md`: absolute site links
   (`https://findlaywebb.github.io/pyntpot/...`) from visual terms to a picture's section, each anchor
   checked against a built site; then run its generator and commit what it writes.
5. Repairs: `nib-set-down`, `nib-angles`, `wash-granulation-sweep`; the text changes where a repair cannot
   show its claim.
6. Errors: `style-fields.md` (`hillshade_mode` and `sea_style` do not change the painted map);
   `cache-layout.md` (what `wash.webp` holds); `the-painters-order.md` (which plate holds rivers and roads);
   `wash_stages.py`'s docstring.

## Checks for a slice

`uv run pytest -m "not golden" tests/docs tests/architecture`, its own example tests, the exact golden
test of its own images, `uv run prek run --all-files` and `uv run --group docs mkdocs build --strict`.
Expected to fail in a slice, and nothing else: `test_gallery.py`'s every-registered-image test, naming
only the slice's own new images; and `test_captions.py`, only for `gallery.md` lines about an image the
slice repaired.

## Integration (main session)

Gallery, examples list (no test reads it), shard costs re-timed on a quiet machine, ADR if a golden moves, the four registries together, every new image
looked at again, the gate stack, and the exact golden run of every image added or repaired. `src/`, the
fixtures and all other images are left alone. Mutation testing does not apply.

## What changed on the way

- `how-to/brush-ids.webp` was added: the registered `brush-sheet.webp` is a different grid, not what
  `pyntpot sheet brushes` writes.
- `wash-granulation-sweep`'s rows are now the grain's strength, because the fibre rows could not show
  what was said of them.
- `nib-angles.webp` became lossy to stay inside its budget at the larger size.
- `fluid_modulate` fails on a sheet under 32 pixels a side: filed as #276, not fixed here.
- The how-tos' numbered steps are indented by four spaces, so the site numbers them.
