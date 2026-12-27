# `label_pen_width_px` is a width at the label size, and the docs do not say so
GitHub issue: [#286](https://github.com/findlaywebb/pyntpot/issues/286)

The style reference and the `NibStyle` docstring call `label_pen_width_px` "the nib's width, in
display pixels". It is that only for a name written at `label_size_px`, which is 20. For any other
size `src/pyntpot/letters/nib.py` multiplies it by the name's size over `label_size_px`. The same
holds for `label_leader_width_px`.

- Seen: a caller who widens the pen for a larger name, as the wording suggests, gets the size twice.
  At 190 pixels a pen set to 6% of the type size is 108 pixels wide, and the name is a blot.
- Found while lettering the showpieces of spec 026.
- A fix is one sentence in the docstring and the style reference, generated from it, and the unit
  test that holds the two together.
