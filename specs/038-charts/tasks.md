# 038: tasks

- [x] Spec and plan; the interface looked at before anything was built on it
- [x] Measures, `Panel` and `Dial`; tests
- [x] `Drawn`, the manner, the painter; colour, then ink, then words; a grid that gives way; tests
- [x] `Grid`, `Axis`, `Frame`, `Curve`, `Between`, `Bars`, `Spans`, `Note`, `Title`; tests
- [x] `Wedges`, `FlowBand`, `Tallies`, `Coil`, `Key`; tests
- [x] `Lines`, `Shapes`, `ScaleBar`, `Paragraph`, a credit; tests
- [x] `COPPER_ENGRAVING`, `LITHOGRAPH`, `GOUACHE`, each looked at 1:1 by its author beside the gallery's plates, and the engraving looked at again since
- [x] Used while it was built for pictures in the gallery, and mended for them. What they wanted and did not get is below
- [x] Names looked at as a stranger would
- [x] ADR 0117, boundaries, architecture, reference, glossary, surface snapshot
- [x] The wheat plate from its table, `examples/wheat_from_a_table.py`. At 1:1 the gallery's own is better (flourishes, folds, a title of mixed
      lines), so it stays
- [x] The how-to, with a picture at each step
- [ ] `Dabs`, and an observer's notebook as a manner
- [ ] A measure for a dial's radius, so that it can go by a `Log`; `Grid` and `Axis` on a dial
- [x] `Wedges(stacked=)`: causes laid end to end
- [x] `Tallies(names=, led=, square_ends=)`: names, lines to their places, square ends
- [x] `Shapes(lined=)`: water-lines in a lake or round a coast
- [x] A review's faults in the key, the tallies, the wedges, the lines and the shapes: a sample to its part's scale, no remainder dropped, a gap refused by its row
- [ ] A strength for each cause of `Wedges`; a stepped line round a dial
- [ ] `LITHOGRAPH`'s fine, outline and heavy pens at a `skip` of 0.1: at 0.3 the fine one has 17 gaps in 1,000 px, as an engraved line has, and a
      lithographed one has 3 or 4. It moves painted plates
- [ ] A crayon that follows a band; a coast that gives way to shapes and not to words
- [ ] A measure for the time of day
- [x] Mutation-test the new functions: five samples, 176 mutants, of which the tests killed 124 as they were. The rest were read one by one. What
      changed a place, a size or a refusal has a test now; what is left changes how unevenly a hand works, or nothing. It was not run whole
- [x] A second review's faults in the parts: nothing dropped, misplaced or read off the wrong place without a word, each with its test. It is in the ADR
- [x] Mutation-test what that changed: two samples, 126 of 2,766 mutants, with those that only reword a message left out. The tests killed 109, and
      ten more have a test now. Six of the other seven change nothing, and one changes how round a corner a fine pen turns. It was not run whole
