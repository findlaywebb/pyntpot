# Architecture Decision Records

One file per decision, `NNNN-title.md`, append-only (supersede, don't rewrite). Add an ADR
for any change to a boundary, a port, or a public API surface. A red architecture gate is
the contract speaking — change the ADR first, then the checks, never the other way round.

## Index

| ADR | Decision |
|---|---|
| 0001 | Agentic gates |
| 0002 | Layered package, enforced by import-linter and AST tests (its YAML ban is lifted for `maps` by 0069) |
| 0003 | Card frame and typed seam |
| 0004 | Provider protocols, usage limits and the fetch cache key |
| 0005 | Style groups (its class-defaults rule is superseded by 0069: the defaults are the default look) |
| 0006 | Golden regeneration |
| 0007 | Public API (its "re-exported from `_port` until the split" sentence is history: the engine names now come from `ink` and `letters`, see 0010; amended by 0073: its façade's `Sheet` and `wash` take keywords) |
| 0008 | Hand writes settings |
| 0009 | Candidates |
| 0010 | Layers contract and the end of the port package |
| 0011 | Coverage baseline |
| 0012 | Mutation threshold |
| 0013 | The name and the layered package (points to 0002, 0010) |
| 0014 | How the code was ported |
| 0015 | Pydantic at the boundary only (0069 adds `ruamel.yaml`, also `maps` only; 0070 adds palettes and `.gpl` files to what `maps` reads, and keeps `ink`'s pigment registry as Python tables) |
| 0016 | Providers as protocols, attribution on by default (points to 0004) |
| 0017 | The fetch cache key (points to 0004) |
| 0018 | Build backend and versioning |
| 0019 | The upstream SVG page consumes public pipeline stages (points to 0007) |
| 0020 | The default style is the resolved one (points to 0005; superseded by 0069) |
| 0021 | Every technique cites its source |
| 0022 | Retire the banned-term test (supersedes D16's enforcement clause) |
| 0023 | Retire the exemptions mechanism (ends D5's interim relaxation) |
| 0025 | Second golden regeneration |
| 0026 | Widen the public API (amended by 0073: `brush_from_id` takes `scale`, `style` and `override` by keyword, and `NibGroups` has defaults (rules 5 to 11, in 010a)) |
| 0027 | Candidate export, vector layers and route ink (its independent `label_route_ink` is amended by 0070 rule 18: a fed route colour also letters the markers; amended by 0073: a caller reads the key from `basemap.key` (rules 5 to 11, in 010a)) |
| 0028 | Fetch wraps provider errors |
| 0029 | Provider errors public and the cache wraps |
| 0030 | Smoke lock tolerant on CI |
| 0031 | Third golden regeneration: the East Lyn label |
| 0032 | Focus-place fixtures (amends D10; amended by 0072 for `preview/`) |
| 0033 | Docs images and examples (amends 0006 and 0026) |
| 0034 | A docs site on GitHub Pages (amends D13) |
| 0035 | Lettering name tags (amends 0005) |
| 0036 | Fourth golden regeneration: the engine fixes of revision round 1 |
| 0037 | Showcase style fields (amends 0005; its `opacity` note is amended by 0069) |
| 0038 | Journal notes |
| 0039 | Painter's pigments |
| 0040 | Fetch margins (amends 0004 and 0029) |
| 0041 | Readable attribution: the fifth golden regeneration |
| 0042 | Conventional PR titles drive the changelog |
| 0043 | Lossless plate effort: faster opaque plates, same pixels |
| 0044 | No pre-release Python job (amends D4) |
| 0045 | Cover rings fill as a union: the sixth golden regeneration |
| 0046 | One route ink (amends 0005, 0026, 0027 and 0037; its `style` field is renamed `drawn_as` by 0069; its dropped casing, glow and shadow return as a typed effect stack, and `with_route_ink` also sets the marker ink, by 0070) |
| 0047 | Names on the paper and off the water: the seventh golden regeneration |
| 0048 | The label ink token (amends 0008 and 0026) |
| 0049 | A generator per item: the eighth golden regeneration |
| 0050 | The coast cut at the card edge: a golden regeneration |
| 0051 | The classic paper lock is tolerant too (applies 0030) |
| 0052 | Golden diff images in the PR body (amends 0006 and 0036) |
| 0053 | Education land is built ground: a golden regeneration |
| 0054 | Small cover patches fold into their neighbours: a golden regeneration |
| 0055 | A nib width that does not flicker: a golden regeneration |
| 0056 | Terminal tails kept and crossings written through: a golden regeneration |
| 0057 | One stroke for a retraced leg: a golden regeneration (amends 0007 and 0036) |
| 0058 | Whole streams and no stubs: a golden regeneration |
| 0059 | The organic drift is rescaled about its own mean: a golden regeneration |
| 0060 | The pen's set-down blot stays on its stroke: a golden regeneration |
| 0061 | A reloaded nib swells back: a golden regeneration |
| 0062 | A stroke that enters at the card's edge is not set down: a golden regeneration |
| 0063 | Long landmark names rank last: a golden regeneration |
| 0064 | A leader is priced for crossing the route: a golden regeneration |
| 0065 | A name set along water keeps its letters off it: a golden regeneration |
| 0066 | The backing wash fades out from the letters: a golden regeneration |
| 0067 | A leader's pin is an open ring facing its leader: a golden regeneration |
| 0068 | One public surface (amends 0004, 0005, 0007, 0026 and 0027; amended by 0073: `wash` takes `body`, `pool` and `options` by keyword, and `Basemap` gains a required keyword-only `key` (rules 5 to 11, in 010a); amended by 0077: `Label` and `Span` are frozen and lose six search-only fields; amended by 0078: `Features` returns a `FeaturePayload`) |
| 0069 | Themes are YAML overrides of one model (supersedes 0020; amends 0002, 0005, 0015, 0037, 0046 and 0068; amended by 0070: a colour may be a pigment name or an alias, `COLOUR_FIELDS` goes, and route effects are one effect stack split at load) |
| 0070 | Line effects and one pigment registry (amends 0015, 0027, 0046 and 0069) |
| 0071 | Golden regeneration: one route colour, pigments that carry their transparency, and bold's cased route (applies 0070 rules 17 and 18) |
| 0072 | A preview fixture in the Lynmouth box (amends 0032 for `preview/` only: made up, not recorded; real names at made-up places; Lynmouth's box; 600,000 bytes) |
| 0073 | Boilerplate-free calls (amends 0007, 0026, 0027 and 0068; rules 5 to 11 land in 010a) |
| 0074 | The elevation credit follows the dataset (amends 0016 and 0068: `OpenTopoData` gains `with_credit`, and the basemap's elevation source line is the provider's credit text) |
| 0075 | A theme's numbers are range-checked at load (amends 0069: one table of ranges in `maps.theme_ranges`, checked by the theme checker and written into the schema) |
| 0076 | Names say what a thing is (amends 0008, 0026 and 0068: `trace` for `route` on a hand, `backing_wash` for `wash` on a setting and a mark, `points_of_interest` for `places` on `fetch`, the basemap and the vector layers; the lettering's rail; its exception for `FaceStyle.label_route` and `NibStyle.label_wash` is ended by 0083) |
| 0077 | Lettering returns frozen records: `Label` and `Span` are frozen, the placer works on private drafts, and six search-only fields leave the public records (amends 0068) |
| 0078 | A typed features payload: `Features` returns `FeaturePayload` records, the cache stores the payload's own JSON, and the file names and the key stay (amends 0068) |
| 0079 | The staircase ripple bound is the whole tent's; a cut tent has twice it (amends 0055's pinned staircase property: 0.12 a window or more from a stroke's ends, 0.24 at them; no pixel moves) |
| 0080 | Command and option names of the wider command line (amends 0069: `pyntpot theme list`, `check` and `new`; on `pyntpot map`, `--size`, `--route-colour`, `--route-width`, `--landmarks` and `--offline`; exit status 1 for a file or a fetch, 2 for an argument or a theme; results on standard output) |
| 0083 | A generator per glyph, and the face and the nib say trace and backing wash (amends 0008's draw order and extends 0049 to the hand: a name's generator gives the pen's tilt, a flat block's tilt and one seed, and each glyph draws from a keyed generator of its own; ends 0076's exception: `FaceStyle.label_trace` and `NibStyle.label_backing_wash` with its three siblings, which moves every style's lettering digest; every lettered image moves once) |
| 0084 | The sea's blooms keep clear of the shore (amends 0068: `Blooms` gains `edge_clear`, 0 by default; the map painter seats the sea's backruns 1.6 base radii from its shore; every card with a sea moves) |
| 0085 | A stroke's density and pigments may change along it (amends 0068: `pyntpot.ink` gains `stamp_along`, `Along`, `pigment_densities` and `ink_aux`; no pixel moves) |
| 0086 | A smoothed stroke may hold its ends (`BrushStyle` gains `stroke_hold_ends`, off by default; no pixel moves) |
| 0087 | An SVG reader in `ink` (amends 0068: `read_svg`, `Shape` and `PigmentRegistry.nearest`; written on the standard library and fontTools, no new dependency; what it cannot paint faithfully is refused, and a file is untrusted input) |
| 0088 | Golden regeneration: a generator per glyph, and sea blooms clear of the shore (applies 0083 and 0084; 64 docs images and Lynmouth's wash, lettering and map move once) |
| 0089 | Placement prices are a theme's, a report says why, and a repair pass is a switch (`PlacementStyle` under `lettering.placement`; no digest and no pixel moves) |
| 0090 | No backing wash under pins and leaders (amends 0008; a leader no longer lays a pale band over a lake; every map with a pinned name moves once, along its leaders) |
| 0091 | The place a route starts in is always lettered, and a crowded name is seated further out (amends the settlement rules of 0063's window and the one price for a road; the nearest settlement within 1000 m of the first point is added last and takes no slot; a name across six roads or more moves to a seat across fewer than half as many, if its leader is no worse; Lynmouth's card and Oxford's move once) |
| 0092 | A theme sets the order land cover paints in (amends 0005: `cover_order` leaves `CONSUMER_ONLY` and joins `CoverStyle`; quads stay on top by default; no pixel moves) |
| 0093 | A theme chooses the pin at the end of a leader (amends 0067: the open ring facing its leader is the default; `LetteringStyle` gains `pin_icon`, `pin_turns`, `pin_angle_deg`, `pin_size_mult` and `pin_gap_mult`; no pixel moves) |
| 0094 | Water-lines are contours of the distance from the shore (`BasemapStyle` gains `water_lines`, 0 by default, and its gap, growth, width and brush; no pixel moves) |
| 0095 | A bridge breaks the painted water under its road (amends 0068: `pyntpot.maps` gains `Bridge`, `Layers` gains `bridges` and `BasemapStyle` `bridge_gap_px`, 0 by default; no base hash and no pixel moves) |
| 0096 | A lake's blooms fit inside it (amends 0084: the lakes' backruns take the sea's clearance and are sized to the widest water; cards with a lake move) |
| 0097 | The nib may follow the writing line (`NibStyle` gains `label_pen_follows_line`, off by default, and `Mark` gains `line_angle`; no pixel moves) |
| 0098 | A name's path may be an array, and the brush ids are public (amends 0068: `Setting.path` takes any sequence of points or an `(n, 2)` array and keeps a tuple; `pyntpot.ink` gains `brush_ids`; no pixel moves) |
| 0099 | A style copied with some fields changed (amends 0068: `Style` gains `with_fields`; no pixel moves) |
| 0100 | Golden regeneration: the spirograph as one stroke, and two nib figures through `letter_over` (applies 0085; three docs images move) |
| 0101 | Sheets, words and drawings from the command line (amends 0068, 0080 and 0087: `pyntpot sheet`, `letter` and `drawing`, and `pyntpot map --place` and `--road`; `pyntpot.ink` gains `paint_drawing`, `pyntpot.letters` gains `paint_word`, `paint_pigment_sheet`, `paint_brush_sheet`, `write_over`, `label_grid` and `LabelStyle`; no pinned image moves) |
| 0102 | Golden regeneration: label seats, bare pins and leaders, and lake blooms (applies 0090, 0091 and 0096; 24 docs images and Lynmouth's wash, lettering and map move) |
| 0103 | The test place is Ambleside (amends 0032, 0072 and D10: the Lynmouth fixture and goldens are deleted, the coast is proved by the preview fixture and Skye, and the preview's box is open to its own files alone; the parity goldens and one docs image are of another place, and the look does not change) |
| 0104 | One shared paint of the default map (follows 0103: a session-scoped `default_paint` hands out copies, a write to it fails the run, and an architecture test names every fixture wider than a module; no pinned image moves) |
| 0105 | Docs image regeneration: four figures that show their point (follows spec 021; four docs images move, no map golden does) |
| 0106 | Washes from fields (amends 0068: `wash` takes arrays for `body` and `pool`; `pyntpot.ink` gains `charge` and `wash_cells`; no pixel moves) |
| 0107 | Pen shading (amends 0068: `pyntpot.ink` gains `hatch` and `ink_lines`; no pixel moves) |
| 0108 | Salt, resist and spatter (amends 0068: `pyntpot.ink` gains `salt`, `resist` and `spatter`; no pixel moves) |
| 0109 | Letterforms as masks, and a name set about the middle of its path (amends 0068 and 0098: `Hand` gains `cover`, and a `Setting` along a path takes any `align`; no pixel moves) |
| 0110 | A wash worked while it is wet (amends 0068 and 0114: `Sheet` gains `kind` and `height`, and `pyntpot.ink` gains `WetWash`, `Behaviour`, `BEHAVIOURS` and `fill_paths`; no pixel moves) |
| 0111 | Period lettering (amends 0068, 0098 and 0109: six faces by name, `inscribe`, `lettering_density`, `InkingStyle`, `measure_setting`, `paragraph`, `mixed_line`, and four more fields on `Setting`, `face`, `small_caps`, `rise` and `word_space`; no pixel moves; a `weight` for heavy titles and `CRAYONED`) |
| 0112 | Lines, tints and borders as a draughtsman drew them (amends 0068, 0107 and 0114: `ink_lines` takes a `Pen` and follows `Sheet.scale`; `pyntpot.ink` gains `Pen`, `ruled`, `dashes`, `stipple`, `grid_lines`, `box_lines`, `brace`, `arrow`, `engraved_border`, `tint`, `TintKind`, `misfit` and `hand_colour`, and `pyntpot.letters` gains `axis`, `scale_bar`, `leader`, `LabelledLines`, `TickStyle` and `Turned`; no pixel moves) |
| 0113 | Drawings redrawn, varied, placed and painted by recipe (amends 0068, 0087 and 0101: `pyntpot.ink` gains `redraw_line`, `redraw`, `vary`, `warp`, `placed`, `select`, `write_svg`, `Recipe`, `read_recipe`, `drawing_layers`, `paint_by_recipe` and their records, and `Gradient`; `Shape` gains `groups`, `from_points`, `from_mask`, a gradient, opacities and dashes; `read_svg` reads `use`, `style`, gradients, opacity and dashes; no pixel moves) |
| 0114 | Five gaps in the ink engine (amends 0068: `Sheet` gains `damp` and `scale`, and lengths handed to a function with a sheet are full-size pixels; no pixel moves) |
| 0115 | The picture gallery (amends 0026, 0033 and 0034 for finished pictures: a script and an entry each in `examples/pictures/`, generated pages in `docs/pictures/`, budgets of their own, 25 MB in all, and a pin by block means taken before encoding; the ten showpieces move there and no pixel does) |
| 0116 | Chinese and Japanese ink (amends 0068 and 0070: `pyntpot.ink` gains `Tuft`, `Dip`, `BrushStroke`, `BrushMark`, `brush_mark`, `lay_strokes`, `INK_TONES`, `cut_block`, `print_block`, `Impression`, `wood_grain`, `bokashi` and `emboss`, and the registry five pigments; no pixel moves) |
| 0117 | Charts by hand (amends 0010, 0026 and 0068: a new package, `pyntpot.charts`, beside `maps`; a chart is a value made of parts on a panel, painted in a manner; 42 public names; no pixel moves) |
| 0118 | An atlas (amends 0010, 0026, 0068 and 0117: a new package, `pyntpot.atlas`, beside `maps` and over `charts`; `charts` gains `PanelLike`; countries and coasts are carried, from Natural Earth; no pixel moves) |
| 0119 | Hachures in rows (amends 0068: `pyntpot.ink` gains `hatch_rows`, `HatchedRows` and `Light`; no pixel moves) |
| 0120 | A gallery that is hung (amends 0115 and 0034: on the site the gallery's pages are replaced by hung ones and each picture has a page of its own; entries gain `hang`, `front`, `label` and `beside`; details and the rooms' names are committed, inside the budgets there are; tiles and stages are painted after the publish, which then runs again) |
