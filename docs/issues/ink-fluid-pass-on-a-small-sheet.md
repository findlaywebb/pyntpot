# `fluid_modulate` fails on a sheet under 32 pixels a side
GitHub issue: [#276](https://github.com/findlaywebb/pyntpot/issues/276)

`fluid_modulate` averages the plate onto a coarse grid of `fluid_grid` pixel cells and never lets
that grid fall under 8 cells a side (`src/pyntpot/ink/washing.py`, `qh, qw = max(h // q, 8), ...`).
A plate shorter than `8 * fluid_grid` has too few pixels for 8 cells, so the reshape in `down` raises
`ValueError: cannot reshape array of size 576 into shape (8,4,8,4)`, which says nothing of the cause.

- Seen: 24 and 31 pixels a side fail at the default `fluid_grid` of 4; 32 and 40 work.
- Found while painting a small figure cell for spec 021. No map is this small.
- A fix either makes the cells smaller on a small plate or raises an error that names the smallest
  size. The first must leave every plate of 32 pixels and over unchanged, byte for byte.
