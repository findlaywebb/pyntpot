# A short stroke in `ink_lines` costs nearly as much as a long one
GitHub issue: [#284](https://github.com/findlaywebb/pyntpot/issues/284)

`ink_lines` spends most of its time on work that does not depend on how long a stroke is, so a
picture made of many small marks is slow for its size.

| Strokes, on a sheet of 1000 pixels a side | Each stroke 6 pixels long | Each stroke 60 pixels long |
| --- | --- | --- |
| 500 | 1.2 ms a stroke | 1.6 ms a stroke |
| 2000 | 1.2 ms a stroke | 1.5 ms a stroke |

- A third of the time for short strokes is in `fbm1` (`src/pyntpot/ink/tip.py`), called four times a
  stroke for the pressure, the wander and the bristles.
- Found while painting `examples/pictures/murmuration.py` for spec 026, which draws 14,000 birds of a few
  pixels each.
- A fix must leave every stroke as it is, byte for byte: the generator is drawn from in a fixed order
  (`src/pyntpot/ink/stamping.py`). Drawing the lattices for many strokes in one array, a generator a
  stroke, would keep that and save the calls.
