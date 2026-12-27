# 031: plan

## Approach

`ink` first, then the two callers that must keep their pixels (`letters.reference_sheets`, the theme
schema), then the kit and the docs. ADR 0114 records the names. New modules are named unlike every function
they hold. Prototypes and the pictures judged at 1:1 were made in scratch beside a scan of a Whistler pastel
on brown paper; the numbers below are the ones that stood up.

### 1. `fluid_modulate` on a small sheet (#276), `washing.py`

`q = max(min(int(style.fluid_grid), min(h, w) // 8), 1)`, then `qh, qw = h // q, w // q`. A plate that works
today has 8 cells or more each way at `fluid_grid`, so its `q` and grid are unchanged. Tried from 1 by 1 to
200 by 130: finite everywhere, equal bits wherever it ran before.

### 2. `Sheet` gains `damp` and `scale` (#279, #280), `sheet.py`

```python
@dataclass(kw_only=True)
class Sheet:
    w: int
    h: int
    gran_px: float
    seed: int = 11
    fibre: float = 0.0
    fibre_stretch: float = 3.0
    fibre_angle: float = 0.42
    fibre_cell: float = 4.2
    damp: float = 1.0
    scale: float = 1.0
```

`__post_init__` refuses a `damp` that is not finite or is under 0, and a `scale` that is not finite or not
over 0.

- **`damp`.** Only `soften` reads it: `m = sheet.wet * sheet.damp`, and at 0 it returns the density clipped,
  with no blur. `settle` goes on reading `wet` as drawn, so the wash keeps its strength. Over 1 is allowed:
  `soften` clips.
- **`scale`.** 1.0 is the picture at full size; a proof is under 1. The full size is `(round(h / scale),
  round(w / scale))`.
- **The rule**, which ADR 0114 and the `Sheet` docstring state for every spec that adds a mark: *Handed a
  sheet, positions and arrays are render pixels, lengths are full-size, and the function multiplies them by
  `sheet.scale`. With no sheet, work at full size, then multiply the points by the scale.* `ink_lines` is
  handed a sheet and breaks it: its brush is in render pixels. Spec 029 closes that gap.
- **The fields.** A noise cell is never multiplied: it stays in full-size pixels, and the lattice is drawn for
  the full size. New `proof_noise.py` holds `proof_fbm(shape, full, cell, octaves, rng)` and
  `proof_fbm_aniso(shape, full, fibre, octaves, rng)`. They make the draws `fbm` and `fbm_aniso` make for the
  full-size plate, so every later field is the print's too, and give each pixel of the proof the mean of
  what it covers: enough samples to see the finest lattice, read row by row and column by column, which costs
  what drawing the lattice does. The mean is put on the scale of the field it averages by the range of its
  single pixels, so a proof's grain is as faint as the reduced print's. `Sheet` calls `fbm` at a scale of 1, so today's
  path is not touched. `Sheet._drawn(cell, octaves, rng)` is the one door to both, for `noise` and the pulp.
- Measured at 1500 by 1000 against 1/2, 1/4 and 1/5: all five fields and `noise()` correlate with the
  box-reduced originals at 1.00. Standard deviations at 1/5, proof and reduced print: `gran` 0.111 and 0.109,
  `fine` 0.126 and 0.107, `paper` 0.073 and 0.071. The proof's sheet takes 0.15 s, the full one 0.62.
- `w / scale` and `h / scale` should be whole: they are rounded, and a proof whose size rounds to another
  full size is painted on another sheet. The docstring says so.

What each caller multiplies by `k = sheet.scale`:

| Where | Lengths |
| --- | --- |
| `wash` | the edge's blur of 2.4, `rim_px`, `bleed_px` (the floor of 0.4 is a blur's and stays) |
| `flow_edge` | the width, its floor of 0.8 with it; the area is a share already |
| `soften` | 1.6 and 4.4 |
| `bloom` | the floors of 5.0 and 1.6; the radius is a share of the wash's area already |
| `wash_cells` | the distance is divided by `k`, the half pixel becomes `0.5 / k`, the last blur `1.0 * k`; the rest is then in full-size pixels |
| `charge` | `reach_px`, before anything reads it |
| `salt` | each crystal's radius |
| `pastel` | both blurs |
| `paper_plate` | the least worn width, 8.0; the grid's spacing when `display_px` is not given, its floor of 4 and its line, which under 1 pixel is fainter instead of narrower; the pulp's fibres, drawn in full-size pixels and then multiplied |

Each is written so that `k = 1.0` multiplies by one or adds what it added, in today's order. `fluid_grid`
stays: the solver's cells are the map's.

**Not the same on a proof:** `charge`, `salt` and `Blooms`. `charge` runs on a grid set by its reach in render pixels, so its fingers fall
elsewhere and a drop covers less: 0.5 to 1.1 of what it covers in the print is all that is claimed, at 1/5. A
crystal of salt and a bloom pick among the painted pixels, which a proof has others of; their number and size
hold. Each docstring says so.

### 3. Body colours (#281), `pigment_table.py`, `pigment_registry.py`

`BODY_PIGMENTS: tuple[Pigment, ...]`, third in `PIGMENT_REGISTRY`, after the ten tubes (not exported, as
`TUBE_PIGMENTS` is not):

| Name | Colour | Transparency | Code | What it is |
| --- | --- | --- | --- | --- |
| `chinese_white` | `#f4f5f2` | 0.80 | PW4 | zinc oxide, cool and half covering |
| `lead_white` | `#f3ecdd` | 0.90 | PW1 | basic lead carbonate, the warm white of old heightening |
| `titanium_white` | `#fbfaf6` | 0.95 | PW6 | the most opaque, for a star or a highlight |
| `naples_yellow` | `#ecd08c` | 0.92 | PY41 | lead antimonate |
| `blue_verditer` | `#a6cbd9` | 0.92 | PB30 | artificial copper carbonate, a pale greenish blue |
| `potters_pink` | `#dcaea6` | 0.92 | PR233 | chrome tin pink |

Codes checked on 2026-12-27 against the Color of Art Pigment Database, artiscreation.com, pages `white`,
`yellow`, `blue` and `red`, each of which lists the name under the code. The colours and
transparencies are chosen, not measured: no source gives them, and they were judged by eye on the prototype.
0.80 for the white is on purpose. Over `night`,
whose green is 45, its densities of 0.05, 0.15, 0.4 and 0.9 show 72, 109, 157 and 194: four clear steps. At
0.95 a density of 0.1 already hides over half.

- `Pigment.covers -> bool` (property): `transparency is not None and transparency >= 0.5`. No shipped
  pigment lies between 0.30 and 0.80.
- `PigmentRegistry.nearest` looks among the pigments that do not cover, and among all of them when every one
  does. So `"#ffffff"` is still `sand`.
- No new exported tables: `pigment("chinese_white")` is the lookup, and `[p for p in
  PIGMENT_REGISTRY.pigments if p.covers]` the list.
- `wash_rows(names=None)` takes the names that do not cover. A pigment that covers, when named, is laid on a
  full-strength `indigo` ground in its cells, or a white row on cream paper shows nothing.
- A theme that already names a pigment of its own `chinese_white` is refused from now on, as for any
  built-in name. The ADR says so.

### 4. Toned paper (#281), `style.py`, `paper.py`, new `paper_pulp.py`, new `toned_papers.py`

`PaperStyle` gains one field and one value, both inert by default:

- `paper_pulp: float = 0.0`: how strongly a sheet's pulp shows.
- `paper_edge: Literal["aged", "classic", "warm"]`: `"aged"` is an old sheet's, new `paper_ageing.py`,
  `age_edge(img, sheet, *, worn, tone)`. Patches move toward one tan (`#a08a6c`), so a cream sheet browns and a
  dark one fades: deeper in some stretches of the edge than others, at each corner by its own draw, and at three places
  the sheet was held by. The outermost few millimetres are rubbed paler in places. An even vignette reads as a photo filter at
  full size. Every length is a share of the shorter side. It has no foxing: rust does not show on dark paper.

`paper_pulp.py`: `lay_pulp(img, sheet, amount)`, in place, called before the edge when `paper_pulp > 0`. It
draws from `keyed_rng(sheet.seed, "pulp")`, so the sheet's generator is where it was. Its cells are
full-size pixels like any noise cell, and the fields come through `Sheet.noise(cell, octaves, rng)`.

- `grain = 0.45 (paper - 0.5) + 0.75 (speck - 0.5) + 0.45 (mottle - 0.5)`, `speck = fbm(1.7, 2)`, `mottle =
  fbm(9, 3)`. The image is multiplied by `1 + amount * grain` and has `0.05 * max(amount * grain, -0.1)`
  added, so a near-black sheet still shows its surface.
- Colour: red and blue are pushed apart by `amount / 3 * (fbm(3, 2) - 0.5)`.
- Fibres: 5,200 a full-size megapixel, length `3 + gamma(1.6, 3.2)` px, bent, half lighter and half darker,
  worked out in full-size pixels and then multiplied by the scale, drawn with bilinear weights through
  `np.bincount`, all at once. Lighter ones go toward `min(paper + 0.3,
  1)`, both by `amount`.

`toned_papers.py`: `PAPERS: dict[str, PaperStyle]`, exported. Keys and `paper_hex`: `buff #cdb995`, `brown
#806a5b`, `blue_grey #8b979c`, `night #262d42`, `black #23211f`, `cyanotype #1d4266`. Pulp 0.18 for `buff`,
0.30 for the middle two, 0.34 for the dark three; `paper_edge="aged"`, worn 0.30, vignette 0.34 for `buff`, 0.26
for the middle two and 0.17 for the dark three.

### 5. Pastel (#281), new `pastel_marks.py`

`pastel(cover, sheet, *, pressure: float | np.ndarray, rub: float | np.ndarray = 0.0, rub_angle: float =
0.5, seed: int = 0) -> np.ndarray`, a density for any pigment.

```
lie = even(tooth + 0.8 speck + 1.1 lump + 0.5 felt)                   # each about 0 with a spread of 1
touch = cover * pressure;  spread = 1.0 - 0.3 touch
thick = 2.2 touch ** 1.5 * exp(spread * lie - 0.3 spread ** 2)          # one hump of dust, a tail of full grains
thick = thick toward (smeared along rub_angle, into the hollows) by rub, less where the finger missed
thick = thick + 0.5 blur(thick, 3 px)                                 # dust
dens = (1 - exp(-thick)) ** 2.2                                       # a pigment that covers hides that share
```

The first design set a threshold on the tooth. Beside the Whistler it was a stencil: 31% of a middling tone in its
middle half, where the scan has 58 to 76%. This one has 53 to 56% at pressures of 0.2 to 0.5. `seed` takes the place of `dust`, so that two
colours laid over each other do not share their lumps.

`ranked(field)`, the share of a field lying under each value, comes out of `resist` into `noise.py` with the
same arithmetic. `pressure` and `rub` are checked by `checks.checked` and must not pass 1. A tone is
given by how much paper is covered, so a nebula or a moon handed in as `pressure` comes out in grains and
not as an airbrushed veil.

### 6. Fields (#282), new `field_shaping.py`, `nearest_seed.py`, `field_distances.py`

`field_shaping.py`, the kit's own arithmetic, bit for bit:

- `filled(shapes: Sequence[np.ndarray], *, w: int, h: int, holes: Sequence[np.ndarray] = ()) -> np.ndarray`.
  Pillow at three times the size, averaged. The shapes are a union however they are wound; `holes` are cut
  out after. A point that is not finite is refused.
- `blurred(field, radius_px) -> np.ndarray`: three running means each way in `float64`. Under half a pixel
  it is a copy (the kit went to a radius of 1 there; no showpiece asks for less than 1 at the sizes the docs
  paint, and `tasks.md` has the check).
- `ramp(field, low, high) -> np.ndarray`, `resized(field, *, w, h) -> np.ndarray`. `ramp` refuses `low ==
  high`.

`nearest_seed.py`: `nearest_seed(seeds: np.ndarray) -> tuple[np.ndarray, np.ndarray]`, the row and column of
the nearest True cell of each cell. Columns by `np.maximum.accumulate`; rows by the lower envelope of
parabolas (Felzenszwalb and Huttenlocher), a column at a time for every row at once. Exact against brute
force on random seeds. 0.12 s at 600 square, 0.3 at 1200, 1.6 at 3000. No seeds raises.

`field_distances.py`:

- `edge_distance(mask) -> np.ndarray`: the seeds are the pixels on both sides of where the mask crosses one
  half, so a blurred mask has an edge too. Each seed's true edge point lies `(a - 0.5) / slope` from its centre
  against the mask's gradient, the slope being the steeper side's, and the distance is measured to that. Over 0
  where the mask is 0.5 or more. A mask with no edge is refused. Measured: discs from crisp to 60 pixels soft
  within 0.65, 99 in 100 within 0.3; a ten-pointed star 1.05 and 0.96, at its tips. 2.4 s at 3000 square.
- `line_distances(line, *, w, h, closed=False) -> LineDistances`, a frozen record of `along` (pixels from
  the start) and `off` (over 0 to the right of the way the line runs on the plate, y down). The line is
  sampled each half pixel and the samples are the seeds; each pixel then steps along the samples to the
  nearest itself and is projected on its tangent. Within 0.25 but where two parts are as near. The part of a line
  off the plate counts toward `along` alone.
- `rise_angle(field, *, radius_px=2.0) -> np.ndarray`: `arctan2(down, right)` of the blurred field's
  gradient; NaN where it is flat. A quarter turn more follows the contours.

`chamfer_distance` and `noise.blur` are not touched: the map goldens are pinned to them.

### 7. The kit and the examples

- `painting_kit.py` imports `blurred`, `filled`, `ramp`, `resized` and drops its own, and keeps `depth`.
  `Page.blank(w, h, *, seed, tint="", damp=1.0, wet_share=1.0)`: `damp` goes to `Sheet`, `wet_share`
  multiplies `sheet.wet` as `damp` did. The ten scripts change `damp=` to `wet_share=`, and import the four
  from `pyntpot.ink`; `filled` and `resized` take `w=` and `h=`. No other line of them changes.
- `pigment_gallery.py` gains a figure `body`: the six over `night` at 0.05, 0.15, 0.4 and 0.9.
- New `examples/how_to_dark_paper.py`, the guide's script: a Moon in pastel on `night`, and the six papers, each with a
  moon in pastel and the six body colours as gouache and as stick.

## Files to touch

- `src/pyntpot/ink/`: `washing.py`, `sheet.py`, `noise.py`, `cell_washing.py`, `charging.py`, `textures.py`,
  `pigment_table.py`, `pigment_registry.py`, `style.py`, `paper.py`, `__init__.py`; new `paper_pulp.py`,
  `toned_papers.py`, `pastel_marks.py`, `field_shaping.py`, `nearest_seed.py`, `field_distances.py`
- `src/pyntpot/letters/reference_sheets.py` (which pigments by default, and the ground under a body colour)
- `src/pyntpot/maps/themes/theme.schema.json` and `docs/reference/theme.schema.json`, regenerated: six
  names, one field, one value
- `examples/painting_kit.py`, the ten showpieces (imports and one keyword), `pigment_gallery.py`, new
  `toned_papers.py`
- Tests: new `tests/unit/ink/test_fluid_small.py`, `test_sheet_damp.py`, `test_sheet_scale.py`,
  `test_body_colour.py`, `test_toned_papers.py`, `test_pastel_marks.py`, `test_field_shaping.py`,
  `test_field_distances.py`; rows added to `test_pigment_registry.py`,
  `tests/property/test_pigment_registry.py`, `test_reference_sheets.py`, `test_style_groups.py`,
  `test_public_api.py`, `tests/docs/test_reference_pages.py`; new `tests/support/docs_images_031.py`
- Docs: ADR 0114 and its row, `reference/ink.md`, `reference/pigments.md`, `reference/pigment-gallery.md`,
  `reference/style-fields.md`, `reference/cli.md` and the two how-tos that say "25 pigments", new
  `how-to/paint-light-on-dark-paper.md` with both figures, a passage on proofs in
  `how-to/paint-your-own-shapes.md`, a link from `explanation/how-the-wash-works.md`,
  `explanation/references.md` (`distance-transform`, `antialiased-distance`, each fetched first),
  `GLOSSARY.md` and the generated glossary, `tests/architecture/public_surface.txt`
- Deleted: `docs/issues/ink-fluid-pass-on-a-small-sheet.md` and the four `docs/features/ink-*.md` notes

## Files to leave alone

- `shallow_water.py`, `bloom.py`, `compositing.py`, `pad.py`, `brush*.py`, `hatching.py`, `line_inking.py`,
  `raster.py`: nothing here needs them.
- `maps/painter/`: no map sets a scale, a damp, a pulp or a body colour.
- `src/pyntpot/ink/` files that specs 027 and 029 add: this spec reads none of them.
- Every image under `docs/images/` and `tests/golden/` that exists.

## Test plan

Each fails without its change. Before `src/` is touched, `sha256` pins are taken from this commit for a wash
with each option, `wash_cells`, `charge`, `salt`, `resist`, a sheet's five fields with and without fibre,
`noise()`, three papers and the four kit functions; most are pinned already (`test_pinned_marks.py`,
`test_paper_exact.py`), and only the missing ones are added.

- **#276**: 1 by 1, 7 by 7, 24, 31 and 24 by 300 pixels run, stay finite and change something from 2 pixels
  up; 32, 40 and 33 by 47 equal pins.
- **#279**: at 0 a wash equals its unsoftened density; the edge's width grows from 0 through 1 to 3; the
  mean of a flat wash is the same; refusals.
- **#280**: the rim's width as a share of the picture at scales 1, 1/2, 1/4 and 1/5 (the issue's own table,
  now level); the 0.1 to 0.9 width of an edge, and its place along the edge, within a pixel; the field
  correlations; `wash_cells`, `charge` and `salt` each measured once at a half; a scale of 1.0 given equals
  none given; refusals.
- **#281**: the registry rows as literals; codes; `covers`; `nearest("#ffffff")` is `sand`; an all-covering
  registry still answers; each body colour over indigo; the default pigment sheet's names and pixels equal
  today's pin, a named body colour's row is lighter with strength; each paper's texture by standard
  deviation, fibres by count of outliers, its mean within 4 levels of its hex; `paper_pulp=0` draws nothing;
  `aged` pales a dark sheet and browns a cream one, unevenly, at the edge; the covered share of `pastel` at pressures 0, 0.25, 0.5, 0.75 and 1;
  it catches high paper first; a pressure field; refusals.
- **#282**: the four against pins from the kit; a hole; opposite windings; `edge_distance` against the exact
  disc, square and an empty corner; its sign; `nearest_seed` against brute force (Hypothesis, small grids);
  `line_distances` on a straight line, an L and a circle; `rise_angle` on a tilted plane and a flat one.
- The kit: `tests/examples/test_showpieces.py` as it stands, and one check run by hand: each of the ten
  painted at its docs width before and after, compared byte for byte.

Then `tests/architecture`, `tests/docs`, and mutation tests on the new and changed functions.

## Delegation

None but the gates. Order of commits: fluid; damp and scale; fields; body colours; paper; pastel; kit and
examples; docs. Each is green on its own.

## Decisions

- **`damp` and `scale` sit on the sheet, not on `WashOptions`.** They are true of the paper and the picture,
  and every mark that is handed the sheet then agrees.
- **Lengths in, times the scale.** The other way, a caller converting every length, is what the showpieces
  do with `k`, and it cannot reach the blurs in `soften` or the paper's fields.
- **A proof is a scale under 1, a print is 1.** Over 1 works, and magnifies the paper's grain with
  everything else, so a picture is designed at its print size.
- **Body colours stand in the one registry**, and `nearest` skips them, rather than in a second registry
  that `pigment()`, themes and the schema would each have to know.
- **Fibres and speckle as colour, not as light.** Relief under a raking light belongs to spec 027, and the
  two add.
- **A second blur beside `noise.blur`.** That one is `float32` with a radius of 0.95 of what it is asked
  for, and the goldens are pinned to it.
