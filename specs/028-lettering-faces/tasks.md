# 028: tasks

- [x] #285: a nib over 40 render px keeps its density; test; note deleted
- [x] #286: the docstring, the style reference and the schemas say what the width is measured at; test; note deleted
- [x] The five fonts, their licence files and `faces.py`; a misspelt face in a theme is a theme problem; tests; the built wheel and sdist checked for every licence
- [x] `kerning.py` and `glyph_run.py`; tests
- [x] `Setting` gains `face`, `small_caps` and `rise`; `Hand` refuses them; tests
- [x] `wander.py`; tests
- [x] `inking.py` and `letter_ink.py`, following `sheet.scale`; tests
- [x] `inscription.py`; tests
- [x] `typesetting.py`; tests and the property test
- [x] `examples/period_lettering.py` and its two docs images, compared at 1:1 with the references
- [x] ADR 0111, public surface, reference and how-to pages, glossary
- [x] A heavy title: `weight` and `CRAYONED`, set beside a Du Bois title; tests. A dry brush was tried twice and left out (ADR 0111)
- [ ] Mutation-test the new functions. Sampled, and not run whole. What the sample got past has tests (commit 1dfbdaa4), but nobody wrote
      down how many changes were tried or which were left alive
