# 031: tasks

- [x] Pins of what each touched function paints today, where none stands yet
- [x] #276 `fluid_modulate` on a small sheet; tests; note deleted
- [x] #279 `Sheet.damp`; tests; note deleted
- [x] #280 `Sheet.scale`: `proof_noise.py`, the sheet's fields, then each caller in the plan's table; tests; note
      deleted
- [x] #282 `field_shaping`, `nearest_seed`, `field_distances`; tests; note deleted
- [x] #281 body colours, `covers`, `nearest`, the pigment sheet, both schema files; tests
- [x] #281 `paper_pulp`, `paper_edge="aged"`, `PAPERS`; tests; a crop of each at 1:1 beside a real sheet
- [x] #281 `pastel`; tests; note deleted
- [x] The kit and the ten showpieces; each painted before and after and compared pixel for pixel, `blurred`
      radii under 1 looked for first (one: `hachures` under 370 pixels wide, which now asks for at least 1)
- [x] `pigment_gallery` figure `body`, `how_to_dark_paper.py`, their docs image entries and masters
- [x] ADR 0114, `references.md`, glossary, reference pages, how-to pages, surface snapshot
- [x] `edge_distance` in bands: 195 MB at 3,000 pixels square, from 640, and the same bits
- [ ] Mutation-test the changed functions; list what is left alive here. Only a sample so far: 50 changes, picked at
      random from the functions of `pastel_marks`, `paper_pulp`, `paper_ageing`, `field_shaping`, `field_distances` and
      `nearest_seed`, each run against that module's own tests. 39 were caught and 11 were not. One of the 11 was a gap,
      a fibre in the first column, and has a test now. Three change nothing, in `nearest_seed`: numbers that only have to
      be off the plate. One is the default seed of `pastel`, which the public surface pins. Six are in the look of a paper,
      its clips and the amounts chosen by eye in `age_edge`, `_holds`, `lay_pulp` and `_fibres`, which no test pins.
      `mutmut` itself was not run, nor anything on `sheet`, `fluid`, `pigments` or the marks that read a sheet's scale
- [ ] The four densities of white, which are on a reference page, shown or linked from the guide to painting on dark paper
