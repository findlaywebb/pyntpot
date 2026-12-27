# 037: plan

## Approach

`ink` only. ADR 0116 records the public names. The brush is a second kind, not a change to `Brush`: a `Brush` is
a row of bristles held at one width, a `Tuft` changes shape as it goes. It was prototyped and set beside the
scans before this plan; every constant below comes from there.

`Sheet.scale` (031) is in. The pigments wait for 031's `Pigment.covers`: without it `nearest` would answer with a soot for a
dark colour, and `paint_drawing` asks it. It does not need 027: the wet solver is handed arrays.

### Scale

Handed a sheet, positions and arrays are render pixels, lengths (`*_px`) are full-size, and the function multiplies them by
`sheet.scale`. With no sheet, work at full size, then multiply the points by the scale. So:

- `brush_mark` and `lay_strokes` have a sheet: they read a stroke's points as render pixels and its lengths as full-size.
- A function that makes strokes has none: it works wholly at full size, gaps, ticks and dots included.
- **`BrushStroke.scaled(k)`** carries a full-size stroke onto a proof. It multiplies the points and nothing else.

Inside, a stroke is worked at full size: its points are divided by the scale, the hand, the hairs and all their noise are found
there, and only the marking multiplies by it. Each noise is a lattice sized by the stroke's length and width at full
size, drawn whole and then read where it is needed, so a proof with a third of the samples reads the same draws.

### 1. The records, `tuft.py`

All frozen and keyword-only.

- **`Tuft(width_px, length=1.1, split=0.35, grain=0.55)`**. `width_px`: the mark's width at a pressure of 1.
  `length`: how far the tip trails the hand at that pressure, in widths. `split`: 0 a new brush that closes to
  a point, 1 an old one whose hairs stand apart. `grain`: the tooth's share, against the hairs', in where a dry stroke breaks.
- **`Dip(ink=0.93, belly=None, edge=0.0, wet=1.0, carry=26.0, ends=0.0)`**. `ink` is the density at the tip and
  `belly` at the root of the hairs (`None`: the same). `edge`, -1 to 1: more on the right of travel or the left.
  `wet`, 0 to 1. `carry`: the widths it goes before it is dry. `ends`: the tone where it lands and leaves, paler under 0 and pooled over it.
- **`BrushStroke(points, tuft, dip, press=1.0, lean=0.0, speed=0.4, hidden=(False, False), seed=0)`**. `press`, `lean` and
  `speed` are each a number, a row of values spread evenly over the stroke, or `(place, value)` pairs with
  the places rising from 0 to 1. `hidden`: the start, the end.
- **`BrushMark(*, box, ink, water)`**, keyword-only, so that the two arrays cannot change places unseen. `box` is `(x0, y0, x1, y1)`
  in render pixels, clipped to the sheet, and both arrays are `float32` of its shape. **`ink` is an amount: 1 is full strength.
  `water` is a depth: about 1 is what a loaded brush leaves, 0 is where it did not touch.** This is the whole seam to 027, which
  crops and adapts for itself: whole-sheet arrays would be 69 MB a stroke at 2,400 by 3,600.

`__post_init__` refuses, by name: a width not over 0; a share outside 0 to 1, or `edge` outside -1 to 1; `lean`
outside -1 to 1; a pressure under 0 or over 1.3; fewer than two points; anything not finite; places that do not rise from 0 to 1.

### 2. The hand, `tuft_path.py`

`hand_path(stroke, scale) -> HandPath`: a private frozen record of positions, half widths, trail lengths and axis at steps of 0.6 full-size px.

- A centripetal Catmull-Rom curve through the points (`curves.spline` is uniform and loops at uneven spacing), evenly resampled.
  The values are read by a monotone cubic, so a pressure never overshoots its knots.
- The hand is not a plotter: pressure times `1 + 0.05 n(0.9 W) + 0.025 n(0.22 W)`; position moved across by
  `0.012 W n(1.7 W) + 0.25 n(14)` px. `n(c)` is a noise from -1 to 1 of cell `c`, `W` the width.
- Half width: `W / 2 * ((1 - o) p ** 0.9 + o p ** 0.2)`, `o = split (1 - 0.6 wet)`: a splayed brush keeps its width as it lifts.
  Never under 0.65 px while it touches. Trail: `0.8 length W p`.
- The axis from hand to tip is a tractrix: each step the tip is drawn straight toward the hand to the trail's
  length. So a turn dies away as `tan(a / 2) = tan(a0 / 2) exp(-s / trail)`, which is what the test holds it to. `lean` then turns the axis by up to a quarter turn.
- At a hidden end the trail is a fifth of its length, and grows to the whole over 0.6 W: the tip is tucked under the brush and only its
  round nose shows.

### 3. The hairs, `tuft_hairs.py`

A row of `max(1.7 W scale, 9)` hairs, at `q` from -1 to 1. A hair marks at `q` half widths across the axis and at
`1 - |q| ** 1.6` of the trail along it, so the row is a point trailing behind the hand and stands on edge when the brush leans.

- **Reach**, the share of the tooth a hair touches; over 1 floods it.
  `left = clip(wet (1 + 0.25 clump) - s / (carry W) (1 + 0.5 clump), 0, 1)`;
  `reach = 0.46 + 0.95 left + 0.30 (p - 0.6) - 0.34 speed (1 - 0.6 left) + 0.8 (1 - left) ** 1.4 hair`,
  less `0.55 |lean| (1 - 0.6 wet)` at the belly, and at most 1.3. `clump` is one draw a hair,
  0.5, 0.35 and 0.25 of noises with 7, 19 and 47 cells across the tuft. `streak` is 0.5, 0.45 and 0.3 of noises 1.7, 4 and 11 px
  wide and 1.6, 2.6 and 4 W long. `slow` has 11 cells across, 0.8 W long. `hair = 1.1 clump + 0.6 slow + 1.5 streak`.
- **Lifting**: each hair leaves the paper at its own pressure, 0.42 to 1.27 times `0.95 split (1 - 0.35 wet)`, over 0.1. That is what tears the end of a side stroke.
- **Parting**: hairs draw to the middle of their clump, of `5 + W / 9`, by up to 0.8 as the brush lifts and dries, opening and closing along the stroke.
- **Landing**: a hair starts up to 0.10 W late and stops up to 0.13 W early, so an end taken at full pressure is ragged.
- **Tone**: from `belly` at the edges to `ink` at the middle, by `1.15 (1 - |q|)`; times `1 + edge q`; times
  `1 + 0.1 slow + 0.1 cloud + 0.42 (1 - 0.6 wet) streak`; times `1 - 0.18` of how far it has run dry; times `1 + ends exp(-(e / 0.3 W) ** 2)`,
  `e` the distance to the nearer end.

### 4. The mark, `tuft_marking.py`

**`brush_mark(stroke, sheet, *, height=None) -> BrushMark`**. `height` is a paper's height spread evenly over 0 to 1, for a
paper other than the sheet. `None` reads the sheet's own: the rank of `unit(paper - blur(paper, 24)) + 0.8 unit(fine)`, `unit` being over its
own spread. `paper` alone is half broad clouds, which would turn a dry stroke on and off by the hand's breadth; `fine`, at 5 px, is
what gives the soft patches of 4 to 8 px. 029's `grain.tooth` is a pixel-sharp grain for a pen and is wrong here. Kept on the
sheet, as `_paper_on` keeps its copies. Set beside the scans on a real `Sheet` before anything is built on it.

Its random draws are keyed on the stroke's seed and `line_key(points / scale, 0.37)`, so two equal strokes in two places differ. The odd
grid keeps a point given to a tenth or a hundredth of a pixel off a rounding edge. `lay_strokes` counts strokes that repeat another exactly.

- Marked at twice the render size and averaged down. Each hair's reach goes in by its largest (`np.maximum.at`), its tone by its
  mean (`np.bincount`). In runs of at most a million samples, so the memory does not grow with the stroke.
- Where a hair lands and leaves, its whole footprint is filled, tip to nose, or a dot is a hollow triangle; also wherever the axis turns by more than half a pixel at the tip in a step.
- Tone smoothed over `0.8 + 0.02 W wet` px. Cover is `smoothstep((reach - (1 - h)) / 0.34 + 0.5)`, `h` the height drawn
  toward 0.5 by `grain`, inside the hairs' own
  outline, `(blur(reach > 0.3, 0.9) - 0.36) / 0.34`, which is what stops a loaded edge from being serrated by the tooth.
- `ink = tone * cover`; `water = cover * (0.2 + 0.8 wet)`, 0 where the cover is.

**`lay_strokes(dens, strokes, sheet, *, height=None, run_px=0.0) -> np.ndarray`**: a new density. At a `run_px` of 0 each
stroke is dry before the next, `1 - (1 - a)(1 - b)`. Over 0 they are wet together: one cover, their union, closed over gaps under
`run_px`, and one tone, their mean blurred by it. `dens` itself is dry, and is laid under them.

### As built

Where sections 1 to 4 and the code differ, the code is right, and these are the differences. `Tuft.grain` is 0.35 by default, since 0.55 broke a stroke into specks and the scrolls break in slivers.
A hidden end shows 0.35 of its trail and is round. A brush leaves less in front of the hand as it lifts, and lays less of its length as it leans, which took away a tick and a hook. `Dip.ends` is
measured from each hair's own mark. A proof's grid is 2, 3 or 4 cells to a pixel by its scale. The hairs are set down in `tuft_setting.py` on a `tuft_ground.py`, for many strokes at once. The plants are
in `ink_plants_kit.py` and the plum's flowers in `ink_plum_kit.py`, beside `ink_strokes_kit.py`, to keep each under 400 lines.

In section 7, `cut_block` takes `facet_px` and `finest_px` and no seed, since a knife's facets come from the outline. `wood_grain` and `bokashi` are in `wood_fields.py`. The grain, the baren
and the fibres are at 0.3, 0.12 and 0.35.

### 5. The strokes, `examples/pictures/ink_strokes_kit.py`

Not in the package: a painter retunes them as pictures need, with no snapshot or ADR to move. One is promoted at its third picture.
Each returns `list[BrushStroke]` at full size. Its random choices are keyed on the seed, its name and its own first point.

| Function | What it does |
| --- | --- |
| `bamboo_stem(joints, *, width_px, tone, seed=0)` | A stroke a segment, 1.04 W wide at its ends and 0.91 at the middle, stopping short of each joint, `ends=-0.5` |
| `bamboo_node(at, toward, *, width_px, tone, seed=0)` | The bar, thick at the ends and a third as wide at the middle, and a tick above each end. No two alike: each tick has its own size, slope and place, and one in five nodes lacks one |
| `bamboo_leaf(base, tip, *, width_px, tone, bend=0.0, seed=0)` | Pressed to its widest 0.36 to 0.5 along, then lifted to a hair |
| `bamboo_branch(points, *, width_px, tone, seed=0)` | A stroke between each two points, pressed at both ends |
| `orchid_leaf(points, *, width_px, tone, seed=0)` | Pressed and lifted twice, so the blade turns over |
| `plum_branch(points, *, width_px, tone, seed=0)` | Leaning 0.3, half dry, pressed at each turn |
| `plum_flower(at, toward, *, size_px, tone, view="front", seed=0)` | Five petals in space, turned to the eye; each a stroke or two, hidden behind the nearer ones; `view` is front, side, back or bud |
| `pine_needles(at, toward, *, count, width_px, tone, seed=0)` | A fan from one point, each needle pressed at its root |
| `axe_cut(start, end, *, width_px, tone, seed=0)` | A slab off the side of the brush, `lean=0.8`, `split=0.85`, `wet=0.55` |
| `hemp_fibre(points, *, width_px, tone, seed=0)` | One slack line, half dry |
| `raindrops(places, toward, *, size_px, tone, seed=0)` | A short stab at each place, pressed at its foot |
| `moss_dots(places, *, size_px, tone, seed=0)` | A dot at each place, wet or dry |
| `water_lines(box, *, rise_px, width_px, tone, gap_px, seed=0)` | Lines gathered into swells, with bare paper between |
| `water_line(points, *, rise_px, length_px, width_px, tone, seed=0)` | One line along the points that rises and falls, pressed at each crest |

### 6. Ink, `pigment_table.py`

`INK_PIGMENTS`, last in `PIGMENT_REGISTRY`, after 031's body colours. Each has a transparency of 0.5 or more, so it `covers` and
`nearest` still answers what it does today. The colours are chosen by eye beside the scans, not measured; codes are checked when they are written.

| Name | Colour | Transparency | What it is |
| --- | --- | --- | --- |
| `pine_soot` | `#23262b` | 0.50 | soot of burnt pine: matt, bluish when thin |
| `oil_soot` | `#231d19` | 0.50 | lamp soot of vegetable oil: warm, brown when thin |
| `cinnabar` | `#b5321f` | 0.70 | mercury sulphide in oil: a seal's paste |
| `azurite` | `#2f5c94` | 0.60 | ground copper carbonate, blue |
| `malachite` | `#4a8f72` | 0.65 | ground copper carbonate, green |

A registry name is also a value of the theme schema's enums, so `src/pyntpot/maps/themes/theme.schema.json` and
`docs/reference/theme.schema.json` are regenerated (`python -m support.theme_schema`), and the pages that count the pigments are changed: 031's list, `reference/pigment-gallery.md`,
`reference/cli.md`, `how-to/paint-an-svg-drawing.md`, `how-to/change-a-wash-colour.md`, and three docstrings.

`INK_TONES` in `ink_tones.py`, a read-only mapping: `clear` 0.08, `pale` 0.19, `heavy` 0.32, `thick` 0.52, `scorched` 0.93. Under Kubelka-Munk, which is
the default, an ink at half its density is already much darker than half way; these are the densities whose lightness steps evenly, measured at that transparency.

### 7. The block, `woodblock.py`

- **`cut_block(drawn, sheet, *, round_px=1.2, seed=0) -> np.ndarray`**: a mark as a knife leaves it, crisp, its corners just taken off.
- **`wood_grain(sheet, *, line_px=8.0, knots=1, angle=0.0, seed=0)`**, a field in 0 to 1: a plank's lines, all running one way, soft, unevenly spaced and bent round a knot.
- The prototype's block was too loud: an even speckle, and misses all of one small shape. Tone is to change slowly along the grain, gather a little at the block's edges, and miss seldom, in fibres of several lengths.
- **`bokashi(sheet, dark, pale, *, low=0.0, seed=0)`**, a field from 1 at the point `dark` to `low` at `pale`, streaked along the wiping.
- **`Impression(grain=None, grain_share=0.1, baren=0.1, fleck=0.35, shift_px=(0.0, 0.0))`**, frozen. **`print_block(block, sheet, *,
  tone=1.0, impression=None, seed=0) -> np.ndarray`**: a density. `tone` is a number or a field.
- **`emboss(base, block, sheet, *, depth=0.05) -> np.ndarray`**: the paper lit from the upper left where a bare block pressed it.

### 8. Gold and seals

- `gilding.py`: **`gold_leaf(sheet, *, leaf_px=420.0, rub=0.4, seed=0) -> np.ndarray`**, `(h, w, 3)`, for `composite` to paint over.
  Each square is laid by hand: 2% to 6% over its neighbour and turned by up to 1.5 degrees. Where two lie the gold is doubled, so a seam is a narrow band
  *brighter* than the leaf, with a torn edge, and never a dark ruled line. Rubbing shows the red ground, mostly along the seams.
- `sealing.py`: **`seal_face(figure, *, border=0.06, sunk=False)`** turns a figure's mask into a square face; **`seal(face, sheet, at, *, side_px, paste=0.75, seed=0)`**
  presses it, turned by up to a degree and a half, and gives a density for `cinnabar`. It leans to one side as it is pressed, so the
  wear lies there, and the paste is thick at the rim it was squeezed to.

## Files to touch

- New in `src/pyntpot/ink/`: `tuft.py`, `tuft_path.py`, `tuft_hairs.py`, `tuft_marking.py`, `ink_tones.py`, `woodblock.py`, `gilding.py`, `sealing.py`. `pigment_table.py`, `pigment_registry.py`, `sheet.py` (the kept tooth), `__init__.py`
- `tests/unit/ink/`: `test_tuft.py`, `test_tuft_path.py`, `test_tuft_hairs.py`, `test_tuft_marking.py`, `test_tuft_scale.py`, `test_ink_tones.py`, `test_woodblock.py`, `test_gilding.py`, `test_sealing.py`; rows in `test_pigment_registry.py`
- `docs/decisions/0116-chinese-and-japanese-ink.md` and its row; `docs/reference/ink.md`; `docs/explanation/references.md`; `GLOSSARY.md`; `public_surface.txt`; `tests/unit/test_public_api.py`
- Both theme schema files, and the pages that count pigments (section 6). `tests/benchmarks/`: 5,000 needles
- `examples/pictures/ink_strokes_kit.py` and `tests/examples/test_ink_strokes_kit.py`
- Stage 3: `examples/pictures/` scripts, `east_asian_kit.py`, `east-asian-ink.toml`, `fonts/` (subsets and their `OFL.txt`), a skill

## Files to leave alone

- `brush.py`, `stamping.py`, `tip.py`, `deposit.py`, `pad.py`: the bristle brush stays as it is, pixel for pixel.
- `washing.py`, `shallow_water.py`, and all of spec 027: water is the solver's.
- `letters/`, `maps/`.

## Lettering in the pictures

`Hand.cover`, one `Setting` a column, one character a line, columns stepping left. Faces from the google/fonts repository, all under the
Open Font License 1.1 with no reserved font name in the licence or the name table (checked 2026-12-27). Yuji Syuku, Boku and Mai hold every character of Wang Wei's
"Deer Park" in the traditional forms and of Basho's frog. Ma Shan Zheng, Zhi Mang Xing and Liu Jian Mao Cao hold only simplified
forms of five of the poem's characters, so they do not set it. A missing character is drawn as nothing, with no error, so the kit checks each text against the font first.

## Test plan

Each fails without the code it covers.

- Records: every refusal, by the field's name; `scaled` moves the points and no length; the box and its arrays agree at a sheet's edge and off it.
- Path: the turn against the tractrix's closed form, within 2%; a pressure between two knots stays between them; a hidden entry's mark passes the start by no more than 0.4 W.
- Width: at pressures of 0.25, 0.5 and 1, within 8% of the formula; a leaf's last twentieth is under a fifth of its widest.
- Lean: at 1 the mark is wider than 0.7 of the trail; with a dry brush the belly's half has more bare paper than the tip's, and at -1 the other half has.
- Dry: bare paper inside the outline rises with the distance gone, and falls with `wet`; gaps are at least 3 times as long as wide at `grain=0`;
  what is bare follows the tooth more closely at `grain=1` than at 0. A wet stroke of 4 widths has none.
- Tone: `edge` darkens its own side and -`edge` the other; a paler belly pales the edges; `ends` under 0 pales the ends alone.
- `lay_strokes`: apart, the overlap is darker than either; with `run_px` it is not; the density handed in is unchanged; an order of two strokes that do not touch does not matter.
- Scale: a leaf, a stem, a dry branch, a node, a dot and a water line at 1/3, against the full-size mark averaged down: correlation over 0.9, area within 5%.
- Keys: equal strokes in two places differ; one repeated in `lay_strokes` differs from itself; a stroke's mark does not depend on the others.
- Each stroke function: stays within its points and width; the same seed repeats, another differs; for a leaf, where it is widest.
- `INK_TONES`: the five steps in lightness, on the default paper, within 15% of one another. `nearest` answers as before on a grid of colours.
- Block: no pooled rim; bare fibre rises with `fleck`; a shift moves the print and not the sheet; `bokashi` falls from `dark` to `pale`. `emboss` leaves flat paper as it was.
- Gold: an overlap is darker than a square; the tooth is what rubs through. Seal: a sunk face prints where a relief one does not; ink falls with `paste`.
- One pinned hash a function, as in `test_pinned_marks.py`. Mutation testing on the new modules.

## Order

1. Records, path, hairs and mark, looked at beside the scans on a real `Sheet`; the needle benchmark. 2. `lay_strokes`, `INK_TONES`, with exports, ADR,
surface and reference pages. 3. The pigments, when `covers` is in. 4. The strokes kit, when 032 is in. 5. Block, gold, seal. Each is a commit that passes its own tests. Stage 3 begins when 027 has merged, though the prints and dry pictures need not wait.

## Risks

- **The solver blurs what the hairs draw.** A dry stroke is laid with `lay_strokes`, over the dried wash, and never goes to the solver.
- **Cost.** In the prototype, on the shared machine, a leaf 90 px by 600 takes 0.1 to 0.25 s, a ring 175 px wide and some 2,600 long 1.2 to 2.7 s, 230 mixed strokes 4 to 10 s. A
  hundred strokes on a 2,400 by 3,600 sheet must stay under 20 s: only the mark's box is worked.
- **Many short strokes.** A pine has 6,000 needles, and one took 7.6 ms in the prototype, 45 s for the tree. The target was 2 ms, and past 3 `lay_strokes` was to mark short strokes in batches. It does: 1.5 ms of processor time each.

## Delegation

None. A plan reviewer before, one fresh-context diff review after.
