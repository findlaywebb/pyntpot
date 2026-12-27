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
has no width that answers to direction. Validated in `__post_init__`; a caller changes a field with `dataclasses.replace`.
Class methods `Pen.pointed(width_px)`, `Pen.ruling(width_px)`, `Pen.pencil(width_px)` and `Pen.crayon(width_px)` hold these values:

| Field | Says | pointed | ruling | pencil | crayon |
| --- | --- | --- | --- | --- | --- |
| `swell` | share of the width gained on the pull and lost on the push | 0.45 | 0 | 0.1 | 0 |
| `pull_deg` | the way the pen is pulled, y down | 65 | 65 | 65 | 65 |
| `vary` | slow change of the width | 0.14 | 0.09 | 0.18 | 0.12 |
| `blob` | width gained at the set-down | 0.35 | 0.45 | 0.05 | 0.05 |
| `lift_px` | length of the taper | 7 widths, 8.4 at least | 4 | 20 | 10 |
| `lift_to` | share of the width left where it lifts | 0.25 | 0.7 | 0.5 | 0.6 |
| `speed` | thinning over 60 px from either end | 0.18 | 0.06 | 0.1 | 0.05 |
| `ink` | density | 0.92 | 0.92 | 0.62 | 0.85 |
| `dip_px` | how far a load carries; 0 is always full | 1500 | 1500 | 0 | 0 |
| `drain` | share of the ink, and half that of the width, a load loses | 0.25 | 0.25 | 0 | 0 |
| `skip` | how readily it skips | 0.25 | 0.3 | 0 | 0 |
| `ragged_px` | how far the tooth moves an ink edge | 0.35 | 0.35 | 0 | 0 |
| `dry` | catches the tooth, and builds up | no | no | yes | yes |

### Scale

The run's one rule, which takes the place of the review's fourth point. Handed a sheet, positions and arrays are render pixels, lengths are at
full size, and the function multiplies them by `Sheet.scale` (spec 031). With no sheet, a function works at full size and its caller multiplies the points.
- `ink_lines`, `tint`, `engraved_border` and `hand_colour` read `sheet.scale`. There is no `Pen.scaled`.
- `ink_lines` works a pen out on the lines over the scale, so its noise is the same at every scale, and multiplies positions and widths as it lays them. With a
  brush it stamps `scaled_brush(brush, scale)`, keyed on the line over the scale. `scaled_brush` gives back its brush for a factor under 1; it is extended to scale it.
- `ruled`, `dashes`, `grid_lines`, `box_lines`, `brace`, `arrow`, `axis`, `scale_bar` and `leader` work at full size. `LabelledLines.scaled(k)` multiplies positions, and leaves a
  setting's size, which whoever writes it on a sheet multiplies. `stipple`'s spacing is in its tone's own pixels, as `hatch`'s is.
- `misfit` takes a mask and has noise of fixed sizes, so it takes `scale=1.0`.
- At a scale of 1 no pixel moves.

**`ink_lines(lines, brush: Brush | Pen, sheet, *, seed=0, widths=None)`**: the parameter keeps its name, so no
call breaks. A `Pen` goes to `pen_density` in `pen_inking.py`. All strokes are laid in one pass:

1. `pen_path.py` resamples every line at once, 1 px a step (1.5 from a width of 4), by one
   `np.interp` over a running length with a gap between lines. The taper takes at most 0.45 of the stroke.
   Blob, taper, speed and swell come in over the first two widths of a stroke's length, by `min(length / (2 * width), 1)`, so a line of no
   length is a dot, a disc of the pen's full width, with every pen. A `Brush` lays nothing for a path under 2.5 px: `ink_lines` says so.
   Each line gets a 64-bit key from its first, last and middle point, rounded to a pixel, mixed as
   `uniform_at` mixes; a repeat is told apart by its count.
2. Width, ink and dryness along each stroke are lattice noise read through `uniform_at(seed, key + cell)`, so no
   stroke needs a generator. Cells 38 and 9 px for width, 22 for ink, 85 and 19 for dryness.
3. Each step is a short segment with a radius at each end. Pixels within reach are found in blocks of one
   window size and take the distance to the segment. Measured on a sheet 2000 px a side: 20,000 strokes of 6 px in 0.7 s, 2000 of 300 px
   in 1.4 s; stamping a disc a step took 1.5 and 7.4. Ink keeps the most any segment gives a pixel
   (`np.maximum.at`), so a crossing is no blacker. A dry pen adds (`np.add.at`), so a second pass is. To keep a stroke from darkening against
   itself, a segment gives a pixel the length of itself that lies within the pen's radius of it, over the pen's width. Summed over a stroke that is
   the chord the pen passes over the pixel, whatever the step. Where a stroke is under two widths long, a dot makes up the rest.
4. The tooth is `grain.py`'s isotropic field, keyed by the sheet's seed, with 0.45 of `sheet.paper`'s own fine part.
   It moves an ink edge by up to `ragged_px` and opens skips where the stroke is dry; a line over 1.5 px skips less.
   A dry pen marks where the pressure is over the tooth's rank.

The load runs on from stroke to stroke in the order given, because a pen's does; the pen is dipped between strokes, never in one. So a stroke's *path, width
and skips* depend on the seed and the stroke alone, and how full it is does not; with `dip_px=0` taking a
stroke out changes nothing outside it. Both are said in the docstring and tested.

### Lines against a straightedge, and broken lines (`ink`, `drawn_lines.py`)

The freehand version of a line is spec 030's: `redraw_line(line, how, *, seed)`, with a sway, a tremor and pulls in its
`Looseness` record. The two specs agreed it, so that there is one. Nothing in `src/` here calls it: a caller hands its
strokes to `ink_lines`. Only the example and the how-to need it, so those two are built after 030 is merged.

- **`ruled(lines, *, over_px=2.0, slack_px=0.35, seed=0) -> list[np.ndarray]`**. One stroke for each straight run of each line. Its ends are
  moved along by about `over_px` either way and across by about `slack_px`, neither by more than 0.15 of the run, so a tick stays a tick; between them it strays by 0.28 px over 90 px and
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

- **`stipple(tone, *, spacing_px=(2.5, 12.0), seed=0) -> list[np.ndarray]`** in `stippling.py`: dots, each a line of one point, `(1, 2)`, as `ink_lines` takes
  and `hatch` returns. They are placed in random order, each kept if no
  placed point is nearer than the spacing where it lies. The spacing is `near / sqrt(tone)`, no more than `far`, so the dots
  number in proportion to the tone (within 4% from 0.1 to 1, measured; 21,000 dots placed in 0.75 s). Six starts are tried for each
  square of `near`, thinned to the local spacing first. `ink_lines(dots, pen, sheet)` inks them. It finds near points as `hatch` does:
  `_Placed` moves from `hatching.py` to `placed_points.py` as `PlacedPoints`, unchanged, and its test's import with it.
- **`tint(tone, sheet, *, kind="crayon", grain_px=None, angle=0.5, seed=0) -> np.ndarray`** in `tinting.py`. `TintKind` is
  `Literal["crayon", "stipple", "ruled", "mezzotint"]`, exported. `grain_px` is the grain's size, the dots' pitch,
  the rules' spacing or the burr's size; None is 1.1, 2.6, 4 and 1.4. Crayon and mezzotint are a field: the tone
  against the grain's rank, eased. The crayon's has two scales, as Nightingale's blue has: dots of about a pixel, inside soft clouds 15 to 40 px
  across; and it thins along `angle`, over the extent of the tone, as the hand tires, so a caller tints one wedge a call. It is set against the scan by
  its mean and its spread at each scale. Stipple is `stipple`, its dots wider where it is darker, and ruled is parallel lines cut to the tone
  and as wide as it asks. Both are laid with a `Pen` through `pen_density`. Work is done inside the tone's own box.
- **`misfit(cover, *, miss_px=3.0, shift_px=(0.0, 0.0), scale=1.0, seed=0) -> np.ndarray`** in `hand_colouring.py`: the mask read
  bilinearly at places moved by noise of 120 and 26 px, at most `miss_px` across and as much down, plus a shift of the whole.
- **`hand_colour(cover, sheet, *, body=0.35, miss_px=3.0, runs=math.pi / 2, seed=0) -> np.ndarray`**: `wash` of the misfit, its body from
  0.8 to 1.2 of `body` along the angle `runs`. A caller who wants other wash settings calls `misfit` and `wash`.

`grain.py` (not exported): white noise through a small Gaussian, less a wider blur, over its own spread; and its rank by a
logistic curve. `value_noise` is not used: at 2 px its lattice shows as square blocks (seen on the prototype).

### Axes, scale bars and leaders (`letters`, `labelled_lines.py`)

- **`LabelledLines(rules, ticks, fill, words)`**, frozen: the long lines, the ticks, and the strokes that fill a bar, each a list of lines, because
  each wants its own pen; and the settings. Its `lines` property is the first three joined.
- **`TickStyle(*, side=1, tick_px=8.0, gap_px=None, turned="level")`**, frozen: a record, because `axis` would have eight arguments. `side` is 1 for the
  right of the way the path runs, y down, and -1 for the left. `gap_px` is from the tick's end to the label; None is 0.35 of the type size.
- **`axis(labels, along, words, *, ticks_at=None, style=None) -> LabelledLines`**. `labels` are pairs of a distance along the path and a text.
  `ticks_at` is where the ticks are; None is at every label with a text. So names between month boundaries are labels at the middles and ticks at
  the boundaries. A label with no text is a small tick, 0.55 as long, either way. A distance off the path is refused.
  `words` is a type size, or a `Setting` used as a pattern: its text, place and align are
  replaced and everything else is kept, so a face that spec 028 adds to it is carried. `turned` is `Turned`,
  `Literal["level", "along", "across"]`, exported: level with the page, along the axis (Nightingale's months), or
  across it (Minard's numbers). A turned label is never upside down: it reads left to right, or up the page where it is upright, so on the lower half
  of an arc it is turned about. A level label's baseline is `0.7 * size * (1 + n_y) / 2` below its anchor point, `n` being the tick's direction,
  and it is aligned by `n_x` at 0.4: this is what puts it level with its tick on every side.
  The 0.7 stands in for the height of a figure. Spec 028 plans `measure_setting(setting)`, which gives a setting's width and the height of its
  tallest ink; once both specs are merged it takes the 0.7's place (its name is provisional until 028 is reviewed).
- **`scale_bar(labels, at, words, *, ticks_at=None, height_px=6.0, style=None) -> LabelledLines`**: `labels` and `ticks_at` as in `axis`, so "1 km" can sit
  between two ticks; two rails from the first tick to the last, and every other cell between ticks filled with strokes 0.8 px apart.
- **`leader(words, to, *, gap_px=5.0, bend_px=0.0) -> LabelledLines`**: `words` as it is, and a line from its near side to `to`.

### Short strokes (`ink`, `stamping_batch.py`, #284)

`stamp_many(acc, strokes, brush, aux)` lays strokes of any length to the bit as `stamp` in a loop does. It holds strokes until
they come to about 260,000 samples, works them out in groups, and lays them all in the order given.
- Each stroke keeps its own generator, drawn from in today's order. That is the floor: 53 microseconds, measured.
- Strokes whose lengths are within 1.3 of each other are worked as one array, each padded with its own last sample. Only a mean
  or a spread depends on how many samples there are, and those are taken over each stroke's own.
- The splat is one `np.add.at` over all of them, laid end to end in stroke order, corner by corner, blots in place.

Measured: `fbm1` in a batch is bit-equal at 1, 6 and 26 rows, and falls from about 160 to 24 microseconds; the splat is bit-equal and
falls from 141 to 3.

Built, it takes this share of the loop's time, both measured in one process on a busy machine:

| Strokes | A pen (`MAJ6-e`, 2 px) | A brush of 26 bristles (`RIV1-a`, 3 px) |
| --- | --- | --- |
| 6 px | 0.10 | 0.16 |
| 6 to 60 px | 0.28 | 0.54 |
| 60 px | 0.30 | 0.59 |

At 6 px most of what is left is each stroke's own key, generator and resampling. At 60 px it is arithmetic on the samples.

## Files to touch

- new in `src/pyntpot/ink/`: `pen.py`, `pen_path.py`, `pen_inking.py`, `grain.py`, `drawn_lines.py`, `frame_lines.py`,
  `tinting.py`, `stippling.py`, `placed_points.py`, `hand_colouring.py`, `stamping_batch.py`; new in `src/pyntpot/letters/`: `labelled_lines.py`
- `ink/line_inking.py`; `ink/brush.py` (`scaled_brush` for a factor under 1); `ink/hatching.py` (the move of `_Placed` only); `ink/__init__.py` and `letters/__init__.py` (exports and docstrings)
- new tests of the same names in `tests/unit/ink/` and `tests/unit/letters/`; `tests/property/test_stamping_batch.py`;
  `tests/benchmarks/test_ink.py`; `tests/unit/test_public_api.py`; `tests/architecture/public_surface.txt`
- `docs/decisions/0112-draughtsmans-lines.md` and its row; `docs/reference/ink.md`, `docs/reference/letters.md`; `GLOSSARY.md` and
  the generated glossary; `docs/how-to/draw-a-chart-by-hand.md`, its index row and `mkdocs.yml`
- `examples/hand_drawn_chart.py`, with one docs image: `tests/support/docs_images_029.py`, `docs_images.py`, `docs_budgets.py`. The chart is
  the hours of day and of dark at Ambleside through a year, from `sky_positions.py`: two lines that cross
  twice, as Playfair's do, and no invented figure.
- delete `docs/features/letters-axes-and-scale-bars.md` and, if the target is met, `docs/issues/ink-cost-of-short-strokes.md`

## Files to leave alone

- `stamping.py`, `deposit.py`, `tip.py`, `pad.py`: read, never changed. `stamping_batch.py` calls what it can of them.
- `textures.py`, `washing.py`: used as they are. `washing.py` is spec 027's.
- Everything spec 030 adds, `redraw_line` among it.
- `letters/setting.py`, `hand.py`, `nib.py`: spec 028's. Everything in `maps`.
- The four showpieces: using `axis` in them would move their docs images by up to half a pixel.

## Test plan

- Pen: a dot of 3 px has the area of its disc within a tenth with every pen, and nothing with a brush; at half the scale the same strokes at
  half the width; a dry stroke is as dark at any step and no
  darker for being bent; a line pulled down is wider than one pushed up, by the swell; the start is wider than the middle and the end narrower;
  the summed density of a plain line is its length times its width within 5%, at 0.8, 1.5, 4 and 8 px; a crossing in ink is no darker than
  its lines, in pencil it is; at 45 degrees a line is as wide as at 0; no line is a bare density; a line off the sheet lays nothing and
  raises nothing; `dip_px=0` and a stroke taken out; a repeated line is a second stroke; `widths`; refusals.
- Drawn lines: a tick of 4.4 px keeps its length within 0.3 of it; a ruled line strays from the straight by no more than the stated sum, and its ends by no more than three times `over_px`; dots number
  the length over the gap; an odd pattern, a start and `vary=0` are pinned literals; a line is the same whichever others are given; the seed repeats.
- Stipple: no two points are nearer than the spacing where the later one lies; the count follows the tone within a tenth; none where the tone is 0.
- Geometry: pinned literals.
- Tints: mean cover rises with tone for every kind; nothing where the tone is 0; the crayon's autocorrelation at 2 px is the same along
  the axes and the diagonal within a tenth, which `value_noise` fails.
- `misfit`: no edge moves more than the stated bound; `miss_px=0` and no shift give the mask back; the area holds within a few parts in a hundred.
- `axis`: months between ticks; the gap; a label round the foot of an arc is upright; a bare size; pinned places on a flat, an upright and a round axis; the four showpieces' label places as literals, within 2 px; every other field
  of the pattern is carried, shown by a `Setting` with all its fields set.
- Batch: a property test against the loop written out in the test, bits compared, over one brush of each treatment, strokes on
  and off the edge, repeats, too-short lines, widths, and long strokes among short.
- Speed is a benchmark, not a test that can fail on a busy machine; the numbers go in the PR and ADR 0112.

## Delegation

None but the gates.

## Stages

Each lands with its exports, surface snapshot, tests, reference and glossary, and is merged by itself.

- **a**: `Pen`, `ruled`, `dashes`, `stipple`, `axis`, `scale_bar`, `leader`, the plain geometry.
- **b**: `tint`, `misfit`, `hand_colour`, `engraved_border`. Stages a and b go to the picture specs together.
- **c**: `stamp_many` (#284).
- **d**: the example, its docs image and the how-to, after spec 030. The how-to shows white lines once, as `resist` over `ink_lines`.

## Decisions

- Nothing in `labelled_lines.py` writes or paints a word. In spec 028's plan a setting that names a face is painted by a function of its own and
  `Hand.write` refuses it, so only the caller can know which to call.
- One `ink_lines` for a brush and a pen, not two functions: a caller tries one tool and then the other.
- The hand is apart from the pen: the same pen rules a grid and draws a curve, and the same `redraw_line` serves an SVG's lines.
- `Pen` has no colour, as `Brush` has none.
- #283's note asks that the four scripts use `axis`. They do not here, because no docs image may move; the test holds
  their label places instead, and the pictures' own specs repaint them.
