# Changelog

All notable changes to this project are documented here. How to use what they bring is on
[the documentation site](https://findlaywebb.github.io/pyntpot/).
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

### Documentation

- The [gallery](https://findlaywebb.github.io/pyntpot/pictures/) is hung in rooms, with a page for each picture. A picture opens at full size and zooms
  from the whole sheet to four times that, many can be stepped through as they were painted, and three charts say the figure behind a mark. The index
  sorts all 76 by room or by what they were painted with, and narrows as you type. A picture that the server loses is asked for again, and the
  stages are there before the slider is touched.
- The gallery's chart of the wealth of Black households has a red line for the Black share of the population.
- The README opens on finished pictures and links to [the documentation site](https://findlaywebb.github.io/pyntpot/), and so do the pages
  of `docs/` when they are read on GitHub.

## [0.4.0] - 2026-12-28

Charts drawn by hand from a table of figures, a wash you can work while it is wet, a soft brush for
Chinese and Japanese ink, period lettering, drawings redrawn so that they look drawn, maps of countries,
continents and the Earth, and a gallery of 76 finished pictures. Maps paint as they did in 0.3.1. Pictures, examples and how to upgrade:
[What's new in 0.4.0](https://github.com/findlaywebb/pyntpot/blob/main/docs/releases/0.4.0.md).

### Breaking changes

- Eleven pigment names are new: `chinese_white`, `lead_white`, `titanium_white`, `naples_yellow`,
  `blue_verditer`, `potters_pink`, `pine_soot`, `oil_soot`, `cinnabar`, `azurite` and `malachite`. A
  theme, a palette or a `.gpl` file with a pigment or an alias of its own by one of these names is
  refused, with a message that says what to write instead.

### Added

Charts:

- `pyntpot.charts`, a new package. A `Chart` is a list of parts laid out on `Panel`s, and
  `paint_chart` draws it in one of three manners, `COPPER_ENGRAVING`, `LITHOGRAPH` and `GOUACHE`, or in
  one of your own. The parts are `Curve`, `Between`, `Bars`, `Striped`, `Wedges`, `Spans`, `Coil`, `Tallies`,
  `FlowBand`, `Lines`, `Shapes`, `Grid`, `Axis`, `Key`, `ScaleBar`, `Frame`, `Title`, `Note` and `Paragraph`.

Maps of large places:

- `pyntpot.atlas`, a new package, with the world's coasts, countries, rivers, lakes and cities carried in it. A
  `MapPanel` lays out a country, a continent, a globe or the world, and goes in a `Chart` with the parts `Land`, `Sea`,
  `Rivers`, `Lakes`, `Cities`, `Names`, `Graticule`, `DegreeFrame`, `Hachures`, `ReliefWash`, `Tints` and
  `Isolines`. `Shaded`, `Discs`, `Dots` and `Flows` show figures for countries, with `StepsKey` and
  `AmountKey`. `disputed=` says which country a disputed place is counted in.

Washes and paper:

- `WetWash`: water and pigment moving over the paper, worked in stages with `lay`, `fill`, `wait`,
  `tilt`, `lift` and `dry`. `fill_paths` fills many outlines at once, and `BEHAVIOURS` holds how each pigment
  settles.
- `Sheet` takes a `kind` of paper (`hot`, `cold`, `rough`, `xuan`, `washi`, `silk`), a `scale` for a small proof
  with the print's own grain, and `damp`, how wet it is.
- `wash` takes an array for `body` and for `pool`. `charge` drops colour into a wet wash, and
  `wash_cells` paints washes that touch.
- `salt`, `resist` and `spatter`.
- `PAPERS`, six toned and dark papers, `pastel`, and eleven pigments that cover.
- `filled`, `blurred`, `ramp`, `resized`, `edge_distance`, `line_distances` and `rise_angle` make masks and
  fields from outlines.

Lines and brushes:

- `Pen`, a nib, pencil or crayon, and `ink_lines`, which draws many lines at once with a pen or a brush.
- `hatch`, `hatch_rows`, `stipple`, `tint`, `hand_colour` and `misfit` for tone and for colour laid by hand.
- `ruled`, `dashes`, `grid_lines`, `box_lines`, `engraved_border`, `arrow` and `brace`.
- `Tuft`, a soft round brush, with `Dip`, `BrushStroke`, `brush_mark` and `lay_strokes`; and `cut_block`,
  `print_block`, `bokashi`, `emboss` and `wood_grain` for prints from the block.

Drawings:

- `redraw`, `redraw_line`, `vary`, `warp`, `placed` and `select` loosen, vary, bend and copy the shapes of an SVG,
  and `write_svg` writes them back. `read_svg` reads style sheets, gradients and groups.
- `paint_by_recipe` and `pyntpot drawing --recipe`: a TOML file that says how each kind of part is drawn
  and coloured.

Lettering:

- Five more faces, `engraver-roman`, `engraver-italic`, `copperplate`, `quick-cursive` and `notebook-cursive`,
  asked for by name; `pyntpot letter --font` takes the names too.
- `inscribe` fills a face's letters with ink, with small capitals, kerning and a style of inking;
  `paragraph`, `mixed_line` and `measure_setting` lay text out.
- `axis`, `scale_bar` and `leader` letter a scale.
- `Hand.cover` gives letters as a mask, and a name along a path can be centred on it.

### Changed

- Letters drawn with a nib over 40 pixels wide keep their strength, with no dark joins. They came out
  pale.
- `read_svg` refuses a drawing past set limits of nesting, points, rules and strokes, and says which.

### Fixed

- `fluid_modulate` works on a sheet under 32 pixels a side.
- `Hand` sets a character its face lacks as its nearest likeness, or leaves a gap and logs a warning
  that names it. It left a gap and said nothing.

## [0.3.1] - 2026-12-26

The documentation shows what it describes. The package's code is the same as in 0.3.0, so nothing
you have written needs to change.

### Changed

- The guide to [writing a theme](https://findlaywebb.github.io/pyntpot/how-to/write-a-theme/) shows
  a picture for each snippet, the pins at the end of a leader among them, and paints central Oxford
  in every packaged theme.
- The other guides, tutorials and reference pages gain 34 pictures: a map taken apart stage by
  stage, one map at each value of a style field, and the same map before and after a change.

### Fixed

- Numbered steps keep their numbers on the documentation site. In 22 guides every step was 1.
- The guides say that a seed can move a name, that `hillshade_mode` and `sea_style` change only
  the vector layers, and which part of a map each plate holds.

## [0.3.0] - 2026-12-26

Themes become short YAML files with four looks in the package, lines take casings, glows and
shadows, water takes shore lines and bridges, and the command line paints words, SVG drawings
and colour sheets. 0.2.0 was never uploaded to PyPI, so this is the first release there since
0.1.0 and holds the changes under 0.2.0 too. Pictures, examples and an upgrade table:
[What's new in 0.3.0](https://github.com/findlaywebb/pyntpot/blob/main/docs/releases/0.3.0.md).

### Breaking changes

Themes:

- A theme is a YAML file that names a base with `extends` and gives only what it changes. A
  TOML theme is refused with a pointer to the conversion guide. `Style.from_toml` is replaced
  by `Style.from_yaml` and `Style.from_theme`.
- `route_ink.style` is `drawn_as`. `face.label_route` is `label_trace`, and `nib.label_wash`
  and its three siblings are `label_backing_wash`. A theme with an old key is told the new one.
- A cover class binds a pigment that carries its own transparency, and
  `paper.pigment_transparency` is gone.
- A theme with an unknown key, a wrong type or a number out of range fails when it loads.

Python:

- `Sheet` takes every argument by keyword, width first: `Sheet(w=, h=, gran_px=, seed=)`.
- `wash` takes `body`, `pool` and `options` by keyword, and `body` is the new name of `base`.
- `brush_from_id` takes `scale`, `style` and `override` by keyword; `scale` defaults to 1 and
  `style` to the default look.
- Every style group is keyword-only. `PaperStyle()`, `WashStyle()` and `BrushStyle()` with no
  arguments now paint the default look.
- `Setting.wash` and `Mark.wash` are `backing_wash`, and `Hand`'s `route` is `trace`.
- `fetch` and `vector_layers` take `points_of_interest`, not `places`, and `Basemap` and
  `VectorLayers` carry it under that name.
- A `Basemap` carries its cache key as `Basemap.key`; one built by hand passes `key=`.
- `letter` returns frozen `Label` and `Span` records, without the fields only the search used.
- A `Features` provider returns a `FeaturePayload` of records, not Overpass JSON text.
- `Annotations.roads` replaces the roads the map picks, takes a road of any class, and raises
  `ValueError` for a name no drawn road carries.

Pictures:

- Each letter of a name draws from a random generator of its own, so lettering leans a little
  differently from 0.2.0, and some names and blooms sit elsewhere.

### Added

Themes:

- Four packaged themes, `pen-and-ink`, `sepia`, `bold` and `winter`, chosen with `Style.named`
  or `--style`.
- A wrong theme lists every problem with its file, line and key, and the nearest right name. A
  JSON Schema gives completion and checking in an editor.
- A colour may be a pigment's name or an alias. A theme may add pigments and take a palette,
  read from YAML or a GIMP `.gpl` file.
- Line effects: a casing, glow, shadow or reserve for each class of line and for the route, with
  the presets `cased`, `halo` and `lifted`, and `casing_unions` to case several classes as one.
- `basemap.water_lines` draws fading lines that follow the shore, and `basemap.bridge_gap_px`
  carries a road mapped as a bridge over the water.
- `cover.cover_order` sets which land cover paints over which, `lettering.pin_icon` chooses the
  pin at the end of a leader, and `nib.label_pen_follows_line` turns the nib with the line.
- `lettering.placement` holds every price the label placement uses, and
  `lettering.placement_repair` turns on a second pass.

Command line:

- `pyntpot map` takes `--size`, `--route-colour`, `--route-width`, `--landmarks`,
  `--place`, `--road`, `--offline` and `--placement-report`, and `--style` takes a packaged
  theme's name as well as a file.
- `pyntpot theme list`, `check` and `new`; `pyntpot letter`, `drawing`, `sheet pigments` and
  `sheet brushes`; and `pyntpot placement compare`.

Python:

- `read_svg` and `paint_drawing` read and paint an SVG drawing, and `PigmentRegistry.nearest`
  finds the pigment closest to a colour.
- `stamp_along` changes a stroke's width, density and pigments along its length.
- `casing`, `glow`, `shadow`, `reserve` and `pen_casing`, the line effects for any picture.
- `letter_over` letters over an image in one call, `nib_rgba` returns the nib plate in memory,
  and `paint_word`, `paint_pigment_sheet`, `paint_brush_sheet` and `label_grid` paint what the
  commands do.
- `PIGMENT_REGISTRY`, `pigment` and `Colour`: one registry of the 25 pigments, and one type for
  every colour.
- `Canvas.pixels`, `Style.with_fields` and `brush_ids`; a `Setting`'s path may be an array;
  `BrushStyle.stroke_hold_ends` and `Blooms.edge_clear`.
- `placement_report`, `draw_placement`, `compare_placements` and `draw_comparison` say why each
  name sits where it does.
- Every type a public signature names is exported, the `Features` and `Elevation` protocols
  among them.

### Changed

- The place a route starts in is always lettered.
- A name lying across six or more roads moves to clearer ground when there is some in reach.
- Pins and leaders take no backing wash.
- The bold theme cases its route.
- Lettering a map takes about a third less time.

### Fixed

- The elevation credit names the dataset the elevations came from.
- The blooms of the sea and of a lake are no longer cut by the shore.
- A route colour given by the caller also inks the start and finish markers.
- The attribution stays sharp in a style whose plates are lossy.
- A key missing from a theme takes the base theme's value.
- A missing or bad input file prints one error line, not a traceback.

## [0.2.0] - 2026-11-03

Prepared but never tagged or uploaded to PyPI; 0.3.0 is the first release with these changes.

Mostly fixes from the round of map critiques after 0.1.0: names keep off the water and the
route, rivers and coasts run cleanly to the card edge, retraced legs and small cover
patches no longer clutter a map, and painting is about twice as fast. Every painted image
differs from 0.1.0.

### Breaking changes

- Every painted image differs from 0.1.0. Each ring, stroke and bloom draws from a random
  generator of its own, keyed to what it paints, so changing one mark no longer moves the
  others; the map fixes below move pixels and label positions too.
- A route has one ink. `Style.route_inks` and the `route_ink()` method are replaced by the
  field `Style.route_ink`, which holds only the keys the compose step reads. A theme that
  names a route casing, glow, shadow or an `effect` table is rejected when it loads.
- The default ink token "map" is renamed "label". A caller's "map" token still paints in the
  label ink.
- A retraced leg of the route is drawn as one stroke, not two lines side by side (ADR 0057).
  `strand_gap_px` is now `strand_merge_px`, and `separate_strands` is now `merge_strands`.

### Added

- A theme's `[cover] min_patch_px` folds cover patches smaller than it into their largest
  painted neighbour, so a map is not speckled with slivers of wood and field (ADR 0054).
- A leader's pin is an open ring facing its leader, so the ring and its line read as one
  mark rather than a dot with a line attached (ADR 0067).

### Changed

- Painting skips the work on empty pixels: the Lynmouth card paints in 22 s instead of 56 s
  and peaks at 926 MB instead of 1688 MB, with the same pixels.
- Opaque lossless plates are written at WebP method 1: the same pixels, slightly smaller
  files at map size (ADR 0043).

### Fixed

- Names keep off the water. A flat name is measured with its kind's letter spacing, a river
  or road name with no room on the paper is dropped, and flat names, the leader swap and
  names set along a river are all priced for the water under their letters.
- A leader is priced for crossing the route past its pin, so leaders no longer cut across
  the route.
- A landmark name too long to letter ranks after the names that fit.
- The backing wash behind a name fades out from the letters, with no pale box round it.
- The letters D, Q and 3 keep their tails, and 8 is written through its waist.
- A glyph's width no longer flickers along a name, because the nib's direction is smoothed.
- A reloaded nib swells back instead of stepping, and a pen lays its set-down blot only on
  its own stroke. A thin pen keeps its blot, fading out as the pen widens past 2.5 px.
- An organic brush's drift no longer shifts a short stroke sideways, so a small "o" keeps
  its counter open.
- Blooms spread over a wash instead of sitting along its rim.
- Rivers run to the card edge without a blot where they come in, and a stroke that enters
  at the plate's edge is not set down with a load and a blot.
- The coast is cut where it crosses the card edge, so a mainland whose coast points are far
  apart (beside Skye) is land, not sea.
- Each land cover class is filled as the union of its rings, so an inner ring wound against
  its outer one (Christ Church Meadow) no longer cuts a hole.
- Colleges and other education land are painted as built ground, with their quads and
  gardens kept green.
- Streams are kept whole, unnamed ways that continue each other are joined before being kept
  or dropped, and short loose strokes are dropped (ADR 0058).

## [0.1.0] - 2026-10-26

The first release meant for general use. pyntpot paints hand-drawn watercolour and
pen-and-ink pictures in Python: paper, washes, brushes, nibs, pigments and hand lettering,
and, built on those, a route map from a GPX track, OpenStreetMap data and elevation. This
release adds the documentation (tutorials, how-to guides, reference and essays, also built
as a site), example themes and place fixtures, and fixes how names are lettered on a map.
0.0.1 and 0.0.2 were candidates for one consumer and are not for general use.

### Breaking changes

- Maps paint differently from 0.0.2. A name set along a curve is now cut a window as long
  as the hand writes it, with its kind's letter spacing, so river, road and settlement
  names sit and break differently (the Lynmouth card letters "East Lyn" once, along the
  water, where it lettered it twice). A river's repeat that finds no window on its water
  is dropped instead of set flat. A stroke at the card's edge and a mark on a finer ink
  grid also paint differently (see Fixed). Pixels, label positions and `Lettering.labels`
  differ from 0.0.2; the fetch cache keys do not change.
- The paper browns at its edge and foxes in small rust specks by default
  (`paper_edge = "warm"`), and letters are stroked once at their junctions, so every
  painted image differs from 0.0.2 (ADR 0036).
- The data credit on a map is sized in display pixels: 13 px on a 720 px card, growing with
  the card and never under 12, and a long credit wraps at its " · " (ADR 0041).
- `pyntpot.maps.fetch` and `Cache.ensure` raise `FetchError` when a provider cannot
  answer, with the provider's error as its cause. Catch `FetchError`, not the provider's
  error.
- The reasons the start, finish, home and road labels carry (`Label.why`) say track, not
  session or rider: "where the track began", "where the track ended", "home" and "road the
  track was on".

### Added

- `BasemapStyle.name_tags`, the tags a name is read from, first one present wins (default
  `("name",)`); a style that leaves it alone keeps its digest. `examples/themes/y-fenni.toml`
  reads `name:cy` first, so the Y Fenni card letters Y Fenni, Llan-ffwyst and Afon Wysg.
- `pyntpot.maps.ProviderError` and `pyntpot.maps.ProviderBudgetExceededError`, the
  errors the shipped providers raise when they cannot answer or their budget is spent
  (ADR 0029).
- Documentation: a README, two tutorial series, how-to guides, reference pages, essays, a
  gallery, and a docs site built with MkDocs Material (ADRs 0013 to 0021, 0033, 0034).
- Example themes (`examples/themes/`: pen-and-ink, sepia, bold, winter, y-fenni) and
  example scripts that paint every image in the docs from `examples/`.
- Recorded place fixtures for Ambleside, Skye, Yr Wyddfa, Oxford and Y Fenni, with
  `make_track.py` and `record_fixture.py` to make more.
- `pyntpot.maps.FetchMargins` and `Cache(directory, margins=...)`: how far beyond the track
  the features and land cover are fetched; `pyntpot map --margin-m` (ADR 0040).
- `pyntpot.maps.JournalNote` and `Annotations.notes`: short notes written on the map at a
  point, seated before any other name (ADR 0038).
- Style fields `basemap.minor_road_classes` and `cover.relief_strength`, and a route ink's
  `blend` and `opacity` effects (ADR 0037).
- `PAINTERS_PIGMENTS` and `PAINTERS_TRANSPARENCY` in `pyntpot.ink`: ten painter's
  pigments by their tube names (ADR 0039).
- The sea is painted from closed coastline rings, so an island card has water round it.
- `draw_attribution` takes the card's render `scale`.
- A bug report form for issues.

### Fixed

- A curved name's window is measured with its kind's letter spacing, so a long name no
  longer overruns the water it is set along.
- A stroke that reaches or crosses the card's edge no longer piles its off-card ink
  onto the edge pixels (`ink.deposit`).
- Name-only landmarks beyond the cap are dropped, and a cap of 0 picks none
  (`journal_picks`).
- Span labels go on the side with more free paper for the ground span, and the other
  span on the opposite side; the side sign was reversed.
- A river or stream tagged `tunnel=no` is drawn instead of dropped.
- A mark painted on a finer ink grid (`ink_ss` above 1; the default theme's 3) is
  centred on the plate's pixels; it sat a third of a pixel up and left (ADR 0025).
- Water areas keep their islands.
- A leader line no longer crosses a name already placed.
- Landmarks leave shops out and rank recorded places first.
- The nib's touch-down has no square edge, and the pen route keeps its legs apart.

## [0.0.2] - 2026-10-09

A second pre-release candidate for the upstream consumer's migration: the candidate export, the vector layers and a fed route ink become public (ADR 0027). Not for general use; 0.1.0 is the first release.

### Added

- `pyntpot.maps.vector_layers` and `VectorLayers`: the basemap's layers as SVG path data,
  read from the fetch cache, for a caller that draws its own map.
- `pyntpot.maps.candidate_export`: what a track passes, read from the fetch cache under
  the track's key (was the private `landmark_export`).

### Changed

- `Style.with_route_ink`: a caller feeds the route's colour and width; the default route
  ink is unchanged.

## [0.0.1] - 2026-10-09

A pre-release candidate for the upstream consumer's migration (P8 of the port plan). Not
for general use; 0.1.0 is the first release.

[Unreleased]: https://github.com/findlaywebb/pyntpot/compare/v0.4.0...HEAD
[0.4.0]: https://github.com/findlaywebb/pyntpot/compare/v0.3.1...v0.4.0
[0.3.1]: https://github.com/findlaywebb/pyntpot/compare/v0.3.0...v0.3.1
[0.3.0]: https://github.com/findlaywebb/pyntpot/compare/v0.1.0...v0.3.0
[0.2.0]: https://github.com/findlaywebb/pyntpot/compare/v0.1.0...cb75c7b
[0.1.0]: https://github.com/findlaywebb/pyntpot/compare/v0.0.2...v0.1.0
[0.0.2]: https://github.com/findlaywebb/pyntpot/compare/v0.0.1...v0.0.2
[0.0.1]: https://github.com/findlaywebb/pyntpot/releases/tag/v0.0.1
