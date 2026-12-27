# 022 — plan

## Approach

`ink` only. ADR 0106 records the public names. Module names differ from every function they hold,
so no name in `ink` is both a module and a function.

**`wash`** (`washing.py`): `body: float | np.ndarray`, `pool: float | np.ndarray`. A new
`checks.checked(name, value, shape)`, which the three functions share, checks first, before the early return for an
empty cover: a number must be finite and not negative; an array must be `(h, w)`, finite and not
negative, and comes back `float32`. A number comes back as it was. `dens = a * body + rim * pool`
keeps its form, so a number's bits do not move. The three lines that vary the density by the paper
(uneven, granulation, tooth) move, in the same order and in place, into `settle(dens, sheet,
options)`, and the closing wet-in-wet softening into `soften(dens, sheet)`. Both are module-level
in `washing.py` and not exported from `ink`.

**`charge(drops, sheet, *, reach_px, wet=None, seed=0, feather=1.0) -> np.ndarray`** in a new
`charging.py`. The porous medium equation, `dc/dt = div(k c grad c)`: its front is sharp and moves
at a finite speed.
- The drops are copied, checked (finite, not negative, `(h, w)`), and divided by their maximum, so
  how far they reach does not depend on how strong they are. No drops gives a bare density.
- The grid is `q = max(ceil(reach_px / 14), 1)` pixels coarse; the plate is padded by its own edge to a
  multiple of `q`. Drops are reduced by the *largest* value in a cell, or a drop smaller than a cell is
  thinned away and a longer reach carries it less far; the wet area is averaged.
- Only the box the drops can reach (theirs, and `1.5 * reach_px` round it) is worked, or a small touch of
  colour on a large plate costs what a full one does. The noise is drawn for the whole grid first.
- `k` is the permeability, times the wet area on that grid (1 everywhere when `wet` is None): two scales of `fbm`
  (cells of 9 and 3.2 grid pixels, weighed 0.6 and 0.4) from `np.random.default_rng(seed)`, put
  through `clip((n - 0.5) * 3.2 * feather + 0.5, 0.03, 1) ** 1.5`. A `feather` of 0 is an even front.
- `ceil(2.6 * (reach_px / q) ** 2)` steps, x then y, the flux between two neighbours
  `0.24 * min(1.2 * mid, 1) * sqrt(k0 * k1) * (c1 - c0)`, `mid` their mean, so no step overshoots. For the first 35% the
  drops are held at their own density, the brush still touching.
- Back up bilinearly, times the maximum, times `wet` at full size, then `settle`d with
  `WashOptions()` and clipped to 0 to 1. A `reach_px` under 1 skips the spreading.
- The docstring says `reach_px` is about the furthest a drop goes: a front slows as it thins, so a drop of
  25 px goes some six tenths of a reach of 60.

**`wash_cells(labels, sheet, *, body, pool_share, gap_px=0.0, options=None) -> list[np.ndarray]`** in a new
`cell_washing.py`. One pass over the plate however many cells there are, so no cell's edge depends
on which other cells are painted.
- `labels`: an integer `(h, w)` raster, none negative; 0 is bare paper; row `k` of `body` is label `k + 1`'s.
  `body` is `(n,)` or `(n, pigments)`. `labels.max() <= n`. One density a pigment comes back.
- A pixel is on a border when the pixel left, right, above or below has another label. `d` is `chamfer_distance` to
  the nearest one, less half of `gap_px`.
- The alpha is `clip((d + 0.5 + shift) / 1.9 + 0.5, 0, 1)` on painted cells and 0 on bare paper,
  `shift = 0.36 * (wobble * (coarse - 0.5) + dry * (fine - 0.5))`: the noise `wash` puts on its edge, in pixels.
- The rim is `exp(-max(d, 0) / max(0.38 * rim_px, 0.8)) * alpha * (0.6 + 0.8 * coarse)`, the term `flow_edge` uses.
- Per pigment: `table[labels] * (alpha + rim * pool_share)`, a blur of 1 pixel so a border is not
  stepped, then `settle` and `soften`; with a gap, times the alpha again, because the softening
  runs into it. `pool_share` is a share of the cell's own body, so a pale cell
  has a pale edge.
- `options` with `wet`, `flow` or `blooms` set raises `ValueError`: those three act on one wash.

## Files to touch

- `src/pyntpot/ink/washing.py`; new `src/pyntpot/ink/checks.py`, `src/pyntpot/ink/charging.py`, `src/pyntpot/ink/cell_washing.py`
- `src/pyntpot/ink/__init__.py`: export `charge`, `wash_cells`; name both in the docstring after `Blooms`;
  `docs/reference/ink.md`: one directive each, in that order
- `tests/unit/ink/test_wash_fields.py`, `test_charging.py`, `test_cell_washing.py`
- `docs/decisions/0106-washes-from-fields.md`, `docs/explanation/references.md` (`porous-medium`),
  `GLOSSARY.md` (charge, wash cell, both tooltip `no`), generated glossary,
  `tests/architecture/public_surface.txt`

## Files to leave alone

- `bloom.py`, `shallow_water.py`, `compositing.py`: nothing here needs them.
- `maps/`: no style field asks for a field yet.

## Test plan

- `wash`: a number's density against a `sha256` pinned from `main`; a constant array equals the number;
  a ramp is paler at its pale end, rim included; each refusal, on an empty cover too.
- `charge`: zero outside `wet`; never over the drops' maximum times the largest settle factor;
  area over a tenth of the peak grows with `reach_px`, at reaches of 8, 20 and 60 with `feather=0`, for drops of 2 px and 8 px; the same area for drops of 0.3
  and 0.9; `feather=0` spreads a disc round (front radius varies under 8%) and `feather=1` does not;
  the caller's `drops` unchanged; the seed repeats, another differs; a row of refusals.
- `wash_cells`: on a 4 by 4 checkerboard, at a `pool_share` of 1.5, every cell is denser at its edge than its middle on all
  four sides; two pigments split by the table, with bodies all different so a row off by one
  fails; a cell of body 0 is bare in its middle; a gap of 6 is bare paper along its centre; adding a far
  sliver moves another cell by no more than rounding; a `rim_px` of 0 paints; refusals (float labels, a negative, too few rows, each option).

## Delegation

None but the gates: the three share `washing.py` and are small. Plan reviewer before, one
fresh-context diff review after.

## Decisions

- `pool` is a field too, not scaled by `body` in secret: `wash` does what it is told. `wash_cells`
  knows each cell's body and does scale, so its argument has another name.
- `charge` returns a density, not a wash and a density: the caller lays the wet wash itself, in
  whatever pigment, and `wet` may be any mask.
- Splitting the cells into classes that do not touch, one `wash` a class, was tried first and
  dropped: every class is scaled by its own darkest rim, so a cell's edge moved with its classmates.
