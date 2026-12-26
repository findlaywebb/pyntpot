# 022 — plan

## Approach

`ink` only. ADR 0106 records the public names.

**`wash`** (`washing.py`): `body: float | np.ndarray`, `pool: float | np.ndarray`. A new private
`_field(value, shape, name) -> float | np.ndarray` returns a number untouched and an array as
`float32` after checking shape, finiteness and sign. The line `dens = a * body + rim * pool`
keeps its form, so a float's bits do not move. The three lines that vary the density by the
paper (uneven, granulation, tooth) move, in the same order and in place, into
`settle(dens, sheet, options)` in `washing.py`, module-level and not exported from `ink`.

**`charge(drops, sheet, *, reach_px, wet=None, seed=0, feather=1.0) -> np.ndarray`** in a new
`charging.py`. The porous medium equation, `dc/dt = div(k c grad c)`, whose front is sharp and
moves at a finite speed, on a grid `q = max(int(reach_px / 14), 1)` pixels coarse. `k` is the
permeability: two scales of `fbm` from `np.random.default_rng(seed)`, their contrast scaled by
`feather` (0 gives `k = 0.35` everywhere), times the wet area. Explicit steps, x then y, the
coefficient at most 0.24, so a step cannot overshoot; `ceil(2.6 * (reach_px / q) ** 2)` steps,
the drops held at their own density for the first 35% (the brush still touching). Brought back
bilinearly, multiplied by `wet` at full size, then `settle`d with `WashOptions()`. A `reach_px`
under 1 returns the drops, settled.

**`wash_cells(labels, sheet, *, body, pool, gap_px=0.0, options=None) -> list[np.ndarray]`** in a
new `wash_cells.py`. `labels` is an integer `(h, w)` raster, 0 bare paper, 1 to n the cells.
`body` is `(n,)` or `(n, pigments)`: row `k` is label `k + 1`'s. One density a pigment comes back.
Cells are split into classes by greedy colouring, most neighbours first (Welsh and Powell), where
two cells are neighbours when any pixel of one is within 6 px of the other along a row, a column
or a diagonal. Each class is one `wash` call a pigment, whose body is each cell's own number carried
6 px past its edge so the soft edge keeps the cell's density; the pool is `pool` times that. The
classes are combined with `maximum`. `gap_px` leaves a line of dry paper between cells: each is
drawn in by half of it.

## Files to touch

- `src/pyntpot/ink/washing.py`; new `src/pyntpot/ink/charging.py`, `src/pyntpot/ink/wash_cells.py`
- `src/pyntpot/ink/__init__.py`: export `charge`, `wash_cells`; docstring
- `tests/unit/ink/test_wash_fields.py`, `test_charging.py`, `test_wash_cells.py`;
  `tests/property/test_wash_fields.py`
- `docs/decisions/0106-washes-from-fields.md`, `docs/explanation/references.md` (entries
  `porous-medium`, `graph-colouring`), `GLOSSARY.md` (charge, cell), generated glossary,
  `tests/architecture/public_surface.txt`

## Files to leave alone

- `bloom.py`, `shallow_water.py`, `compositing.py`: nothing here needs them.
- `maps/`: no style field asks for a field yet.

## Test plan

Float body and pool against a pinned `sha256` of the density taken on `main`; a constant array
equals the number; a ramp is paler at its pale end, rim included; each refusal. `charge`: zero
outside `wet`; bounded by the drops' maximum times the largest settle factor; area over 0.05
grows with `reach_px`; `feather=0` spreads a disc round (front radius varies under 8%) and
`feather=1` does not; the same seed repeats, another differs. `wash_cells`: a 4 by 4 checkerboard needs few
classes and every cell's edge is denser than its middle on all four sides; two pigments split by
the body table; a cell of body 0 is bare; the gap is bare paper.

## Delegation

None but the gates: the three changes share `washing.py`, and are small. Plan reviewer before,
one fresh-context diff review after.

## Decisions

- `pool` is a field too, not scaled by `body` in secret: `wash` does what it is told, and
  `wash_cells`, which knows the body of each cell, does the scaling.
- `charge` returns a density, not a wash and a density: the caller lays the wet wash itself, in
  whatever pigment, and `wet` may be any mask.
- `wash_cells` returns densities and not layers, as `wash` does, so a caller may shade them.
