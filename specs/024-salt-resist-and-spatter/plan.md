# 024 — plan

## Approach

`ink` only, in one new module, `textures.py`. ADR 0108 records the public names.

- `salt(dens, sheet, *, count, size_px, seed=0, lift=0.75) -> np.ndarray`. `count` crystals at
  painted pixels (density over 0.05), chosen with replacement by `keyed_rng(seed, "salt")`; each then has
  `keyed_rng(seed, index)` for its radius `r` (0.6 to 1.4 of `size_px`) and its 9 to 15 rays, evenly
  set and each turned a little, of length 0.35 to 1. At angle `a` the star reaches
  `s = r * (0.25 + 0.75 * max(len_k * max(cos(a - a_k), 0) ** 14)) * (1 + 1.6 * (fine - 0.5))`. With
  `t = distance / s` the density is multiplied by `1 - lift * exp(-1.6 * t ** 2)`, and by
  `1 + 0.35 * lift * exp(-((distance / r - 1) / 0.3) ** 2)`, the pigment pushed out as a soft ring round the
  crystal (a fringe that followed each ray was tried, and looked drawn). Where crystals crowd, the strongest ring
  counts, not their product: multiplied, thirty of them darkened the wash they should lift. The box is `3 * r` each way. Both multiply, so
  bare paper stays bare. Worked on a copy, in the crystal's own box, as `bloom` is. Clipped to 0 to 1.
- `resist(dens, cover, sheet, *, grip=1.0) -> np.ndarray`. `dens * (1 - cover * hold)`, a new array, with
  `hold = smoothstep(grip * 1.15 - 0.075 - (1 - rank), 0.15)` and `rank` the share of the whole sheet's
  paper lying lower than this pixel, 0 to 1. So a grip of 1 holds everywhere (masking fluid), 0
  nowhere, and between them wax touches the high places first, by the same measure wherever the
  marks are.
- `spatter(*, w, h, count, size_px, seed=0, at=None) -> np.ndarray`. `size_px` is `(lo, hi)`; radii
  `lo * (hi / lo) ** (u ** 2.2)`, so most drops are small. Each is out of round by
  `1 + 0.12 * cos(2a + p) + 0.06 * cos(3a + q)` and edged over one pixel; drops combine by `maximum`. `at`, an
  `(h, w)` field, weights where they fall.

## Files to touch

- new `src/pyntpot/ink/textures.py`; `src/pyntpot/ink/__init__.py` (exports; a docstring sentence after
  the wash settings), `docs/reference/ink.md` (directives in that order)
- `tests/unit/ink/test_textures.py`
- `docs/decisions/0108-salt-resist-and-spatter.md`, `GLOSSARY.md` (salt: tooltip `no`; resist: `resist`;
  spatter: `spatter`), generated glossary, `tests/architecture/public_surface.txt`

## Files to leave alone

- `washing.py`: these act on a density or make a mask; they are not `WashOptions`.
- `effect_reserve.py`: a reserve is a line effect on a finished picture.

## Test plan

- Salt: the input unchanged; bare paper stays bare; a flat density falls at a crystal's centre by
  about `lift` and rises in its fringe; a count of 0 is a copy; the seed repeats; refusals.
- Resist: grip 1 clears the marks; grip 0 clears nothing; what is held grows with the grip; at 0.5
  the held pixels' paper is higher than the rest; nothing changes outside the marks; the same marks
  on a high and a low part of the sheet hold different shares; refusals.
- Spatter: connected drops counted on a sparse plate; every drop's radius inside `size_px`; an `at`
  of one half leaves the other bare; an `at` of all zeros is refused; refusals.

## Delegation

None but the gates.

## Decisions

- One function for masking fluid and wax: they differ in how much of the paper they touch, which
  is one number, and a painter chooses between them by that.
- No `Salt` record on `WashOptions`: salt acts on what is wet, which may be several washes.
