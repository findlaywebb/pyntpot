# 001-port: tasks

Sequence for `plan.md`. Tick a line when its gate is green and committed.

## P0. Scaffold

- [x] P0.1 Run the template scaffold script
- [x] P0.2 Delete the web-app shape
- [x] P0.3 Collapse the workspace to one package and fix every path
- [x] P0.4 Runtime and dev dependencies, with the D22 pins
- [x] P0.5 Import-linter: one forbidden contract, no layers yet
- [x] P0.6 Architecture tests and the exemptions mechanism
- [x] P0.7 Public-library files: LICENSE, LICENSE-FONT, CHANGELOG, CONTRIBUTING, SECURITY, GLOSSARY, dependabot, publish workflow
- [x] P0.8 CI: `checks`, `prerelease` and `golden` workflows
- [x] P0.9 Project metadata, pytest markers and mutmut settings
- [x] P0.10 Initial commit, no remote

## P1. Port with parity proof

- [x] P1.1 Dump the resolved default style from the old code
- [x] P1.2 Copy the modules into `_port` and format them
- [x] P1.3 Apply the listed mechanical edits and populate the exemptions
- [x] P1.4 Port the unit tests onto the Lynmouth geography
- [x] P1.5 Build the Lynmouth fixture from the old code
- [x] P1.6 Produce the golden plates with the old code
- [x] P1.7 Write the parity test, exact and tolerance modes
- [x] P1.8 Commit the port with its parity fixture

## P2. Scrub upstream content and narration

- [x] P2.1 Turn the personal-content and coordinate gates on
- [x] P2.2 Keep the rule, drop the anecdote, per file
- [x] P2.3 Manual pass over capitalised and quoted strings
- [x] P2.4 Replace `ALPHABET_LINES` with same-length neutral lines
- [x] P2.5 Same-length test strings, changed expectations logged
- [x] P2.6 Leave `label_font` untouched until P3
- [x] P2.7 Exact golden run after each session
- [x] P2.8 Write the scrubbed `specs/001-port/` copy
- [x] P2.8a Review fix round: findings from the leak and rule-loss review cleared
- [x] P2.8b Move the private-terms list outside the repo; the test skips when it is absent
- [x] P2.8c Apply the naming convention: real UK countryside names, invented names out
- [x] P2.9 Tree scan, orphan commit, public repo, remote history scan

## Handoff (2026-10-03)

P0 to P2 are complete and published. The next step is **P3.0**: fatten P3
and P4 in `plan.md` into slices a sub-agent can execute, following
`architecture.md` (A1 to A8, all accepted under D27) and the sequencing
there: A4 first, one golden regeneration, A2 before the split. Run the
plan-reviewer agent on the fattened section before any code moves. Today
the committed goldens are exact only on the maintainer's machine and this
environment runs them in tolerance mode; the one regeneration (P3.15) is
made in this environment, after which G-here runs them byte-exact here, CI
stays in tolerance mode, and the maintainer's exact run is a follow-up check
recorded in ADR 0006, not a re-baseline.

## P3. Façade, providers, policy, style, CLI

- [x] P3.0a Architecture review pass: candidates recorded in `architecture.md`
- [x] P3.0 Fatten P3 and P4 into slices from `architecture.md`; plan-reviewer pass
- [x] P3.1 Golden harness (`make_golden.py` with provenance, `--golden-dir`), package skeletons, `Credit`, the import-rule test
- [x] P3.2 One card frame; ADR 0003 (A4)
- [x] P3.3 One polyline module, moves only; `Pt` in `ink.polyline` (A5)
- [x] P3.4 Typed `Basemap` with `Layers`, `Projection` (A4)
- [x] P3.5 Typed `Plates` and `Manifest` (A4)
- [x] P3.6 `Track` with a GPX reader and `BoundingBox` (parallel line 2)
- [x] P3.7 `Features`, `Elevation`, `ProviderBudgetExceededError`, fixture providers with the shipped ids, the local test server; ADR 0004 (parallel line 2)
- [x] P3.8 `OverpassFeatures` with a query budget and copied query templates (parallel with P3.9, P3.10)
- [x] P3.9 `OpenTopoData` with a call budget (parallel with P3.8, P3.10)
- [x] P3.10 Fetch `Cache` keyed by box, margin and providers; `ensure` fetches features, landcover, elevation in that order, each written before the next (parallel with P3.8, P3.9)
- [x] P3.11a Style groups from the field-to-group table pinned in the plan (base or lettering by reader, layer, section; `CONSUMER_ONLY` for `PaintStyle` only), effective basemap options (all 27), fixed route ink; ADR 0005 (parallel line 3, A6)
- [x] P3.11b `Style` model, the TOML theme, pinned digests, unwired (parallel line 3, A6)
- [x] P3.12 Wire the style, final hash form; opens the regeneration window, step 1 byte-identical (A6, A7)
- [x] P3.13 Lettering reads the basemap, final manifest keys (step 2, byte-identical); drop the seam's one-decimal round trip, `paint.parse_d` and `route0`, keeping `geo.parse_path` for `basemap()`'s output (step 3, bounded) (A4, window)
- [x] P3.14 Merge the polyline duplicates that compute the same thing, one gated step each; keep the rest apart, recorded (A5, window)
- [x] P3.15 Regenerate the goldens once; ADR 0006; push the window to `main` (closes the window)
- [x] P3.16 Façade `fetch` (takes the style, raises `FetchError`, tested through a hand-written `_VanishingElevation`) and `paint`; `Plates.route_px` and `strands` (the separated route, default `()`); `paint_fixture` on `fetch` and `paint`; `paint_activity` deleted; fixture payloads renamed to cache keys
- [x] P3.17 Façade `letter` and raster `compose` on `Plates.strands`; `mapcard.compose` deleted; `paint_fixture` on the four stages; `Annotations`; lettering shims, `alphabet_sheet` and `sport_from_gpx` deleted; tests use `flat_measure` (A3 shape)
- [x] P3.18 Attribution drawn by `compose` from `Basemap.credits`
- [x] P3.19 `pyntpot map` CLI
- [x] P3.20 Top-level exports and `__version__`; ADR 0007
- [x] P3.21 Golden harness imports only the public names; no `_port` import under `tests/golden`

## P4. Split and layer

Renumbered after the plan review of `294cc69`; plan.md has the old-to-new table. After the second review (`33f12be`) P4.16 and P4.17 swapped content (spans before placement, bottom-up) and P3.11 split into P3.11a and P3.11b. After the third review (`f63bb61`) slice IDs are unchanged; `paint_activity`'s deletion moved from P3.21 to P3.16. After the fourth review (`7b55c7d`) slice IDs are unchanged.

- [x] P4.1 Design the hand's setting; ADR 0008 (A2)
- [x] P4.2 Ink engine part 1: noise, sheet, raster, io, wash, pigment (A1)
- [x] P4.3 Ink engine part 2: brush with the brush-sheet tables, tip, stamp, pad (A1)
- [x] P4.4 Split the outline font into `letters/{font,skeleton,trace}`
- [x] P4.5 The hand writes settings; map furniture moves to maps (A2)
- [x] P4.6 The nib plate moves into letters (A2); `NibSurface` carries the render `scale`, `plate` builds its own Sheet, `maps.plates.dark_array` builds the dark field for both callers
- [x] P4.7 One cache for fetches and plates (A7)
- [x] P4.8 Plate painter in maps part 1: job, brushes, water, cover, wood (A1)
- [x] P4.9 Plate painter in maps part 2: relief, fluid, pen, ribbon, paper (A1)
- [x] P4.10 Style groups part 1: basemap readers; `GeoOptions` deleted (A6)
- [x] P4.11 Style groups part 2: lettering readers; `PaintStyle` and `_port/paint.py` deleted (A6)
- [x] P4.12 Design the candidates facility; ADR 0009 (A8)
- [x] P4.13 Candidates facility in `maps/candidates/` (A8); `candidates/__init__.py` docstring and empty `__all__` only
- [x] P4.14 Split geo part 1: rings, SVG paths, track index, relief, generalisation, rivers
- [x] P4.15 Split geo part 2: OSM layers, cover, assembly; `landmark_export` into `maps/candidates/export.py`; delete `geo.py`
- [x] P4.16 Split labels part 1: label types and spans
- [x] P4.17 Split labels part 2: placement
- [x] P4.18 Split labels part 3: picks, compose, strands; delete the port modules (A3)
- [x] P4.19 Layers and forbidden contracts; empty exemptions; delete `_port`; ADR 0010
- [x] P4.20 Relax the D22 pins to floors

## P5. Property tests, coverage, mutation, benchmarks

Order: P5.0, P5.1, P5.2, P5.3a, P5.4, P5.3c on branch `p5-quality` (one PR). P5.3b (threshold from the first nightly) is superseded by P5.3c: mutation testing is manual and advisory (maintainer, 2026-10-07). Every slice records its numbers and choices in the P5 run log.

- [x] P5.0 Fatten P5 into slices; plan-reviewer pass; spec coverage question resolved
- [x] P5.1 Property tests; times and any `max_examples` cut in the run log
- [x] P5.2 Coverage baseline on 3.13 and 3.14 (lower gates), `Tests` deselects benchmarks; ADR 0011
- [x] P5.3a mutmut config, scope, shard and score scripts, PR job, sharded nightly; scope and shard count by rule; ADR 0012 proposed
- [x] P5.4 Benchmarks, `checks` smoke step and CodSpeed workflow; display ladder by rule
- [x] ~~P5.3b Mutation threshold from the first full sharded nightly (re-shard by rule if a shard runs over 255 min); ADR 0012 accepted~~ superseded by P5.3c
- [x] P5.3c Mutation testing manual and advisory: `mutation.yml` (`workflow_dispatch`, modes changed/pattern/all) replaces the PR job and the nightly; no `min_score`; ADR 0012 accepted

### Handoff (2026-10-07)

P5 is complete and merged through PR #7. Every timing and choice is in
the P5 run log. Follow-ups outside P5: start the manual Mutation workflow
once on `main` to confirm it runs; trim the three duplicate benchmark pairs
(`docs/issues/duplicate-benchmarks.md`); keep slow end-to-end tests out of
mutation runs (`docs/issues/slow-tests-in-mutation-runs.md`). The next step is **P6.1**.

## P6. Docstrings, prose and references

Order: P6.0, P6.1, P6.2, P6.3 (two sub-agents in sequence, one commit), P6.4, then P6.5a to P6.5e in parallel worktrees, landed one commit each in order a to e, then P6.6, on branch `p6-docs` (one PR). P6 edits docstrings, comments and prose only (AST-neutral check, G-here plus G-self). Every slice records its timings and choices in the P6 run log.

- [x] P6.0 Fatten P6 into slices; plan-reviewer pass
- [x] P6.1 References inventory (`p6-inventory.md`), sites by dotted path
- [x] P6.2 Match `design-sources.md` to the inventory; spec open question resolved
- [x] P6.3 Fetch and check every source; write `docs/explanation/references.md`
- [x] P6.4 Citation line in each implementing docstring; `tests/architecture/test_reference_keys.py`
- [x] P6.5a Docstring audit, then prose: `ink`
- [x] P6.5b Docstring audit, then prose: `letters`
- [x] P6.5c Docstring audit, then prose: `maps` façade, data and furniture
- [x] P6.5d Docstring audit, then prose: `maps` geometry and painter
- [x] P6.5e Docstring audit, then prose: `maps` lettering
- [x] P6.6 Prose audit of the docs; the phase gate

## P7. Docs and first release

Order: after P10 part 2 and P10.11. Fattened at P7.0 (plan.md, P7) after the research in `p7-research.md`. PR 1 `p7-golden` (P7.1); PR 2 `p7-docs-release` (P7.2, P7.11, P7.12, P7.3, P7.3b, P7.4 in that order; then P7.5 to P7.10 in parallel worktrees; then P7.13); PR 3 `p7-docs-site` (P7.14, may slip to 0.1.x); PR 4 `release-0.1.0` (P7.R). The outline's P7.1 to P7.4 are now P7.13, P7.5 to P7.10, P7.11 and P7.R.

- [x] P7.0 Fatten P7 into slices; plan-reviewer pass (rounds 1 and 2 BLOCK, round 3 PASS, its notes folded in)
- [x] P7.1 The East Lyn label: window measured with tracking, a river's repeat dropped when it finds no water; third golden regeneration, ADR 0031 (`p7-golden`)
- [x] P7.2 Voice guide and conventions: CONTRIBUTING "Writing docs", the focus places and Welsh names, "Develop" moves out of the README
- [x] P7.3 Focus-place fixtures (Keswick, Trotternish, Pen-y-Pass over Crib Goch to Yr Wyddfa and down to Llanberis, Oxford, Y Fenni) and the coordinate boxes, ADR 0032
- [x] P7.3b Lettering reads the name tags a style names, so the Y Fenni card letters "Y Fenni"; ADR 0035
- [x] P7.4 Docs image pipeline: the registry, the regeneration script, the pins and budgets, the gallery thumbnails; ADR 0033
- [x] P7.5 Tutorial: paint a watercolour (rungs 1 to 7, pigments before the pen) and a first map; the tutorial sync test (parallel group)
- [x] P7.6a Painting with Python: curves and symmetry (parallel group)
- [x] P7.6b Painting with Python: the Barnsley fern and the Apollonian gasket (parallel group)
- [x] P7.6c Painting with Python: a Derwentwater picture and a vector drawing painted (parallel group)
- [x] P7.7 Map styles: four example themes and the theme guide (parallel group)
- [x] P7.8 How-to guides (parallel group)
- [x] P7.9 Reference pages, pinned, with the pigment and brush sheets (parallel group)
- [x] P7.10 Explanation: how the wash works, the hand and the nib, data policy (parallel group)
- [x] P7.11 ADRs 0013 to 0021 for the settled decisions (the outline's P7.3)
- [x] P7.12 Docs gates: link check, `twine check`
- [x] P7.13 README, wordmark, landing page, gallery and social preview, and the CodSpeed badge (Q13 (1), from the P5 run log) (the outline's P7.1)
- [x] P7.14 Docs site, ADR 0034 (`p7-docs-site`; merged in #29)
- [x] P7.V0 Revision round 1: fatten from the maintainer's feedback and the five agent reports; plan reviews 1 to 4 BLOCK, review 5 PASS
- [x] P7.V1 Fixture trimming (Lynmouth and Yr Wyddfa; the recorder trims the rest): minified, unread fields and tags dropped, goldens byte-identical; the round's CI baseline
- [x] P7.V1b Fetch margins as options, the land-cover margin in the cache key when non-default, `--margin-m` on the CLI; ADR 0040
- [x] P7.V3 A leader never crosses a placed label (the Keswick kink) (regenerated in P7.V7c)
- [x] P7.V4 The skeleton draws each stroke once (K, k, e, m, n, d, o) (regenerated in P7.V7c)
- [x] P7.V5 Landmark ranking: shops out, recorded places first, castles top tier (regenerated in P7.V7c)
- [x] P7.V6 The nib's touch-down has no square edge (regenerated in P7.V7c)
- [x] P7.V7 The pen route keeps its legs apart (regenerated in P7.V7c)
- [x] P7.V7b The paper browns at its edge and foxes in rust specks: `paper_edge = "warm"` the default (every image regenerated, the fern included) (regenerated in P7.V7c)
- [x] P7.V2 Water areas keep their islands (the Oxford Cherwell); ADR 0036 (regenerated in P7.V7c)
- [x] P7.V9a Fixtures for the showcase maps: Ambleside (Loughrigg), Skye (island tour, Kyleakin to Portree), Oxford (colleges and bridges), Y Fenni (food tour); Yr Wyddfa re-recorded wider; card box inside the fetched box; `make_track.py --step-m`, `--box` and `ref=` items
- [x] P7.V7c Group regeneration of P7.V2 to P7.V7b: Lynmouth goldens, place pins, map-styles means, 55 docs images and masters; ADR 0036; `docs/issues/letters-terminal-tails-pruned.md`
- [x] P7.V8 Showcase style fields: minor road classes, relief strength, route blend; ADR 0037
- [x] P7.V8b Painter's pigments, a separate `PAINTERS_PIGMENTS` table; ADR 0039
- [x] P7.V9b Journal notes on a map, seated first as flat blocks with leaders; ADR 0038
- [x] P7.V7d Sea from closed coastline rings; no landmark at cap zero (code; regeneration in P7.V7c follow-up)
- [x] P7.V10 Showcase themes (maroon pen route, more landscape) and curated callouts
- [x] P7.V11 Lettered examples painted at nib scale 2 and downsized with Lanczos; published widths unchanged
- [x] P7.V12a Maps pages: Ambleside hero, gallery, route-ink grid (two paints, twelve composes), landmarks how-to; retire Keswick and Trotternish fixtures
- [x] P7.V12b The watercolour tutorial in one rhythm, with for-loop grids; reference and explanation figures rebuilt
- [x] P7.V12d The SVG drawing step by step
- [x] P7.V12c Painting with Python: trees replace the gasket, a fern family, brushed curves
- [x] P7.V13 Critique gate: no published image under 3 of 5
- [x] P7.V14 Site theme fixes (`p7-docs-site`)
- [x] P7.V15 Hand back
- [x] P7.R Release 0.1.0: runbook, publish workflow, metadata, changelog, citation; merged in #30, tagged `v0.1.0` and published to PyPI on 2026-10-26 (the outline's P7.4)

## P8. Upstream migration

Order: after P10 part 1, P11 and P10.R. P8.P widens pyntpot's public API on its own branch `p8-promote` (one PR to `main`, held for the maintainer), then `v0.0.2` is tagged and `main` is merged into `p10-fixes`; the upstream consumes `v0.0.2` on its branch `p8-pyntpot-migration`, one PR held for the maintainer. Each slice runs in its own detached worktree (plan.md, P8, "Order and parallelism"); ticks land in the run-log commit that records each landing. At the hand-off the orchestrating session records "what upstream reads" in `p10-triage.md`; P10 part 2 follows.

- [x] P8.0 Fatten P8 into slices; plan-reviewer pass (rounds 1 and 2 BLOCK, round 3 PASS; revised after the P8.Q answers)
- [x] P8.Q Maintainer's answers, recorded in the P8 run log: accept ADR 0006 and re-pin to pyntpot's render; promote the three gaps in pyntpot now, generic; pin `v0.0.2`
- [x] P8.P1 ADR 0027: the candidate export, the vector layers and a fed route ink (sequential)
- [x] P8.P2a Promote the candidate export as `candidate_export(track, cache, key)` (pyntpot parallel group)
- [x] P8.P2b Promote the vector layers as `vector_layers(track, cache, key, style, places=(), *, origin=None)` and `VectorLayers` (pyntpot parallel group)
- [x] P8.P2c Feed the route ink: `Style.with_route_ink` (pyntpot parallel group)
- [x] P8.P3 Version 0.0.2, the PR held for the maintainer's merge, the `v0.0.2` tag, `main` merged into `p10-fixes` (sequential)
- [x] P8.1 Python 3.13 and the pyntpot 0.0.2 dependency (sequential, after the tag)
- [x] P8.2 The reference render through pyntpot: `0dfffcca...` pinned (sequential; a mismatch stops the run)
- [x] P8.3a The seam module, the offline test helper and the public-import test (upstream group 1)
- [x] P8.3b The page's SVG text helpers leave the lettering module (upstream group 1)
- [x] P8.4 The command line on pyntpot, and the cache migration (after P8.3a)
- [x] P8.5a The route chart's vector washes on pyntpot's vector layers (after P8.3a and P8.3b)
- [x] P8.5b The page's painted map on Basemap, Plates and Lettering, loaded once (after P8.5a and P8.4)
- [x] P8.6 Documents (upstream group 1)
- [x] P8.7 Delete the old engine and its tests (after P8.2 green, P8.4, P8.5b and P8.6)
- [x] P8.H Hand-off on the commit after the pre-merge `origin/main` merge: "what upstream reads" recorded in `p10-triage.md`; the two rows re-triaged

## P9. Post-port cleanup

Order: after P7.R (the 0.1.0 release, the outline's P7.4), P8, P10 (both parts) and P11.

- [x] P9.0 Plain wording for the places and the upstream, and delete the run logs (maintainer, 2026-10-26)
- [x] P9.1 Retire the banned-term test and the `personal_terms_file` option; ADR 0022 supersedes D16's enforcement clause for the post-port tree (the rule stands)
- [x] P9.2 Retire the exemptions mechanism; ADR 0023
- [x] P9.3 Delete `make_golden_old.py` and the last `ty` exclude
- [x] P9.4 Delete `design-sources.md` once `references.md` covers it

## Post-port roadmap

Not part of the port. Each item becomes its own spec under `specs/` when it is taken up
(maintainer, 2026-10-23, `p7-research.md` section 9).

- [x] A public SVG reader in `ink` (#74, `specs/014-read-svg-drawings/`)
- [ ] Themes shipped in the package and chosen by name (`docs/features/maps-named-themes.md`)
- [ ] A wider command line: theme cloning and checking, reference sheets, lettering, SVG drawings (`docs/features/cli-wider-commands.md`)
- [ ] Bring the README hero to 5 of 5: small cover patches and the river-start blob (`docs/issues/maps-cover-small-patches-speckle.md`, `docs/issues/maps-river-start-pools-into-a-blob.md`)
- [ ] A gallery painting every brush id, lettered with its id (`docs/features/docs-brush-id-gallery.md`)
- [ ] One pigment registry of `Pigment` objects; layers, brushes and themes take a pigment by name and resolve it, with overrides (`docs/features/ink-one-pigment-registry.md`)
- [ ] A gallery of every pigment, with names, aliases and glazes (`docs/features/docs-pigment-gallery.md`)
- [x] A preview card for map styles that holds every feature and awkward interaction (#79: `specs/008a-theme-preview-card/`)
- [x] Retire Lynmouth as the test place once the API and the goldens are stable, moving the goldens and tests to the focus places (`docs/features/tests-retire-lynmouth.md`) (`specs/019-tests-off-lynmouth/`, ADR 0103; the note is deleted)
- [x] Faster painting and gates: the golden run in minutes, not half an hour (#81: `specs/002-parallel-gates/`, `specs/003-painter-hot-paths/`)
- [ ] Themes in YAML that declare only their overrides over a base theme (`docs/features/maps-themes-as-overrides.md`)
- [ ] Brushes and pigments declared as data (`docs/features/ink-data-driven-brushes-and-pigments.md`)
- [x] Review every example for clarity and code smells: prose, code or terms (#63; the findings are in `specs/005-feature-scoping/review/04-examples.md`)
- [ ] Show a term's glossary definition where the docs use it (`docs/features/docs-glossary-in-place.md`)
- [ ] Picture grids of what changing each setting does (`docs/features/docs-variable-effect-grids.md`)

## P10. Triage and address the port's issues

Order (maintainer, 2026-10-07; `plan.md` P10, "Order and parallelism"): P10.0, P10.1, P10.2 (the one stop point), then part 1 (the release blockers and every fix no upstream render can reach, the later slices P10.12 and P10.13 among them) on `p10-triage`, one PR; then P11, which starts only after part 1 has landed on `main`; then P10.R tags 0.0.1 (own `release-0.0.1` branch and PR, after P11 merges); then P8 consumes it, and the orchestrating session records "what upstream reads" in `p10-triage.md`; then part 2 (every fix an upstream render may reach, the later slices P10.14, P10.15, P10.16 and P10.17, the private-name renames, then the later slices P10.18 and P10.19, in that order, before the `p10-fixes` PR merges) on `p10-fixes`, branched from `main` at the tag or later; then the golden group P10.11 on `p10-golden`, from `main` after that merge; then P7 and P9. Part-1 slices whose rows are `fix` at P10.1 may run while the P10.2 list is open. Conditional slices run only under the answers `plan.md` names.

- [x] P10.0 Fatten P10 into slices; plan-reviewer pass
- [x] P10.1 Triage table `specs/001-port/p10-triage.md`: one row and one outcome per issue; dispatch the Mutation workflow once on `main`
- [x] P10.2 Maintainer decisions Q1 to Q14: answers recorded and re-triaged

### Part 1 (before P8)

- [x] P10.3a The labels switch no longer gates the attribution (release blocker, D8)
- [x] P10.3b prek in the dev group, and the hooks in CI (release blocker, Verification 1)
- [x] P10.3c Cite the ink reservoir and pigment separation, and the blurred-mask rim if Q7 (C) or (A) (release blocker, D24)
- [x] P10.3d One commit trailer rule (Q1)
- [x] P10.4a Delete the duplicate benchmarks
- [x] P10.4b Rename `edt` to `chamfer_distance`; delete `point_to_segment`
- [x] P10.5a The outline route narrows the nib; delete `_radii`
- [x] P10.8 Mark the slow CLI test golden
- [x] P10.9 Docs and terms: non-canonical terms, the OpenTopoData question, rule seven in tests; display pixels (Q2), "sheet" and "map" kept apart everywhere (Q10, widened)
- [x] P10.12 Cap the mutation run's memory (later issue; part 1)
- [x] P10.13 Test identifiers say map, not sheet (later issue; part 1, after P10.9)

### Release

- [x] P10.R Tag 0.0.1 after P11 merges: version and changelog on `release-0.0.1`, `v0.0.1` pushed after the maintainer confirms (PyPI only if Q14 (2)); ticked by the tag record on `p10-fixes`

### Part 2 (after P8 and its "what upstream reads" record)

- [x] P10.4c The deposit drops corners off the accumulator
- [ ] ~~P10.5b Route-ink names follow the route ink (if Q5 (2); ADR 0024); a missing glyph advances as the face's space (if Q3 (2))~~ Not run: Q5 and Q3 were answered (1), so both members are closed (P10.2)
- [x] P10.6 Maps lettering: landmark cap, span side sign, `Label.as_dict` (by the upstream-read record); ~~rung order if Q11 (1)~~ (removed: Q11 answered (2), row closed)
- [x] P10.7 Other maps: `tunnel=no`; route constants if Q8 (a), by the upstream-read record
- [x] P10.14 Say track and box, not run and ride, in docstrings and comments (later issue; part 2, after P10.6 and P10.7)
- [x] P10.15 Pin that a place off the map is dropped (later issue; part 2, after P10.7 and P10.14)
- [x] P10.16 `fetch` raises `FetchError` when a provider cannot answer (later issue; part 2, parallel, before P10.10c; ADR 0028)
- [x] P10.17 The ink stroke's Mark becomes StrokeProfile (later issue; part 2, beside P10.10b, before P10.10c)
- [x] P10.10a Public names for what other modules import: `ink` (if Q9 (a))
- [x] P10.10b Public names for what other modules import: `letters` (if Q9 (a))
- [x] P10.10c Public names for what other modules import: other `maps` (if Q9 (a) or (b))
- [x] P10.10d Public names for what other modules import: `maps.lettering` (if Q9 (a))
- [x] P10.18 The provider errors are public, and `Cache.ensure` wraps them (later issue; part 2, after P10.10d and P10.17, before the `p10-fixes` PR merges; ADR 0029)
- [x] P10.19 Say track, not session or rider, in the lettering (later issue; part 2, after P10.18: `CHANGELOG.md`)
- [x] P10.11 Golden group, one regeneration window for the half-pixel fix (`ink-pad-lay-half-pixel-shift`, Q12 widened by the maintainer 2026-10-21); ADR 0025; on `p10-golden` after the `p10-fixes` PR merges; then step 3, the smoke lock compared within the golden bound on CI (`tests-smoke-lock-cpu-bound`, ADR 0030)

## P11. Widen the public API for primitive-first tutorials

Order: after P10 part 1 has landed on `main` (not merely after P10.1), and before P10.R, P8 and P7.1 (plan.md, P11, "Order"). One branch `p11-public-api`, one PR; P11.1 first, then the parallel groups of plan.md P11, "Order and parallelism", each slice in its own detached worktree, landed by the orchestrating session.

- [x] P11.0 Fatten P11 into slices; plan-reviewer pass
- [x] P11.1 The foundation: ADR 0026 amending 0007, the layer `__all__` pins, the examples harness (sequential)
- [x] P11.2a Promote the ink names for marks and pigment; `Layer` becomes `PigmentLayer` (parallel group 1)
- [x] P11.2b Move `paper_plate` into `ink`; add `save_image` (parallel group 1)
- [x] P11.3 Promote the letters names; `plate` becomes `nib_plate` (parallel group 1)
- [x] P11.4 Promote the fetch cache and the shipped providers through `pyntpot.maps` (parallel group 1)
- [x] P11.5a Tutorial scripts for the ink rungs (after P11.2a and P11.2b)
- [x] P11.5b Tutorial scripts for lettering and composition (after P11.2a, P11.2b and P11.3)
- [x] P11.5c Tutorial script for the route map (after P11.4)
