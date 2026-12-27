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
- [ ] `Wedges(stacked=)`: causes laid end to end. Written, with tests; waits for its author's last fixes and the merge
- [ ] `Tallies(names=, led=, square_ends=)`: names, lines to their places, square ends. Written, with tests; waits for the same
- [ ] `Shapes(lined=)`: water lines in a lake or round a coast. Written, with tests; waits for the same
- [ ] A strength for each cause of `Wedges`; a stepped line round a dial
- [ ] `LITHOGRAPH`'s fine, outline and heavy pens at a `skip` of 0.1: at 0.3 the fine one has 17 gaps in 1,000 px, as an engraved line has, and a
      lithographed one has 3 or 4. It moves painted plates
- [ ] A crayon that follows a band; a coast that gives way to shapes and not to words
- [ ] A measure for the time of day
- [ ] Mutation-test the new functions. Sampled three times, on the branch that waits, and what the samples got past has tests there. It was not run
      whole, and no count was kept of what was tried or left alive
