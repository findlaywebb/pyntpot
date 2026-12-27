# 029: plan

## Approach

Three steps that a caller puts together: plain geometry, the hand's version of it, the ink.
`ink_lines(ruled(grid_lines(box, xs, ys)), Pen.ruling(1.2), sheet)`. Lines are lists of `(n, 2)` arrays
throughout, as `hatch` returns and `ink_lines` takes. Marks go in `ink`. What returns a `Setting` goes in `letters`.

A prototype was drawn before this plan was written: the pen, ruled lines, plain dots and dashes, the tints, the misfit, and an axis level
and round an arc. Not drawn yet: the scale bar, brace, arrow, leader, labels across an axis, dash patterns, and the batch as a whole.
"Measured" below means on it, on the shared 4-core machine.

### The pen (`ink`)

**`Pen`**, frozen and keyword-only, in `pen.py`. It is not a `Brush`: a brush is a tip of bristles and
has no width that answers to direction. Fields, with the pointed pen's values:
`width_px`; `swell` 0.45 (share of the width gained on the pull, lost on the push); `pull_deg` 65 (the way
the pen is pulled, y down); `vary` 0.14 (slow change of width); `blob` 0.35 (width gained at the set-down);
`lift_px` 14, `lift_to` 0.25 (the taper, and the share of width left at its end); `speed` 0.18 (thinning
mid-stroke); `ink` 0.92 (density); `dip_px` 1500, `drain` 0.25 (how far a load carries, how much it loses);
`skip` 0.25; `ragged_px` 0.35; `dry` False. Validated in `__post_init__`.
Class methods `Pen.pointed(width_px)`, `Pen.ruling(width_px)`, `Pen.pencil(width_px)`, `Pen.crayon(width_px)`; a caller
changes a field with `dataclasses.replace`.

**`ink_lines(lines, brush: Brush | Pen, sheet, *, seed=0, widths=None)`**: the parameter keeps its name, so no
call breaks. A `Pen` goes to `pen_density` in `pen_inking.py`. All strokes are laid in one pass:

1. `pen_path.py` resamples every line at once, 1 px a step (1.5 from a width of 4), by one
   `np.interp` over a running length with a gap between lines. A line of no length is one dot.
   Each line gets a 64-bit key from its first, last and middle point, rounded to a pixel, mixed as
   `uniform_at` mixes; a repeat is told apart by its count.
2. Width, ink and dryness along each stroke are lattice noise read through `uniform_at(seed, key + cell)`, so no
   stroke needs a generator. Cells 38 and 9 px for width, 22 for ink, 85 and 19 for dryness.
3. Each step is a short segment with a radius at each end. Pixels within reach are found in blocks of one
   window size and take the distance to the segment. Measured on a sheet 2000 px a side: 20,000 strokes of 6 px in 0.7 s, 2000 of 300 px
   in 1.4 s; stamping a disc a step took 1.5 and 7.4. Ink keeps the most any segment gives a pixel
   (`np.maximum.at`), so a crossing is no blacker. A dry pen adds (`np.add.at`), so a second pass is.
4. The tooth is `grain.py`'s isotropic field, keyed by the sheet's seed, with 0.45 of `sheet.paper`'s own fine part.
   It moves an ink edge by up to `ragged_px` and opens skips where the stroke is dry; a line over 1.5 px skips less.
   A dry pen marks where the pressure is over the tooth's rank.

The load runs on from stroke to stroke in the order given, because a pen's does. So a stroke's *path, width
and skips* depend on the seed and the stroke alone, and how full it is does not; with `dip_px=0` taking a
stroke out changes nothing outside it. Both are said in the docstring and tested.

### Lines against a straightedge, and broken lines (`ink`, `drawn_lines.py`)

The freehand version of a line is spec 030's: `redraw_line(line, how, *, seed)`, with a sway, a tremor and pulls in its
`Looseness` record. The two specs agreed it, so that there is one. Nothing in `src/` here calls it: a caller hands its
strokes to `ink_lines`. Only the example and the how-to need it, so those two are built after 030 is merged.

- **`ruled(lines, *, over_px=2.0, slack_px=0.35, seed=0) -> list[np.ndarray]`**. One stroke for each straight run of each line. Its ends are
  moved along by about `over_px` either way and across by about `slack_px`; between them it strays by 0.28 px over 90 px and
  0.07 px over 11 px, from noise private to this module.
- **`dashes(lines, *, pattern_px=(0.0, 6.0), start_px=0.0, vary=0.1, seed=0) -> list[np.ndarray]`**. The pattern is dash, gap, dash, gap,
  repeated; one of an odd length is taken twice over, as SVG's `stroke-dasharray` is, and `start_px` is its
  `stroke-dashoffset`. A dash of 0 is a dot. `vary` is how far each length strays, as a share; 0 cuts to the pattern exactly.

Each line draws from `keyed_rng(seed, word, *line_key(line, 0.25))`, so a line is the same whichever others it is drawn with.

### Plain geometry (`ink`, `frame_lines.py`)

- **`grid_lines(box, xs, ys)`**, **`box_lines(box, inset_px=0.0)`** (four lines, each side its own),
  **`brace(start, end, depth_px)`**, **`arrow(line, head_px)`** (the line, then two barbs) `-> list[np.ndarray]`.
- **`engraved_border(box, sheet, *, heavy_px=5.4, fine_px=1.5, gap_px=6.0, seed=0) -> np.ndarray`**, a density.

### Tints and hand colouring (`ink`)

- **`stipple(tone, *, spacing_px=(2.5, 12.0), seed=0) -> np.ndarray`** in `stippling.py`: `(n, 2)` points, placed in random order, each kept if no
  placed point is nearer than the spacing where it lies. The spacing is `near / sqrt(tone)`, no more than `far`, so the dots
  number in proportion to the tone (within 4% from 0.1 to 1, measured; 21,000 dots placed in 0.75 s). Six starts are tried for each
  square of `near`, thinned to the local spacing first. `ink_lines(points[:, None], pen, sheet)` inks them. It finds near points as `hatch` does:
  `_Placed` moves from `hatching.py` to `placed_points.py` as `PlacedPoints`, unchanged, and its test's import with it.
- **`tint(tone, sheet, *, kind="crayon", grain_px=None, angle=0.5, seed=0) -> np.ndarray`** in `tinting.py`. `TintKind` is
  `Literal["crayon", "stipple", "ruled", "mezzotint"]`, exported. `grain_px` is the grain's size, the dots' pitch,
  the rules' spacing or the burr's size; None is 1.3, 4, 4 and 1.4. Crayon and mezzotint are a field: the tone
  against the grain's rank, eased. Stipple is `stipple` and ruled is parallel lines cut to the tone, both laid with a `Pen` through `pen_density`.
- **`misfit(cover, *, miss_px=3.0, shift_px=(0.0, 0.0), seed=0) -> np.ndarray`** in `hand_colouring.py`: the mask read
  bilinearly at places moved by noise of 120 and 26 px, about `miss_px` at most, plus a shift of the whole.
- **`hand_colour(cover, sheet, *, body=0.35, miss_px=3.0, runs=math.pi / 2, seed=0) -> np.ndarray`**: `wash` of the misfit, its body from
  0.8 to 1.2 of `body` along the angle `runs`. A caller who wants other wash settings calls `misfit` and `wash`.

`grain.py` (not exported): white noise through a small Gaussian, less a wider blur, over its own spread; and its rank by a
logistic curve. `value_noise` is not used: at 2 px its lattice shows as square blocks (seen on the prototype).

### Axes, scale bars and leaders (`letters`, `labelled_lines.py`)

- **`LabelledLines(lines: list[np.ndarray], words: list[Setting])`**, frozen.
- **`axis(ticks, along, words, *, side=1, tick_px=8.0, turned="level") -> LabelledLines`**. `ticks` are pairs of a distance along
  the path and a label; an empty label is a small tick, 0.55 as long. The first line is the axis itself, so
  `lines[1:]` is the ticks alone. `words` is a `Setting` used as a pattern: its text, place and align are
  replaced and everything else is kept, so a face that spec 028 adds to it is carried. `turned` is `Turned`,
  `Literal["level", "along", "across"]`, exported: level with the page, along the axis (Nightingale's months), or
  across it (Minard's numbers). A level label's baseline is `0.7 * size * (1 + n_y) / 2` below its anchor point, `n` being the tick's direction,
  and it is aligned by `n_x` at 0.4: this is what puts it level with its tick on every side.
  The 0.7 stands in for the height of a figure. Spec 028 plans `measure_setting(setting)`, which gives a setting's width and the height of its
  tallest ink; once both specs are merged it takes the 0.7's place (its name is provisional until 028 is reviewed).
- **`scale_bar(divisions, at, words, *, height_px=6.0, tick_px=5.0) -> LabelledLines`**: two rails, a tick and a label at
  each division, and every other cell filled with strokes 0.8 px apart.
- **`leader(words, to, *, gap_px=5.0, bend_px=0.0) -> LabelledLines`**: `words` as it is, and a line from its near side to `to`.

### Short strokes (`ink`, `stamping_batch.py`, #284)

`stamp_short(acc, lines, brush, rngs, aux, widths)` lays a run of short strokes to the bit as `stamp` in a loop does.
`ink_lines` gathers strokes in order, up to 256 of under 200 samples; a longer one ends the run and goes through `stamp`.
- Each stroke keeps its own generator, drawn from in today's order. That is the floor: 53 microseconds, measured.
- Strokes with the same number of samples (11 lengths in 2000 strokes, measured), then of the same tip, are worked as one array.
- The splat is one `np.add.at` over all of them, laid end to end in stroke order, corner by corner, blots in place.

Measured: `fbm1` in a batch is bit-equal at 1, 6 and 26 rows, and falls from about 160 to 24 microseconds; the splat is bit-equal and
falls from 141 to 3. The whole was not built, so a fifth of today's time is a target. If it is missed, the note
for #284 is rewritten with the new numbers, not deleted. If any step cannot be made bit-equal, it stays a loop.

## Files to touch

- new in `src/pyntpot/ink/`: `pen.py`, `pen_path.py`, `pen_inking.py`, `grain.py`, `drawn_lines.py`, `frame_lines.py`,
  `tinting.py`, `stippling.py`, `placed_points.py`, `hand_colouring.py`, `stamping_batch.py`; new in `src/pyntpot/letters/`: `labelled_lines.py`
- `ink/line_inking.py`; `ink/hatching.py` (the move of `_Placed` only); `ink/__init__.py` and `letters/__init__.py` (exports and docstrings)
- new tests of the same names in `tests/unit/ink/` and `tests/unit/letters/`; `tests/property/test_stamping_batch.py`;
  `tests/benchmarks/test_ink.py`; `tests/unit/test_public_api.py`; `tests/architecture/public_surface.txt`
- `docs/decisions/0112-draughtsmans-lines.md` and its row; `docs/reference/ink.md`, `docs/reference/letters.md`; `GLOSSARY.md` and
  the generated glossary; `docs/how-to/draw-a-chart-by-hand.md`, its index row and `mkdocs.yml`
- `examples/hand_drawn_chart.py`, with one docs image: `tests/support/docs_images_029.py`, `docs_images.py`, `docs_budgets.py`. The chart is
  the hours of day and of dark at Ambleside through a year, from `sky_positions.py`: two lines that cross
  twice, as Playfair's do, and no invented figure.
- delete `docs/features/letters-axes-and-scale-bars.md` and, if the target is met, `docs/issues/ink-cost-of-short-strokes.md`

## Files to leave alone

- `stamping.py`, `deposit.py`, `tip.py`, `brush.py`, `pad.py`: read, never changed. `stamping_batch.py` calls what it can of them.
- `textures.py`, `washing.py`: used as they are. `washing.py` is spec 027's.
- Everything spec 030 adds, `redraw_line` among it.
- `letters/setting.py`, `hand.py`, `nib.py`: spec 028's. Everything in `maps`.
- The four showpieces: using `axis` in them would move their docs images by up to half a pixel.

## Test plan

- Pen: a line pulled down is wider than one pushed up, by the swell; the start is wider than the middle and the end narrower;
  the summed density of a plain line is its length times its width within 5%, at 0.8, 1.5, 4 and 8 px; a crossing in ink is no darker than
  its lines, in pencil it is; at 45 degrees a line is as wide as at 0; no line is a bare density; a line off the sheet lays nothing and
  raises nothing; `dip_px=0` and a stroke taken out; a repeated line is a second stroke; `widths`; refusals.
- Drawn lines: a ruled line strays from the straight by no more than the stated sum, and its ends by no more than three times `over_px`; dots number
  the length over the gap; an odd pattern, a start and `vary=0` are pinned literals; a line is the same whichever others are given; the seed repeats.
- Stipple: no two points are nearer than the spacing where the later one lies; the count follows the tone within a tenth; none where the tone is 0.
- Geometry: pinned literals.
- Tints: mean cover rises with tone for every kind; nothing where the tone is 0; the crayon's autocorrelation at 2 px is the same along
  the axes and the diagonal within a tenth, which `value_noise` fails.
- `misfit`: no edge moves more than the stated bound; `miss_px=0` and no shift give the mask back; the area holds within a few parts in a hundred.
- `axis`: pinned places on a flat, an upright and a round axis; the four showpieces' label places as literals, within 2 px; every other field
  of the pattern is carried, shown by a `Setting` with all its fields set.
- Batch: a property test against the loop written out in the test, bits compared, over one brush of each treatment, strokes on
  and off the edge, repeats, too-short lines, widths, and long strokes among short.
- Speed is a benchmark, not a test that can fail on a busy machine; the numbers go in the PR and ADR 0112.

## Delegation

None but the gates.

## Decisions

- Nothing in `labelled_lines.py` writes or paints a word. In spec 028's plan a setting that names a face is painted by a function of its own and
  `Hand.write` refuses it, so only the caller can know which to call.
- One `ink_lines` for a brush and a pen, not two functions: a caller tries one tool and then the other.
- The hand is apart from the pen: the same pen rules a grid and draws a curve, and the same `redraw_line` serves an SVG's lines.
- `Pen` has no colour, as `Brush` has none.
- #283's note asks that the four scripts use `axis`. They do not here, because no docs image may move; the test holds
  their label places instead, and the pictures' own specs repaint them.
