# A pen casing's reserve and edge band can sum past one

GitHub issue: [#227](https://github.com/findlaywebb/pyntpot/issues/227)

Area: ink (line effects).

`tests/property/test_line_effects.py::TestPenCasing::test_the_reserve_is_paper_and_the_band_is_a_fraction_outside_it`
asks, among other things, that a pen casing's paper reserve and its edge band never cover a
pixel more than once: `(reserve + edges <= 1.0 + 1e-6).all()` (line 216).

Hypothesis found a counterexample on unchanged `main` (`fc4e4f55`), while 010a was being
built: `PenCasing(width_px≈15.889, edge_px=1.0)`, `threshold=1.0`, on a black scene. The sum
came out a float32 rounding step above `1 + 1e-6`. A fresh run with `--hypothesis-seed=1`
failed once and then passed on the next run, so the region is found only intermittently; the
exact shrunk example was not kept.

What is open:

- Whether the reserve and the band are built so they partition coverage (then the excess is
  float32 rounding in the box-filtered coverage of `contour_distance`, and the fix is to
  compute the band as `min(edge, 1 - reserve)` or to clip their sum), or whether they can
  genuinely overlap at a wide casing with a 1 px edge.
- The tolerance is not the fix on its own: widening `1e-6` to get green is loosening a
  contract (CLAUDE.md). Decide which of the two it is first.

Reproduce by pinning `@example(...)` with the effect above once a failing scene is captured
(run the property with `--hypothesis-seed` values until it fails and copy the printed
falsifying example).
