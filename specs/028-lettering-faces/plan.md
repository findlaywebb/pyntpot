# 028: plan

## Approach

`letters` only. ADR 0111 records the change to the public surface. A prototype of all of it but the bend along a path
was painted and compared at 1:1 with Playfair 1786 and Nightingale 1858 before this was written; the numbers below are its numbers.

Period lettering is a second way of putting letters down, beside the nib. The nib runs along a letter's centre
line and is right for the print hand. An engraver's letter is its outline, so it is filled, and the ink is
then let into the paper. Nothing on the nib's way changes but #285's fix.

### Faces: new `faces.py`

`face_names() -> tuple[str, ...]` is public. `face_path(ref: str) -> Path` and `is_joined(ref: str) -> bool` are not
exported. A `ref` is empty (the print hand), a carried name, or a path. A `ref` with no suffix that is neither a
name nor a file is a `ValueError` with `did_you_mean`; one with a suffix is a path, so a missing file is
still the `OSError` the command line reports today.

| Name | Font | File | Joined | Licence |
| --- | --- | --- | --- | --- |
| `print-hand` | Patrick Hand | as it is | no | OFL, `LICENSE-FONT` |
| `engraver-roman` | Old Standard Regular | subset, 59 KB | no | OFL, no reserved name |
| `engraver-italic` | Old Standard Italic | subset, 67 KB | no | OFL, no reserved name |
| `copperplate` | Pinyon Script | subset, 65 KB | yes | OFL, no reserved name |
| `quick-cursive` | Herr Von Muellerhoff | whole, 47 KB | yes | OFL, name reserved, so not changed |
| `notebook-cursive` | Homemade Apple | whole, 110 KB | yes | Apache 2.0, not changed |

348 KB together. The fonts come from the Google Fonts repository, because the npm packages hold only woff2, which
needs a decoder the package does not have. The ADR holds the subset command, the source paths and each file's SHA-256.
IM Fell was the first candidate for the roman. It is left out: its name table reserves its name though its
`OFL.txt` does not, so it could only be carried whole (397 KB for two), and it is a seventeenth-century letter.

`Hand.__init__` opens `face_path(face.label_face)`. An empty `label_face` opens the file it opens today.

A misspelt face in a theme must be a theme problem with a line number, not a traceback out of `pyntpot map` (review, 3). `theme_checker.py` refuses a
`face.label_face` that `face_path` refuses, beside its rule for brush ids. `pyntpot letter --font` takes a name too, and its help says so.

### Kerning: new `kerning.py`

`Kerning(font: TTFont)` with `between(left: str, right: str) -> float`, glyph names in and em units out. It reads the
pair positioning of a `GPOS` `kern` feature (formats 1 and 2, through an extension lookup too), or a `kern`
table when there is no such feature. The first subtable that covers the left glyph and holds the pair answers. Reading it
here and not with Pillow's layout is deliberate: Pillow kerns through whichever layout library it was built with, so
the same text could be spaced differently on another machine.

### A run of glyphs: new `glyph_run.py`

`glyph_run(setting: Setting) -> GlyphRun`, not exported. `GlyphRun` is frozen: `glyphs`, a tuple of
`RunGlyph(contours: tuple[np.ndarray, ...], centre: float)`, and `width`, in pixels, baseline at 0 and y up.
It applies the kerning, `tracking`, `slant`, `small_caps` (a small letter becomes a capital at 0.78 of the size) and
`rise`. A character the font lacks is tried two ways: a near sign (prime, double prime, minus and fraction slash as a
straight quote, a straight double quote, an en dash and a slash), then its base letter with the font's own spacing accent
set over it, which is how `ŵ` is made in the two cursives. After that it is a `ValueError`.

`measure_setting(setting) -> tuple[float, float]` is public: the set width, and the height above the baseline of the
tallest ink in the setting's own text, so a caller may centre a figure on a tick. It takes a setting with an anchor or
with a path. The height leaves `rise` out: it is the letters' height, wherever they are lifted to. Spec 029 uses it.

### Wander: new `wander.py`

`wandered(run, size, seed, amount) -> tuple[RunGlyph, ...]` moves every point of a line by fields that are continuous along
it. This is what keeps joins closed: two touching letters are moved by the same amount where they touch, and
two of the same letter are not alike because the fields differ where they stand. Tried on three words in three faces: no join
opened, and in `quick-cursive` a near gap sometimes closed. The fonts themselves lift the pen between some letters. In em units, at `amount` 1:

| Field | Reach | Size |
| --- | --- | --- |
| baseline | 5.0 and 1.7 | 0.024, and half that |
| height | 1.1 | 0.055 |
| lean | 2.3 | 0.055 |
| pace along the line | 0.9 | 0.030 |
| shape, in both directions | 0.28 | 0.014 |

The fields are value noise over `uniform_at`, so a letter's draws depend on where it is and not on what follows. Contours are
first cut to steps of 0.05 em, so a straight stem can bend. `noise_along(seed, at, cell)` is shared with the ink.

### Inking: new `inking.py`

`InkingStyle`, frozen and keyword-only, with `ENGRAVED`, `PENNED` and `PENCILLED`. Its fields:

| Field | Engraved | Penned | Pencilled | Sets |
| --- | --- | --- | --- | --- |
| `ink` | `#2b211a` | `#4a2f1a` | `#46464a` | the colour, unless the setting names its own |
| `strength` | 0.95 | 0.88 | 0.92 | the most ink a pixel takes |
| `wander` | 0.22 | 1.0 | 1.0 | how unsteady the line is |
| `spread_px` | 0.21 | 0.30 | 0.28 | how far ink gains past a large letter's edge |
| `soft_px` | 0.50 | 0.60 | 0.60 | the blur of that edge |
| `rough_px` | 0.28 | 0.25 | 0.20 | how far the edge strays, less under 60 px |
| `swell` | 0.004 | 0.004 | 0.004 | how far a broad stroke's edge strays, in type sizes, over 40 px |
| `breaks` | 0.25 | 0.15 | 0 | how readily a large letter's hairline gives out |
| `mottle` | 0.16 | 0.14 | 0.10 | unevenness across a line |
| `starve` | 0.24 | 0 | 0 | ink thinning along a stem and at its edges, over 30 px |
| `dip_em` | 16 | 16 | 16 | how far a dip carries |
| `fade` | 0 | 0.42 | 0 | the share gone by the end of it |
| `rim` | 0 | 0.35 | 0 | the darker edge of a broad stroke |
| `hairline_fade` | 0 | 0.35 | 0 | how much paler a thin stroke is |
| `grain` | 0 | 0 | 0.80 | how far the paper's tooth gates it |
| `upstroke_lift` | 0 | 0 | 0.42 | how much lighter an upstroke is |

The weight of the specimen is approved. `spread_px` is set so that each of its lines lays the ink the prototype laid: the engraver's
captions within 5%, its paragraph within 3%, its titles within 9%, the pencil within 6%. The penned lines differ by up to 25%, since their dips fall
elsewhere. The whole specimen on a sheet at 1/5 lays the ink of the one at 1 within 0.3% a line.

`__post_init__` refuses a value outside its range. The copperplate title of the specimen is `PENNED` with
`wander=0.35`, `fade=0.2` and a black ink; the docs show that with `dataclasses.replace`.

### Ink in the paper: new `letter_ink.py`

`letter_ink(contours, line: InkedLine, sheet, inking) -> tuple[tuple[slice, slice], np.ndarray]`, not exported. It works in the
line's own window, cut to the sheet, and returns the window with its density. `InkedLine` holds the line's size, its
start and its seed.

1. **Samples.** `blur` rounds its radius `r` to a whole sample and does nothing under a sigma of 0.4, so the radius is chosen first:
   2 up to 48 px of full-size type, 1 above. The samples a render pixel are then the whole number nearest
   `sqrt(r * (r + 1)) / (soft_px * scale)`, 1 at the least, and the sigma used from there on is the blur's real one,
   `sqrt(r * (r + 1)) / samples`. At 1/5 that is 20 samples a pixel, on a window a 25th of the size: the work is the full-size work.
2. **The edge.** The filled letters are blurred and cut at a threshold that puts a straight edge `gain` pixels out,
   `gain = spread_px * (1 + 14 / size)`. The `14 / size` keeps a hairline of the engraver's roman on the paper at 14 px, where it is
   a third of a pixel wide. The gain is not one number over a line: a broad stroke's swells by `swell_px`, the edge moves by `rough_px`, and a
   hairline's gives out here and there by `breaks`, which leaves it ending in points.
3. **The tone**, on a grid near one sample a full-size pixel, then averaged down: rim, hairlines, mottle, dips, `starve`, and the
   pencil's grain. Noise is read at full-size places, so a proof has the noise of the print.
4. **An upstroke** is told from a downstroke by the direction of the ink itself (a structure tensor of the coverage):
   downstrokes are taken to stand near 68 degrees.
5. **A dip comes at the start of a word.** The pen is dipped where the next word would run past `dip_em`, never inside one.

### Laying it: new `inscription.py`

```python
def lettering_density(
    settings: Sequence[Setting], sheet: Sheet, inking: InkingStyle = ENGRAVED, *, seed: int = 0
) -> np.ndarray: ...  # (h, w) float32, 0 to 1, for `composite`


def inscribe(
    image: np.ndarray,
    settings: Sequence[Setting],
    sheet: Sheet,
    inking: InkingStyle = ENGRAVED,
    *,
    seed: int = 0,
) -> np.ndarray: ...  # a new image; the one passed in is not written into
```

`sheet` is the paper the image was painted on; its size must be the image's. Each
setting draws from a generator keyed by the seed, its text and its place (at full size, below), so adding one moves no other. An
`ink` of `"label"` is the inking's own colour, a `#rrggbb` is itself, and any other token is refused: those are
the map's. `backing_wash` is not read, as in `Hand.cover`.

A setting's `lines` are laid as `Hand` lays them: one row each, 1.06 of the size apart, aligned on the widest. `lettering_density` does the same;
`measure_setting` gives the widest row's width and the first row's height. A setting with no `face` is filled in the print hand, and the docstring says so. `paragraph` does not use them,
since it has a leading of its own.

Along a path, a joined face is bent point by point, so joins hold. Any other is turned letter by letter about its
centre, as an engraver sets it. The line is run on straight past its end when the text is longer. The prototype turned
each contour about its own centre, which tips the dot of an `i` off its stem; the build must use the glyph's.

### Scale

The run's rule: *handed a sheet, positions and arrays are render pixels, lengths are full-size, and the function
multiplies them by `sheet.scale`. With no sheet, work at full size, then multiply the points by the scale.* Here that means:

- **A `Setting` is geometry, all of it in render pixels: `size` as well as `anchor` and `path`.** The caller has already
  scaled the page it is placing words on. `slant`, `tracking` and `rise` are shares of the size and need nothing.
- **An `InkingStyle` is full-size.** `spread_px`, `soft_px`, and every pixel constant in `letter_ink.py` (the grain of flecks and
  pencil, the least cell of the ragged edge, the blur that finds a rim or an upstroke) are multiplied by `sheet.scale`.
- **What depends on how small the type is reads the full-size type, `size / sheet.scale`:** the `14 / size` of the gain, the blur's radius, and
  the sizes at which the rim, the starving and the grain come in.
- **`dip_em` is in type sizes, so it follows `size`** and is not multiplied again.
- **A setting's generator is keyed by its place at full size**, `floor(anchor / sheet.scale + 0.25)`, so one page is the same
  writing at any scale. Rounded in render pixels, as the prototype has it, another scale is another hand;
  rounded to the nearest, a centre on a half pixel falls either way (8% of places at 1/3 and 1/5).
- `measure_setting`, `mixed_line` and `paragraph` take no sheet and need none: they return render pixels for a setting in render pixels.
- The nib (#285) keeps its 40 in render pixels. The ink a stamp lays is spread over render pixels, so the same page at a larger scale
  goes pale sooner, and a limit in render pixels is what holds it.

**The proofs' defect (review, 1).** The prototype's blur was under its floor at 1/5 and the ink fell to a half or a fifth. The radius rule above is the cure,
and 1/2, 1/4 and 1/5 are in the tests.

Tried in the prototype on captions of 14 and 20 px and two cursives, painted at 2 and 3 times and brought down: following the sheet, the
ink laid is 0.91 to 1.18 of that at scale 1; not following it, 0.61 to 0.91.

`Sheet.scale` comes from spec 031, which is merged.

### Setting text: new `typesetting.py`

```python
def mixed_line(pieces: Sequence[Setting]) -> tuple[Setting, ...]: ...
def paragraph(
    pattern: Setting, width: float, *, leading: float = 1.3, hang: float = 0.0, indent: float = 0.0
) -> tuple[Setting, ...]: ...
```

Both take and return settings, so `dataclasses.replace` is the way to vary one and nothing new has to be learnt.
`mixed_line` reads the first piece's `anchor` and `align` as the whole line's and gives each piece its own `start` anchor. The docstring shows `replace(first, text=..., face=...)`,
so a later piece needs no anchor of its own, and says that a trailing space counts.
`paragraph` wraps the pattern's text to `width`, a newline starting a new paragraph, first baseline at the anchor. `leading` is in
type sizes, `hang` and `indent` in em; both are refused with an `align` other than `start`. A word wider than `width` is
set alone. Pieces with a path or `lines` are refused.

### `Setting`: three fields

`face: str = ""`, `small_caps: bool = False`, `rise: float = 0.0`. `Hand._set` raises a `ValueError` when any is
set: a hand writes in the face it was opened with. The message names `inscribe`. Ignoring the field would letter in the wrong face without a word.

Three ways to letter are then public, so the how-to has a table of which to use: `write_over` for the nib, `inscribe` for a filled face, `Hand.cover` for a wash.

### The two defects

- **#285.** A stamp lays `bristles * darkness` whatever the nib's width, so the ink thins as the nib widens: the core
  reads 1.0 to 39 render px, 0.95 at 57 and 0.65 at 90. `nib_brushes` multiplies `darkness` by
  `max(width / 40, 1)`. Tried: the median inked pixel of "Rydal" is 1.0 at 90, 190, 300 and 450 px; it was 1.0, 0.95, 0.75 and
  0.59. Painted after the fix, the 43 docs images of the 14 scripts that letter most match their pins exactly, and their widest
  nib is 28.2 render px (the social preview). The gallery's were worked out from its scripts' settings, not painted: the widest is
  20 (the title of `dark_hours.py`). `x * 1.0` is `x`, so they do not move.
- **#286.** `label_pen_width_px` and `label_leader_width_px` say "at `label_size_px`; a mark of another size is drawn in
  proportion", in the docstring, `style-fields.md` and both copies of the theme schema.

## Files to touch

- new `src/pyntpot/letters/`: `faces.py`, `kerning.py`, `glyph_run.py`, `wander.py`, `inking.py`, `letter_ink.py`, `inscription.py`, `typesetting.py`
- new `src/pyntpot/letters/fonts/`: the five `.ttf` files
- `src/pyntpot/letters/`: `setting.py` (three fields), `hand.py` (the face resolver, the refusal), `nib.py` (#285),
  `style.py` (docstrings), `font.py` (module docstring: no longer the only face), `__init__.py`
- new `LICENSE-FONT-OLD-STANDARD`, `LICENSE-FONT-PINYON-SCRIPT`, `LICENSE-FONT-HERR-VON-MUELLERHOFF`, `LICENSE-FONT-HOMEMADE-APPLE`;
  `pyproject.toml` (`license-files = ["LICENSE", "LICENSE-FONT*"]`); `README.md` (licence section)
- new `examples/period_lettering.py`: the specimen, plate and notebook, two docs images; `tests/support/docs_images_028.py`
  and its entries in `docs_images.py` and `docs_budgets.py`
- `docs/reference/letters.md`, `docs/reference/style-fields.md`, `docs/reference/theme.schema.json`,
  `src/pyntpot/maps/themes/theme.schema.json`, `docs/how-to/use-another-font.md`, `docs/how-to/letter-a-title-on-your-picture.md`,
  `docs/gallery.md`, `docs/explanation/references.md`
- `src/pyntpot/maps/theme_checker.py`, `src/pyntpot/maps/cli_letter.py`, `docs/reference/cli.md`, with `tests/unit/maps/test_theme_check.py` and `test_cli_pictures.py`
- `docs/decisions/0111-period-lettering.md`, `docs/decisions/README.md`, `GLOSSARY.md` (carried face, inking, small capitals), generated
  glossary, `tests/architecture/public_surface.txt`, `tests/unit/test_public_api.py`
- `docs/issues/letters-large-lettering-goes-pale.md` and `docs/issues/letters-pen-width-is-at-the-label-size.md`: deleted
- tests, below

## Files to leave alone

- `trace.py`, `skeleton.py`, `junction.py`, `spurs.py`, `pen_profile.py`, `grid_labels.py`: the nib's way is as it was.
- `font.py`'s code: `OutlineFont.glyph` still gives a gap for a missing character, which maps rely on.
- `ink/`: `Brush` and `stamp` stay. #285 is fixed where the pen is made, because a wide brush may be meant to be thin.
- `maps/`: only the schema's wording, the theme checker's face rule and `--font`'s help. `examples/painting_kit.py` and the showpieces: the picture agents choose to use this.

## Test plan

- **Faces:** the six names; each new face writes the characters the spec lists (parametrised, by face); `is_joined`; a
  misspelt name suggests the right one; a missing `.ttf` is still an `OSError`; a theme's misspelt face is a problem at its line; every `.ttf` in `fonts/` has a
  licence file that `license-files` matches, and one that reserves its name has its upstream SHA-256.
- **Kerning:** "AV" is closer than the advances in the roman and "nn" is not; pinned literals for one pair of each table format.
- **Run:** the width of a kerned word, pinned; a small capital is 0.78 of the capital; a raised letter's lowest point; `ŵ` in `quick-cursive` has
  the accent above the `w` and inside its width; an unwritable character names itself and the face; `measure_setting` gives the
  same height with a `rise` and without, and the same size for an anchor and a path.
- **Wander:** amount 0 returns the points it was given; two "e"s in one line differ; adding a word at the end moves no point before it;
  "minimum", "hollow" and "canina" in each joined face have no more pieces of ink wandered than as the font sets them, and no more along
  an arc. Counted on the outlines at 500 px, where a hairline is wider than a pixel; at 90 px hairlines break in the count and it proves nothing.
- **Ink:** the inked width of a straight 10 px bar, with the roughness off, grows by twice `spread_px * (1 + 14 / size)`, within 0.1 px, at 14 and 60 px and at a
  scale of 1, 1/2 and 1/5; a 0.35 px
  hairline at 14 px is over half as dark as a stem; pencil on a paper of two flat heights is darker on the high one; a stroke at
  68 degrees is darker than one at 20 in pencil and equal in ink; a pen line is paler before a dip than after it.
- **Inscribe:** the image is not written into; the seed repeats; removing one setting changes no pixel outside its window;
  a line half off the sheet is cut, one wholly off changes nothing; three `lines` are three rows at 1.06 of the size; refusals (sheet and image sizes, ink tokens).
- **Scale:** one page at `scale` 1/2, 1/4 and 1/5 lays the ink of the page at 1 within 15%, for each inking; the generator's key is the same at 1/3 and 1/5 for places on half pixels; on a sheet of scale 1 nothing is multiplied.
- **Setting text:** no row of a paragraph is wider than `width` unless it is one word; the words are all there in order; hang, indent and centring;
  a mixed line is centred on its anchor and its pieces do not overlap; refusals.
- **Defects:** the core density of a straight stroke at 90 render px is over 0.95, and at 39 px the brush's `darkness` is the
  one it had; the style reference and the docstring both say "at `label_size_px`".
- **Property:** `paragraph` for any words and width loses no word and its rows are the greedy ones.

## Delegation

None but the gates.

## Decisions

- **Settings in, settings out.** No `Run` or `Line` type: `Setting` with `replace` does the work, and spec 029's axes carry a face to every label
  without knowing of it.
- **`inscribe` takes the sheet, not `gran_px`.** Pencil has to sit on the paper that was painted, and a second
  sheet would be built for nothing.
- **Refuse, not ignore.** `Hand` refuses a face it would not write in, and a face refuses a character it does not have.
- **Presets are values, not a name lookup.** `dataclasses.replace(PENNED, wander=0.35)` needs no registry.

## Risks

- **Weight.** The source tree and the wheel both grow. The largest part, `notebook-cursive`, may be subset if that matters: its licence allows it.
- **Names along a tight curve.** A joined face is bent, so on a tight curve its letters are seen to bend. Looked at on arcs of 2, 3, 4, 6 and 10 times the
  size: it is seen under about 4. The docstring and the how-to say so.
- **Pencil in a fine face.** `quick-cursive` in pencil is faint below about 40 px in the prototype. `notebook-cursive` is the one for small pencil notes.
