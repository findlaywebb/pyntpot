# 024 — plan

## Approach

`ink` only, in one new module, `textures.py`. ADR 0108 records the public names.

- `salt(dens, sheet, *, count, size_px, seed=0, lift=0.75) -> np.ndarray`. `count` crystals at
  painted pixels (density over 0.05), chosen by `keyed_rng(seed, "salt")`; each then has
  `keyed_rng(seed, index)` for its size (0.6 to 1.4 of `size_px`, the radius of its star) and its
  7 to 11 rays. Inside the star the density falls by `lift`, most at the centre; what was lifted
  is pushed out as a faint fringe. Worked in the crystal's own box, as `bloom` is.
- `resist(dens, marks, sheet, *, grip=1.0) -> np.ndarray`. The density times
  `1 - marks * hold`. `hold` is 1 everywhere at a grip of 1 (masking fluid). Below it the wax
  has touched only the paper's high places: `hold` is a soft step at the `1 - grip` quantile of
  `sheet.paper` under the marks.
- `spatter(*, w, h, count, size_px, seed=0, at=None) -> np.ndarray`. Radii `lo * (hi / lo) ** (u ** 2.2)`, so
  most drops are small; each a little out of round. `at`, an `(h, w)` field, weights where they
  fall.

## Files to touch

- new `src/pyntpot/ink/textures.py`; `src/pyntpot/ink/__init__.py`
- `tests/unit/ink/test_textures.py`
- `docs/decisions/0108-salt-resist-and-spatter.md`, `GLOSSARY.md` (salt, resist, spatter),
  generated glossary, `tests/architecture/public_surface.txt`

## Files to leave alone

- `washing.py`: these act on a density or make a mask; they are not `WashOptions`.
- `effect_reserve.py`: a reserve is a line effect on a finished picture.

## Test plan

Salt: the input array unchanged, bare paper stays bare, a flat density falls on average and rises somewhere
(the fringe), count 0 is a copy. Resist: grip 1 clears the marks, grip 0 clears nothing, what a grip keeps grows
with it, nothing changes outside the marks. Spatter: connected drops counted on a sparse plate; the
largest radius inside `size_px`; an `at` of one half leaves the other bare; refusals.

## Delegation

None but the gates.

## Decisions

- One function for masking fluid and wax: they differ in how much of the paper they touch, which
  is one number, and a painter chooses between them by that.
- No `Salt` record on `WashOptions`: salt acts on what is wet, which may be several washes.
