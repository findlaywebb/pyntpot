# Mutation testing: spec 010a (S7)

Local, advisory (ADR 0012). mutmut 3.8.1 under pytest 9.2.0, from `work-010a` with the
repo's own `[tool.mutmut]` config, run under `prlimit --as=3500000000`. Mutation base
`fc4e4f55` (010's squash merge, named in tasks S0); the patterns came from
`tests/mutation/scope.py --base fc4e4f55`.

## Scope

- **Mutated:** `ink.plate_resize.rgba_image`, `shrunk_rgba`, `grown_bilinear`;
  `ink.io.save_rgba`; `letters.nib.nib_rgba` and `nib_plate`;
  `letters.image_lettering.letter_over`.
- **Dropped, moved not changed:** `letters.backing_wash.backing_wash`. `scope.py` lists it as
  new because S2 moved it to its own file; `git diff -M` shows the body unchanged, and its
  tests are the ones that already covered it.
- **Outside mutmut's scope:** `maps` (`attribution`, `basemap`, `cli`).
- `nib_rgba` is the old `nib_plate` body split out, and `save_rgba` now calls `rgba_image`,
  so `scope.py` counts each whole function; most of their mutants are of lines S1 and S3 did
  not touch.

## Scores

Score as ADR 0012 defines it: `(killed + timeout) / tested`; an equivalent still counts as
survived.

| Function | Mutants | Killed by the existing suite | Killed by new tests | Equivalent |
| --- | --- | --- | --- | --- |
| `rgba_image` | 43 | 39 | 0 | 4 |
| `shrunk_rgba` | 15 | 15 | 0 | 0 |
| `grown_bilinear` | 16 | 10 | 2 | 4 |
| `save_rgba` | 36 | 21 | 11 | 4 |
| `nib_rgba` | 169 | 111 | 46 | 12 |
| `nib_plate` | 16 | 13 | 3 | 0 |
| `letter_over` | 78 | 75 | 1 | 2 |

No `no tests`. No survivor revealed a bug in `src`.

## Killed (new tests)

- `tests/unit/ink/test_plate_resize.py`: a 1 by 2 ramp grown by 4 reads bilinear's pinned
  values (the `resample` argument of `grown_bilinear`).
- `tests/unit/ink/test_io.py` (`TestSaveRgbaEncoding`): the parent directories are made; the
  format is WebP whatever the suffix; lossless bytes equal Pillow's at method 4 (on a smooth
  plate, where method 5 differs); lossy bytes equal Pillow's at method 4 and quality 88 or
  the one given.
- `tests/unit/letters/test_nib_rgba_exact.py` (new): 13 pixels of one four-stroke scene
  (washed, unwashed, white and route inks over ground darkening left to right) pinned to
  1e-4, and the arrays' float32 dtype. Kills the tint, the mixed-wash pad, the layer order
  and the composite's arithmetic.
- `tests/unit/letters/test_nib_rgba.py`: a lossy plate is written at `paper_quality` and
  `plate_lossless` (the three `nib_plate` survivors).
- `tests/unit/letters/test_letter_over.py`: given groups are the ones the nib reads.

## Equivalent

- `rgba_image` 10, 25 (`astype(None)`): float64 assigned into a uint8 array truncates the
  same values as float64 cast first.
- `rgba_image` 39, 41 (`fromarray(out, None)` or no mode): Pillow infers RGBA from a
  `(h, w, 4)` uint8 array.
- `grown_bilinear` 3, 5 (`astype(None)`, `fromarray(..)` without mode): a float64 or
  float32 array is read as mode `F` either way, and the values narrow to float32 once.
- `grown_bilinear` 10, 12 (`np.asarray(.., None)` or no dtype): an `F` image already reads
  as float32.
- `save_rgba` 21, 33 (no `method`): Pillow's default is 4.
- `save_rgba` 23, 35 (`format="webp"`): Pillow upper-cases the format.
- `nib_rgba` 21, 23 (`cover` as float64): `cover` only feeds the backing wash, which
  clips to 8-bit; the dtype of an intermediate moves no pixel.
- `nib_rgba` 91 (no lower clip on the colour): the colour is an ink times a tint of at least
  0.93 on ground in 0 to 1, so it is never negative.
- `nib_rgba` 99, 100, 105 (the density clip): `InkPad.read` documents density in 0 to 1.
- `nib_rgba` 132, 133, 138 (the alpha clip in the composite): every layer's alpha is already
  clipped, the ink's at 99/100/105's line, the backing wash's by `backing_wash`.
- `nib_rgba` 157, 158, 169 (the clip of the running alpha): `a + out * (1 - a)` of two values
  in 0 to 1 stays in 0 to 1, and a one ulp excess rounds to 255 in the 8-bit step.
- `letter_over` 23, 25 (the zero darkness as float64): precision only, absorbed by the 8-bit
  step of the plate.
