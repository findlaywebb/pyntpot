# 012a — mutation testing

Run on the functions this branch changed in `ink` and `letters`: 817 mutants, 60 left after
the tests written for the first run's 113 survivors.

Left as making no difference to a picture:

- `backing_wash` true or none in a label: no wash is laid on bare paper.
- `zip(..., strict=)`, where the two sides are built from one list.
- `np.zeros` in 64-bit floats, and a crop widened over pixels whose density is 0.
- A row's second cell read for its top or height in place of its first: they are the same.
- An unknown ink token: the nib falls back to the label ink.
- The order of the washes, and the clip of a wash's mask to 1: the washes do not overlap, and a
  mask is at most 1.
- The width a brush is built at to check its id.
- `lazy=` in `OutlineFont`: how much of a font is parsed when it is opened.

Left untested, though they would change something: the exact limits of a size or a canvas
between 0 and 2 pixels; one pixel's shift in the sheets' layout or in the brush sheet's wave
(the pinned pigment figures catch theirs, but the goldens are not in the mutation selection);
the seed of the brush sheet's paper; and the two divisions by `upem` in `OutlineFont`, which
this branch did not write.
