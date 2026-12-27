# Style fields

The style is every style group a map is painted, lettered and composed with, as one value: `pyntpot.maps.Style`. A theme is a YAML file that names its base theme with `extends` and gives the fields it changes, read by `Style.from_yaml` and by the command line's `--style`. This page lists every field of every style group. Every group is a frozen dataclass built by keyword: make a variant with `dataclasses.replace(group, field=value)`.

## Reading the tables

- The section heading is the group's key in a theme. The line under it names the group's dataclass, the package that exports it, and how to read the group from a style.
- Type is the YAML type: boolean, integer, number, string, list or table. A field with a fixed set of values is `one of` those values, and any other value is an error at load.
- Default is the model's default, which is the default look: what `Style()` and the `default` theme hold.
- A table field is shown as `table`. Its keys and their default values are in the sub-table under the group's fields, headed with the field's dotted key path.
- A theme names only what it changes; a key it leaves out holds its base theme's value. Every key is checked at load, at the top level, inside a group and inside a table field, as is every value's type, and a number's range when its field has one ([Ranges](#ranges)). The JSON Schema for theme files is [`theme.schema.json`](theme.schema.json).
- Sizes and widths in `_px` fields are in display pixels unless the description says render pixels. Fields ending `_m` are in metres.

## Which groups feed what

| Digest | Groups |
| --- | --- |
| `base_digest` (the base plates) | `paper`, `wash`, `brush`, `card`, `ribbon`, `cover`, `route`, `basemap` |
| `lettering_digest` (the lettering only) | `face`, `nib`, `hand`, `lettering` |
| `digest` (every group) | all thirteen, `route_ink` included |

A change to a group moves the digests it feeds, and only those plates are painted again. `route_ink` is read only when the route is placed and drawn, so changing the route ink moves `digest` alone.

## `paper`

`PaperStyle`, from `pyntpot.ink`, read as `Style.default().paper`. The paper, its encoder and the compositing of the pigment stack over it. Read by the painter for every plate and by the lettering.

| Field | Type | Default | Sets |
| --- | --- | --- | --- |
| `plate_lossless` | boolean | `true` | Write the plates as lossless WebP. Off writes lossy WebP at the two quality fields. |
| `webp_quality` | integer | `74` | Lossy WebP quality of the wash plate, used when `plate_lossless` is off. |
| `paper_quality` | integer | `80` | Lossy WebP quality of the paper plate, used when `plate_lossless` is off. |
| `grid` | boolean | `false` | Draw the notebook grid on the paper. |
| `grid_spacing_px` | number | `26.0` | Spacing of the notebook grid, in pixels. |
| `grid_opacity` | number | `0.34` | Opacity of the notebook grid. |
| `paper_hex` | string | `"#f3ead6"` | The paper's colour. A `#rrggbb`, a pigment name or a colour alias. |
| `paper_tooth` | number | `0.085` | Strength of the paper's texture. |
| `paper_worn` | number | `0.2` | Strength of the worn border. |
| `paper_vignette` | number | `0.05` | Strength of the vignette. |
| `paper_foxing` | number | `0.09` | Strength of the foxing. |
| `paper_edge` | one of `aged`, `classic`, `warm` | `"warm"` | The look of the edge and the foxing. `"warm"` browns a narrow, uneven edge and flecks the sheet with small rust specks; `"classic"` is the grey vignette and broad grey smudges; `"aged"` is an old sheet's, in patches toward tan with a rim rubbed paler in places, where `paper_vignette` is the strength of the patches, `paper_worn` that of the rim, and `paper_foxing` is not read. |
| `paper_pulp` | number | `0.0` | Strength of the flecks, blotches and fibres of a toned paper. 0.2 suits a pale one and 0.35 a dark one. |
| `sheet_seed` | integer | `11` | Seed of the paper's noise fields, so the same box paints the same paper. |
| `km_glazing` | boolean | `true` | Composite the pigment stack by Kubelka-Munk glazing instead of multiply. |
| `km_transparency` | number | `0.06` | Transparency of ink, and of a `cover.pigments` entry built in Python with a transparency of `None`. A theme never reaches it: every cover class has a built-in transparency. |
| `paper_fibre` | boolean | `true` | Mix a second noise, stretched along one axis, into the paper's tooth, and take granulation from the paper's own height. |
| `paper_fibre_mix` | number | `0.35` | How much of the fibre noise is mixed into the tooth. |
| `paper_fibre_stretch` | number | `3.0` | How many times longer than wide a fibre is. |
| `paper_fibre_angle` | number | `0.42` | Angle of the fibre grain, in radians. |
| `paper_fibre_cell_px` | number | `4.2` | Size of the fibre's own cell, in render pixels. |
| `gran_gamma` | number | `1.7` | How sharply granulation follows the paper's pits. Above 1, pigment has to reach a real hollow before it settles. |

![Six pieces of paper in two rows of three. The top row has a grey shadow round its edge and the bottom row a narrow warm brown edge. The grain grows stronger from the left column to the right.](../images/tutorials/grid-paper.webp)

*Painted by `examples/tutorial_grids.py` (figure paper). The labels read 0.04, 0.085 and 0.16 across, and classic and warm down. The columns are `paper_tooth` and the rows `paper_edge`.*

## `wash`

`WashStyle`, from `pyntpot.ink`, read as `Style.default().wash`. How a laid wash wets, bleeds, rims, blooms, separates and flows.

| Field | Type | Default | Sets |
| --- | --- | --- | --- |
| `wet_bleed` | boolean | `true` | Share one wet-area field across the land classes, so neighbouring washes bleed into each other and no class boundary inside carries its own rim. |
| `wet_bleed_px` | number | `20.0` | Reach of the wet bleed, in pixels. |
| `wet_bleed_mix` | number | `0.7` | How far the bleed goes inside the wet area. |
| `wet_rim_drop` | number | `1.0` | How much of the rim the bleed takes away inside the wet area. |
| `wet_bleed_edge_mult` | number | `2.2` | How far back from the land's outer edge the wet area starts, as a multiple of the cover's rim width. |
| `flow_rim` | boolean | `true` | Darken the edge of a wash from an outward flow term, so the rim is wider on a larger wash. |
| `flow_rim_exp` | number | `0.125` | Power of the wash's area by which the rim widens. |
| `flow_rim_ref_frac` | number | `0.02` | The reference area, as a share of the card, at which the rim has its base width. |
| `flow_rim_frac` | number | `0.38` | The distance the rim decays over at the reference area, as a share of the rim width. |
| `blooms` | boolean | `true` | Lay blooms: a second front of liquid that pushes pigment out into a crenellated ridge and leaves a lighter centre. |
| `bloom_density` | number | `1.0` | Blooms per wash, against the square root of its area. 0 turns them off. |
| `bloom_max` | integer | `5` | The most blooms in one wash. |
| `bloom_radius_frac` | number | `0.17` | A bloom's radius as a share of the root of the wash's area. |
| `bloom_lift` | number | `0.45` | How much pigment the front lifts out of the centre. |
| `bloom_warp` | number | `0.45` | How far noise warps the front off a circle. |
| `bloom_seed` | integer | `57` | Seed of the blooms. |
| `bloom_strength` | number | `0.65` | How hard a bloom works, as a multiple of `bloom_lift`. |
| `sea_variation` | boolean | `true` | Vary the sea's pigment strength in broad paler and deeper patches. |
| `sea_variation_cell_m` | number | `600.0` | Size of a patch, in metres. |
| `sea_variation_amount` | number | `0.5` | How far density swings across the patches, 0 to 1. |
| `sea_variation_streak` | number | `0.45` | Share of the swing that runs along the coast as streaks. |
| `sea_variation_elong` | number | `6.0` | How many times longer than wide a streak is. |
| `sea_variation_band_m` | number | `420.0` | How far out from the shore a streak still shows, in metres. |
| `sea_variation_seed` | integer | `73` | Seed of the sea variation. |
| `wet_close_px` | number | `5.0` | Width of a gap in the land cover the wet field closes over, in render pixels. 0 leaves the union as it stands. |
| `silhouette_deform` | boolean | `true` | Deform the land cover's outlines by recursive midpoint displacement before they are rasterised. The surveyed coast and the lakes are not deformed. |
| `silhouette_deform_amount` | number | `0.26` | One displacement as a share of the segment it sits on, in the first round. |
| `silhouette_deform_decay` | number | `0.55` | How much of a displacement each round hands its children. |
| `silhouette_deform_depth` | integer | `4` | Rounds of midpoint displacement. Each doubles the ring's point count. |
| `silhouette_deform_max_m` | list | `[16.0, 3.0]` | Ceiling on one displacement: a floor in metres and a multiple of the plate's metres per render pixel. |
| `silhouette_deform_min_px` | number | `1.6` | Segment length below which the recursion stops, in render pixels. |
| `silhouette_deform_seed` | integer | `73` | Seed of the deformation. |
| `pigment_separation` | boolean | `true` | Lay a second, heavier pigment over the classes named in `separation_pigments`, so the two separate as the wash dries. |
| `separation_pigments` | table | table | Table of class to the second pigment's colour over white, a `#rrggbb`, a pigment name or a colour alias. A class not named stays one wash. |
| `separation_share` | number | `0.05` | Share of the wash's density the heavy pigment carries. |
| `separation_gamma` | number | `2.2` | How sharply the heavy pigment follows the paper's pits. |
| `separation_transparency` | number | `0.07` | What the heavy pigment shows over black, as a share of over white. |
| `fluid_pass` | boolean | `true` | Run one bounded shallow-water pass over the canvas on a coarse grid, to vary drying and edge darkening around a shape. |
| `fluid_grid` | integer | `4` | How many times smaller than the plate the grid is. |
| `fluid_steps` | integer | `40` | Steps of the pass. |
| `fluid_relax` | integer | `4` | Relaxation iterations inside a step. |
| `fluid_amount` | number | `0.051429` | How far the deposit moves a density, either way. |
| `fluid_gran` | number | `0.6` | How much settling follows the paper's own height. |
| `fluid_seed` | integer | `41` | Seed of the pass. |

What a backrun (`blooms`), the bleed (`wet_bleed`), `pigment_separation` and `fluid_pass` each add to one wash:

![Four rows of oval washes, each wash twice: plain, then with a pale patch ringed in dark blue; blue beside ochre with a hard join, then running together; plain green, then speckled with dark grey; plain blue, then broken by dark slanting streaks.](../images/explanation/wash-behaviours.webp)

*Painted by `examples/wash_stages.py` (seed 11, `figure="behaviours"`). The values are far past these defaults, so that each shows at this size; on a map they are much quieter.*

### `wash.separation_pigments`

A theme may give any pigment key of `cover.pigments`. A class it does not name stays one wash.

| Key | Default |
| --- | --- |
| `wood` | `"#6e7f8b"` |

## `brush`

`BrushStyle`, from `pyntpot.ink`, read as `Style.default().brush`. Which brush each line class takes, how wide, and how the brush behaves.

| Field | Type | Default | Sets |
| --- | --- | --- | --- |
| `ink_seed` | integer | `91` | Seed of the ink, so the same box paints the same plate. |
| `river_curve` | table | table | Table of watercourse class to four numbers: coefficient and exponent on the box in kilometres, then a floor and a ceiling, in display pixels. |
| `major_river_rel_frac` | number | `0.65` | Share of the box's longest named river a river's run has to reach to count as major. |
| `minor_roads_mppd` | number | `8.0` | Metres per display pixel above which lanes and tracks are dropped. |
| `blotch_m` | list | `[190.0, 26.0]` | The wood's blotch size, in metres: a floor and a multiple of the plate's metres per display pixel. |
| `dab_spacing_m` | list | `[620.0, 95.0]` | The wood's dab spacing, in metres: a floor and a multiple. |
| `gran_m` | list | `[70.0, 9.0]` | The granulation size, in metres: a floor and a multiple. |
| `river_mult` | number | `1.0` | Multiplier on every painted width. |
| `brushes` | table | table | Table of line class to brush id. See [Brushes](brushes.md). |
| `brush_width_px` | table | table | Table of class to painted width in display pixels, for the classes not on the river curve. |
| `coast_width_frac` | number | `0.8` | The coast's width as a share of a medium watercourse's. |
| `brush_jitter_px` | number | `0.55` | How far a bristle wanders sideways, in display pixels. |
| `brush_press_cell_px` | number | `110.0` | Length of one pressure cycle, in display pixels. |
| `brush_wobble_px` | number | `0.32` | Slow wander of the whole line, in display pixels. |
| `brush_step` | number | `0.4` | Spacing of the stamps along the path. |
| `brush_profile_px` | number | `0.55` | Spacing the tip's profile is sampled at, in render pixels. |
| `pen_load_px_frac` | number | `0.85` | How fast the set-down ink runs out, as a multiple of the brush width. |
| `pen_pool_radius_frac` | number | `0.5` | Radius of the blot a nib leaves where it touches down. |
| `pen_pool_gain` | number | `1.9` | Density of that blot. |
| `brush_overrides` | table | table | Table of class to a table of values that replace the shared geometry and a row's treatment for that class. |
| `ink_starve` | boolean | `true` | Spend a per-bristle ink load along a brush stroke, so a long stroke breaks into skips. |
| `ink_reservoir` | number | `150.0` | How far a full load carries, as a multiple of the brush's width. |
| `ink_res_floor` | number | `0.38` | What is left in a bristle when it is nominally empty. |
| `ink_dip_mult` | number | `3.2` | Distance between reloads, in reservoir lengths. |
| `ink_knee` | number | `0.62` | How much ink survives an empty brush before the paper gate is asked. |
| `dry_directional` | boolean | `true` | Stretch a dry brush's break texture along the stroke. |
| `dry_dir_elong` | number | `4.5` | How many times longer than wide a break is. |
| `dry_dir_cell_px` | number | `0.9` | Width of one break across the mark, in display pixels. |
| `dry_dir_gain` | number | `1.0` | How hard the directional tooth is, against the paper's own contrast. |
| `dry_dir_mix` | number | `0.8` | How far the gate moves from the paper's tooth towards the directional texture. |
| `pen_starve` | boolean | `true` | Let a nib run down: its line thins and lightens over a long run and returns at the reload. |
| `pen_reservoir` | number | `420.0` | A nib's run, as a multiple of its width. |
| `pen_thin` | number | `0.26` | How much of its width and ink an empty nib has lost. |
| `ink_ss` | integer | `3` | Paint the ink at this multiple of the plate's grid and reduce it back. 1 is the plate's own grid. |
| `brush_organic` | boolean | `true` | Draw drift and pressure from a fractal noise along the stroke instead of a sine, so a long mark does not repeat. |
| `organic_octaves` | integer | `4` | Octaves of that noise. |
| `organic_lacunarity` | number | `2.17` | Ratio between its octaves. |
| `organic_cell_mult` | number | `0.5` | Coarsest feature, as a share of the sine's wavelength. |
| `ink_joins` | boolean | `true` | Join polylines that meet end to end before stamping. |
| `ink_join_tol_px` | number | `2.5` | How close two ends have to be to count as one mark, in render pixels. |
| `stroke_smooth` | boolean | `true` | Round a corner before stamping. |
| `stroke_smooth_mult` | number | `0.7` | The corner radius, as a multiple of the brush's width. |
| `stroke_hold_ends` | boolean | `false` | Start and finish a smoothed stroke where its way does. |
| `bristle_bandlimit_px` | number | `0.9` | Smoothing of the tip's weights across the tip, as a sigma in render pixels. 0 leaves the tip unsmoothed. |
| `bristle_contrast` | number | `1.0` | Multiplier on the variation of the bristle weights about their mean. |
| `bristle_drift_coherence` | number | `0.25` | How much of its sideways drift a bristle shares with its neighbours, as a share of the tip's width. 0 draws each independently. |

[Brushes](brushes.md) shows every brush id painted.

### `brush.river_curve`

A theme may give only these keys.

| Key | Default |
| --- | --- |
| `major` | `[14.2, -0.2, 4.0, 12.0]` |
| `medium` | `[10.5, -0.42, 2.2, 7.0]` |
| `minor` | `[13.5, -0.78, 1.3, 8.0]` |

### `brush.brushes`

A theme may give only these keys.

| Key | Default |
| --- | --- |
| `major` | `"RIV1-a"` |
| `medium` | `"STR2-a"` |
| `minor` | `"STR3-a"` |
| `coast` | `"STR2-a"` |
| `road_major` | `"MAJ2-a"` |
| `lane` | `"LAN5-a"` |
| `track` | `"TRK4-d"` |

### `brush.brush_width_px`

A theme may give only these keys.

| Key | Default |
| --- | --- |
| `road_major` | `3.6` |
| `lane` | `1.8` |
| `track` | `2.4` |

### `brush.brush_overrides`

Besides these keys, a theme may give a brush-id prefix in lower case (`riv`, `str`, `maj`, `lan` or `trk`), `route` or `label`. An entry's keys are the values the sheet brush reads: `bleed`, `bristles`, `darkness`, `dry`, `gap`, `jitter_px`, `lift`, `load`, `pool`, `press`, `press_cell_px`, `solid`, `texture`, `thr` and `wobble_px`.

| Key | Default |
| --- | --- |
| `major` | `{press_cell_px: 170.0, jitter_px: 0.55, wobble_px: 0.25}` |
| `medium` | `{press_cell_px: 130.0, jitter_px: 0.5, wobble_px: 0.3}` |
| `minor` | `{press_cell_px: 95.0, jitter_px: 0.55, wobble_px: 0.35}` |
| `coast` | `{press_cell_px: 120.0, jitter_px: 0.4, wobble_px: 0.2}` |
| `lane` | `{press_cell_px: 70.0, jitter_px: 0.3, wobble_px: 0.55, pool: 1.4}` |
| `track` | `{press_cell_px: 60.0, jitter_px: 0.65, wobble_px: 0.4}` |

## `face`

`FaceStyle`, from `pyntpot.letters`, read as `Style.default().face`. The face the hand opens and how a glyph becomes a pen path.

| Field | Type | Default | Sets |
| --- | --- | --- | --- |
| `label_trace` | one of `centreline`, `outline` | `"centreline"` | How a glyph becomes a pen path: `centreline` thins the face's outline to a written skeleton, `outline` draws round the contour. Neither falls back to the other. |
| `label_face` | string | `""` | The face to open: a name `face_names` lists, such as `engraver-roman`, or the path of a `.ttf`. Empty opens the print hand. |

## `nib`

`NibStyle`, from `pyntpot.letters`, read as `Style.default().nib`. The nib, its inks, widths and angle, and the backing wash under a name. Sizes and widths are in display pixels; the angle is in degrees.

| Field | Type | Default | Sets |
| --- | --- | --- | --- |
| `label_size_px` | number | `20.0` | Size the hand is written at, in display pixels. |
| `label_ink` | string | `"#241c14"` | Ink the lettering is written in. A `#rrggbb`, a pigment name or a colour alias. |
| `label_brush` | string | `"MAJ6-e"` | Brush id of the nib the lettering is written with. |
| `label_pen_width_px` | number | `1.05` | The nib's width, in display pixels, at `label_size_px`; a mark of another size is drawn in proportion. |
| `label_outline_width_frac` | number | `0.62` | Width of the finer nib the outline trace writes with, as a share of `label_pen_width_px`. |
| `label_leader_brush` | string | `"MAJ6-e"` | Brush id for every mark that is not a glyph: a leader, a span line, a tick, an underline, a pin. |
| `label_leader_width_px` | number | `0.85` | Width of those marks, in display pixels, at `label_size_px`; a mark of another size is drawn in proportion. |
| `label_pen_angle_deg` | number | `-38.0` | The pen's angle in degrees from the page's horizontal, y down, so a negative angle turns anticlockwise on the page. |
| `label_pen_thin` | number | `0.52` | How much of its width the pen takes off a stroke drawn along its angle. |
| `label_pen_follows_line` | boolean | `false` | Turn the pen with the line a name is written along. Off, the pen's angle is fixed to the page, so a name set down a steep line has its thick and thin strokes where the page puts them; on, each glyph's tangent angle is added to the pen's, so the strokes are thick and thin where a flat block's are, turned with the glyph. A flat block is the same either way. |
| `label_backing_wash` | boolean | `true` | Lay a paper-coloured backing wash under a name. It is absent where the ground is already pale. |
| `label_backing_wash_alpha` | number | `0.5` | Opacity of the backing wash. |
| `label_backing_wash_dark_floor` | number | `0.22` | Darkness of the ground below which no backing wash is laid. |
| `label_backing_wash_spread` | number | `0.75` | How far the backing wash reaches round the ink, as a multiple of the label size. |
| `label_route_ink` | string | `"#c22050"` | Ink of a name in the route's own colour. A `#rrggbb`, a pigment name or a colour alias. |
| `label_water_ink` | string | `"#4a7691"` | Ink of a name written beside water. A `#rrggbb`, a pigment name or a colour alias. |
| `label_in_water_ink` | string | `"#f8f4e9"` | Ink of a name written on the water, reversed out in the paper's cream. A `#rrggbb`, a pigment name or a colour alias. |

The same name with `label_backing_wash` off, and then on:

![The word Keswick written in dark ink over an irregular patch of deep sap green, with a faint pencil line under the name. The ink is legible but low in contrast against the green.](../images/explanation/nib-ground.webp)

*Painted by `examples/nib_stages.py` (seed 7, `figure="ground"`).*

![The same word and pencil line on the same green, with the green lifted towards the paper's colour close round the letters and fading out from them.](../images/explanation/nib-backing.webp)

*Painted by `examples/nib_stages.py` (seed 7, `figure="backing"`).*

## `hand`

`HandStyle`, from `pyntpot.letters`, read as `Style.default().hand`. The seed the hand draws every label's randomness from.

| Field | Type | Default | Sets |
| --- | --- | --- | --- |
| `label_seed` | integer | `17` | Seed every label's randomness starts from. One seed and one text write the same marks. |

## `card`

`CardStyle`, from `pyntpot.maps`, read as `Style.default().card`. The card's display size, its supersampling and the dark grid's size.

| Field | Type | Default | Sets |
| --- | --- | --- | --- |
| `display_px` | integer | `900` | Display width of the card in pixels; the height follows its aspect. Below 900 the lanes and tracks are not drawn. |
| `supersample` | integer | `2` | The plates are painted at this multiple of the display size. |
| `dark_grid` | list | `[80, 60]` | Cells across and down of the dark grid the label placer scores against. |

## `ribbon`

`RibbonStyle`, from `pyntpot.maps`, read as `Style.default().ribbon`. The trimmed extent of the painted ground, and the card around it.

| Field | Type | Default | Sets |
| --- | --- | --- | --- |
| `ribbon_k` | number | `7.15` | Coefficient on the root of the box in the ribbon radius, `ribbon_k * sqrt(box) + ribbon_c`, in metres. |
| `ribbon_c` | number | `158.0` | Constant in that radius, in metres. |
| `ribbon_mult` | number | `1.0` | Multiplier on the fitted radius. 1.0 leaves it unchanged. |
| `ribbon_min_m` | number | `420.0` | Least ribbon radius, in metres. |
| `ribbon_max_m` | number | `1250.0` | Greatest ribbon radius, in metres. |
| `card_grow_mult` | number | `1.55` | The card is framed as though the ribbon were this many times wider, so the same box is composed whatever the multiplier. |
| `card_pad_frac` | number | `0.09` | Padding of the card, as a share of its longer side. The greater of this and `card_pad_ribbon_frac` is used. |
| `card_pad_ribbon_frac` | number | `0.55` | Padding of the card, as a share of the fitted ribbon radius. |
| `card_aspect_min` | number | `1.12` | Least aspect ratio of the card. |
| `card_aspect_max` | number | `1.62` | Greatest aspect ratio of the card. |
| `ribbon_fill` | boolean | `true` | Fill what the outside cannot reach, so the inside of a loop is painted. |
| `ribbon_tear_frac` | number | `0.004` | Torn edge, as a share of the render width. |
| `ribbon_tear_floor_px` | number | `5.0` | Least torn edge, in pixels. |
| `rim_strength` | number | `0.4` | Strength of the pooled edge just inside the tear. |
| `coast_hard_mask` | boolean | `true` | Treat the coast as a hard edge that nothing the ribbon carries crosses. |
| `sea_to_edge` | boolean | `true` | Paint the sea to the edge of the card without trimming it. |

![The Ambleside map three times. The painted ground round the loop is a narrow band in the first, wider in the second and wider again in the third. The rivers, the roads and the route are the same in all three.](../images/reference/style-ribbon.webp)

*Painted by `examples/style_field_maps.py` (figure ribbon). The labels read 0.5, 1 and 1.5 across. The value is `ribbon_mult`.*

## `cover`

`CoverStyle`, from `pyntpot.maps`, read as `Style.default().cover`. Land cover and the wood: the classes, their pigments, and the wood's texture and dabs.

| Field | Type | Default | Sets |
| --- | --- | --- | --- |
| `dither_seed` | integer | `23` | Seed of the wood dabs and the dither. |
| `land_cover` | boolean | `true` | Paint the cover classes. Off paints the pale single wash. |
| `relief` | boolean | `true` | Paint the relief from the elevation grid. |
| `relief_strength` | number | `1.0` | Multiplies the relief's density, and the ceiling the density is held to, so 2 paints the slopes twice as dark. |
| `min_patch_px` | number | `0.0` | Display pixels below which a painted cover patch takes the class of its largest painted neighbour; a patch nothing painted touches, such as an island's wood, is kept. Zero keeps every patch. |
| `cover_order` | list | `["campus", "farmland", "meadow", "orchard", "scrub", "heath", "sand", "rock", "wetland", "built", "works", "wood"]` | The order the cover classes paint in, low to high: where two overlap, the later one shows. Names every class once. `campus` is school, college and university land, washed with `built` wherever it sits in the order. |
| `cover_cfg` | table | table | Table of cover class to two numbers: how dark a wash of the class goes and how hard its edge pools. |
| `pigments` | table | table | Table of cover class to its pigment: a `#rrggbb`, a pigment name or a colour alias, or a table `{pigment, transparency}`. Each entry holds the colour a full-strength wash transmits and the pigment's transparency; one with none takes the pigment's own, else the class's built-in. An entry replaces its parent theme's whole. See [Pigments](pigments.md). |
| `pale_base` | number | `0.5` | Density of the pale single wash. |
| `pale_pool` | number | `0.16` | How hard the pale wash's edge pools. |
| `wood_texture` | number | `0.75` | Slider for the wood's texture, a cross fade over three printed scales. |
| `wood_dabs` | number | `0.78` | Slider for the wood's dabs, a cross fade over three printed spacings. |
| `wood_tex_scales` | list | `[2.1, 1.0, 0.45]` | The three printed scales of the wood's texture. |
| `wood_tex_strengths` | list | `[0.3, 0.4, 0.48]` | The strength of each printed scale. |
| `dab_spacings` | list | `[1.7, 1.0, 0.6]` | The three printed spacings of the wood's dabs. |
| `dab_strengths` | list | `[0.34, 0.36, 0.38]` | The strength of each printed spacing. |

![The Ambleside map twice. On the left the painted ground is green woods, buff fell and grey town. On the right it is one pale green wash.](../images/reference/style-land-cover.webp)

*Painted by `examples/style_field_maps.py` (figure land-cover). The cells are `land_cover` on and off.*

![Four close windows of the Ambleside card on the slope of Loughrigg Fell, the hillside shaded more heavily from left to right as the relief strength rises.](../images/how-to/relief-strength.webp)

*Painted by `examples/relief_grid.py` (the Ambleside fixture, the default style). The labels read 0, 2, 4 and 8 across. The value is `relief_strength`.*

![Two maps of the middle of Oxford in bold colours. On the left the orange town is broken by many green patches, the college quads and gardens. On the right most of those patches are orange.](../images/how-to/theme-cover-order.webp)

*Painted by `examples/how_to_theme.py` (figure cover-order). The quads and gardens in the middle of the city turn from green to orange. The names moved because the placer read a different map.*

### `cover.cover_cfg`

A theme may give only these keys.

| Key | Default |
| --- | --- |
| `farmland` | `[0.52, 0.2]` |
| `meadow` | `[0.55, 0.22]` |
| `orchard` | `[0.55, 0.24]` |
| `scrub` | `[0.58, 0.26]` |
| `heath` | `[0.6, 0.26]` |
| `sand` | `[0.5, 0.22]` |
| `rock` | `[0.52, 0.26]` |
| `wetland` | `[0.6, 0.28]` |
| `built` | `[0.55, 0.2]` |
| `works` | `[0.58, 0.22]` |
| `wood` | `[0.72, 0.3]` |

### `cover.pigments`

A theme may give only these keys.

| Key | Default |
| --- | --- |
| `farmland` | `{pigment: "#dfe0b0", transparency: 0.1}` |
| `meadow` | `{pigment: "#cfdfae", transparency: 0.09}` |
| `orchard` | `{pigment: "#d5dda2", transparency: 0.09}` |
| `scrub` | `{pigment: "#c9d5a4", transparency: 0.08}` |
| `heath` | `{pigment: "#e0cda2", transparency: 0.14}` |
| `sand` | `{pigment: "#ecdfbe", transparency: 0.16}` |
| `rock` | `{pigment: "#dcd6c6", transparency: 0.22}` |
| `wetland` | `{pigment: "#bfd2cd", transparency: 0.08}` |
| `built` | `{pigment: "#ddd3c3", transparency: 0.26}` |
| `works` | `{pigment: "#d2cbc0", transparency: 0.28}` |
| `wood` | `{pigment: "#a8c286", transparency: 0.05}` |
| `pale` | `{pigment: "#d5e0b4", transparency: 0.12}` |
| `water` | `{pigment: "#9ec4de", transparency: 0.04}` |
| `relief` | `{pigment: "#c9bda4", transparency: 0.3}` |
| `rim` | `{pigment: "#c2ad91", transparency: 0.18}` |

## `route`

`RouteStyle`, from `pyntpot.maps`, read as `Style.default().route`. The route's own painted plate: whether it is drawn, with which nib, how wide. The plate is tinted at compose time by the route ink.

| Field | Type | Default | Sets |
| --- | --- | --- | --- |
| `route_pen` | boolean | `true` | Paint the route's own plate. |
| `route_pen_brush` | string | `"MAJ6-e"` | Brush id of the nib the route plate is painted with. |
| `route_pen_width_px` | number | `3.0` | Width of the route plate's stroke, in display pixels. |

## `route_ink`

`RouteInkStyle`, from `pyntpot.maps`, read as `Style.default().route_ink`. How the route is drawn on the map. It is read only when the route is placed and drawn, so changing it paints no plate again, but a colour fed through `Style.with_route_ink` also sets `nib.label_route_ink`, which strokes the nib plate again. `Style.with_route_ink` feeds its colour and width.

| Field | Type | Default | Sets |
| --- | --- | --- | --- |
| `drawn_as` | one of `pen`, `solid` | `"solid"` | How the route is drawn: `"pen"` tints the pen plate when the `route` group painted one; `"solid"` draws a line. |
| `px` | number | `5.4` | Width in display pixels. It also sets how near two passes of a retraced route have to come to be drawn as one stroke. |
| `colour` | string | `"#c22050"` | Colour. A `#rrggbb`, a pigment name or a colour alias. |
| `blend` | one of `normal`, `multiply` | `"normal"` | `"normal"` lays the ink over the map; `"multiply"` multiplies it into the map, so the route darkens a wash instead of covering it. |
| `opacity` | number | `1.0` | How much of the ink is laid, from 0 to 1. |
| `effects` | table | `table` | Set only by `line_effects.route`; off by default. |

With `effects` off, the compose step draws no casing, glow or shadow round the route.

![Six small copies of the Ambleside map, each cropped to the loop, in two rows of three. The columns are the route in maroon, in indigo and in burnt sienna and are lettered so; the rows are a wet pen line and a dry pen line that thins and breaks, lettered wet pen and dry pen.](../images/how-to/route-ink-grid.webp)

*Painted by `examples/how_to_route_ink.py` (figure grid, theme `examples/themes/ambleside.yaml`). The rows are a wet pen (brush `MAJ1-e`) and a dry pen (brush `MAJ3-e`). The columns are the maroon `#7b2335`, indigo and burnt sienna, the last two from `PAINTERS_PIGMENTS`. The route is drawn in the normal blend, so it keeps its colour over water.*

## `lettering`

`LetteringStyle`, from `pyntpot.maps`, read as `Style.default().lettering`. Which names a map letters, how many, and the pin at the end of a leader.

| Field | Type | Default | Sets |
| --- | --- | --- | --- |
| `label_max` | integer | `3` | The most landmark labels. |
| `labels` | boolean | `true` | Letter the map at all. Off opens no hand and draws no nib plate. |
| `label_ground` | boolean | `true` | Letter the settlements, watercourses and roads the box holds. |
| `label_geom_tol_px` | number | `8.0` | How far a named road or watercourse is simplified before a label is set along it, in display pixels. |
| `home_glyph` | boolean | `true` | Letter the user's marked places, each under its own name. |
| `pin_icon` | one of `open_ring`, `closed_ring`, `dot`, `cross`, `flag`, `none` | `"open_ring"` | What a leader ends in, at the place it names. With `none` the leader runs bare to the place. |
| `pin_turns` | boolean | `true` | Turn the icon to face its leader. Off, it faces `pin_angle_deg`. |
| `pin_angle_deg` | number | `0.0` | Which way an icon that does not turn faces, in degrees, y down: 0 is right, 90 down and -90 up. An open ring faces with its gap, a cross with the space between two arms and a flag with its staff, which stays upright while the cloth flies to the other side. A dot and a closed ring look the same whichever way they face. |
| `pin_size_mult` | number | `1.0` | Multiplies the icon's size, which follows the size of the name. The label placer leaves no more room for a larger one. |
| `pin_gap_mult` | number | `1.0` | Multiplies the open ring's gap, which fits the pens that draw the ring and its leader. 0 closes the ring; at most half of it opens. |
| `placement` | table | `table` | What the placer charges a name for where it sits. |
| `placement_repair` | boolean | `false` | Once every name is placed, seat the flat ones again, the worst placed first, keeping a move that leaves the card better as a whole. Slower. |

![One window of the Oxford map six times: the name Magdalen Tower, a thin line from it, and a different pin where the line ends on the route. The pins are a ring with a gap, a whole ring, a dot, a cross, a small flag and nothing at all.](../images/how-to/theme-pins.webp)

*Painted by `examples/how_to_theme.py` (figure pins). The leader runs from the name to the tower, and only the pin at its end changes. The pins are drawn at twice their usual size. The pins are the six values of `pin_icon`.*

### `lettering.placement`

`PlacementStyle`, from `pyntpot.maps`, read as `Style.default().lettering.placement`. What the placer charges a name for where it sits. It tries a name in many seats and takes the cheapest, so what matters is how two of these compare. Changing one letters the map again and repaints nothing.

| Key | Default | Sets |
| --- | --- | --- |
| `road_cost` | `90.0` | A road or a watercourse's line under a name set flat, once however many. |
| `further_road_cost` | `20.0` | Each further road under a crowded name, one that lies across many roads and is tried further out. Any other name is charged once. |
| `route_cost` | `260.0` | The route running through a name; less in proportion beside it. |
| `route_reach_px` | `9.0` | How near the route still costs a name, in display pixels, at the least; a name larger than this is charged from its own size away. |
| `span_route_share` | `0.25` | What a span's own stretch of the route counts for, against the rest. |
| `overlap_cost` | `6.0` | Sharing any ground with another name, for each name. |
| `overlap_cost_per_px2` | `0.5` | Each square display pixel shared with another name. |
| `dark_cost` | `150.0` | Ground as dark as the dark grid goes; paler ground costs in proportion. |
| `off_paper_cost` | `400.0` | A seat off the paper, which is taken only when there is no other. |
| `water_cost` | `480.0` | A name and its backing wash wholly on water; less in proportion. |
| `water_under_cost` | `160.0` | Water under the letters themselves, on top of `water_cost`. |
| `water_under_share` | `0.1` | The share of the letters on water that costs all of `water_under_cost`. |
| `leader_cost_per_px` | `0.4` | Each display pixel of gap a leader spans. |
| `leader_rails_px` | `[16.0, 30.0, 46.0, 64.0]` | The gaps tried between a pin and its name, in display pixels. |
| `leader_far_rail_px` | `90.0` | One gap more, tried only for a crowded name. |
| `leader_label_cost` | `90.0` | A leader drawn through a placed name, for each name. |
| `leader_route_cost` | `90.0` | A leader drawn across the route, for each time past its own pin. |
| `near_cost_per_px` | `4.0` | Each display pixel between a name with no leader and its mark. |
| `near_rails_px` | `[7.0, 12.0, 20.0, 30.0]` | The gaps tried between a mark and a name with no leader, in display pixels. |
| `separation_reward_per_px` | `0.55` | What each display pixel of clear space round a name earns. |
| `separation_cap_px` | `90.0` | The clear space past which more earns nothing, in display pixels. |
| `slide_cost_per_px` | `0.22` | Each display pixel a name slides along its feature from its anchor. |
| `wrap_cost` | `26.0` | Each line a name is broken over after the first. |
| `own_feature_cost_per_px` | `3.0` | Each display pixel a flat road or river name sits too far from its own line. |
| `own_feature_slack_px` | `6.0` | How far from its own line that is, in display pixels past the name's size. |
| `span_gap_cost_per_px` | `14.0` | Each display pixel a span's name sits too far from its bracket. |
| `span_gap_slack` | `1.5` | How far from its bracket that is, as a multiple of the name's size. |
| `span_through_cost` | `110.0` | A span's name written across its own bracket. |
| `span_inboard_cost` | `150.0` | A span's name on the route's side of its own bracket. |
| `along_reward` | `70.0` | What setting a name along its own line is worth against setting it flat. |
| `river_ground_share` | `0.35` | What the dark grid and the roads count for under a river's name set along its water, against any other name. |
| `in_water_road_cost` | `320.0` | A road through a river's name written on its water. |
| `turn_cost_per_deg` | `1.5` | Each degree a window of a line turns, between windows of one line. |
| `tilt_cost_per_deg` | `0.8` | Each degree a window leans off the horizontal, likewise. |
| `bow_cost` | `400.0` | A window that bows as far as it is long; less in proportion, likewise. |

## `basemap`

`BasemapStyle`, from `pyntpot.maps`, read as `Style.default().basemap`. What the basemap draws, and how much of it.

| Field | Type | Default | Sets |
| --- | --- | --- | --- |
| `hillshade_mode` | one of `bands`, `raster`, `contours`, `hachures`, `off` | `"off"` | Which relief `vector_layers` carries: `bands`, `raster`, `contours`, `hachures` or `off`. It does not change the painted map. |
| `hillshade_levels` | integer | `5` | Number of bands in `bands` mode. |
| `hillshade_opacity` | number | `0.5` | Has no reader; kept for the upstream consumer. |
| `hachure_spacing_m` | number | `75.0` | Seed spacing of hachures, in metres, stated for a 4 km box and scaled up. |
| `hachure_min_slope` | number | `0.035` | Gradient below which no hachure is drawn. |
| `hachure_max_length_m` | number | `90.0` | Longest hachure stroke, in metres, stated for a 4 km box. |
| `sea_style` | one of `fill`, `waves` | `"fill"` | Whether `vector_layers` carries wave strokes for the sea: `fill` is none, `waves` adds them. It does not change the painted map. |
| `contour_interval` | number | `50.0` | Contour interval in metres, used when the mode is `contours`. |
| `roads` | one of `all`, `key`, `major` | `"key"` | Which roads are drawn: `all`, `key` (major plus interacted) or `major`. |
| `minor_road_classes` | list | `["tertiary", "unclassified", "residential", "track", "service"]` | The minor highway classes `roads = "all"` keeps; a way of another class is dropped. The fetch asks for all of them whatever this says. |
| `rivers` | one of `all`, `key`, `rivers` | `"key"` | Which watercourses are drawn: `all`, `key` (rivers plus interacted streams) or `rivers`. |
| `interaction_m` | number | `60.0` | Metres within which a minor road or a stream counts as touched by the track. |
| `interaction_run_m` | number | `100.0` | Metres of that contact needed before it counts, unless the track crosses. |
| `landmarks` | one of `heuristic`, `all`, `payload` | `"all"` | How landmarks are chosen: `heuristic`, `all` or `payload`. |
| `landmark_max` | integer | `40` | The most landmarks. |
| `landmark_radius_m` | number | `300.0` | Radius, in metres, the landmark heuristic works over, scaled to the box. |
| `pick_landmarks` | list | `[]` | Names the payload picked: replaces the landmark heuristic when given. |
| `pick_roads` | list | `[]` | Names of minor roads to keep. |
| `pick_places` | list | `[]` | Has no reader; kept for the upstream consumer. |
| `name_tags` | list | `["name"]` | The OSM tags that name a feature, in order of preference: the map letters the first one an element carries. `["name:cy", "name"]` letters Welsh names where OSM has them. |
| `generalise` | boolean | `false` | Rasterise, close, open, declutter and trace the wood, the parkland and the sea back as a few smooth shapes. Off draws the raw outlines. |
| `cell_m` | number | `60.0` | Metres per cell of the working grid, stated for a 4 km box and scaled up. |
| `morph_cells` | integer | `2` | Radius of the close and open, in cells. |
| `min_area_ha` | number | `4.0` | Hectares below which a blob, or a hole in one, is dropped. |
| `smooth_passes` | integer | `3` | Chaikin passes on a traced outline, and on a road or a river. |
| `blob_jitter_m` | number | `22.0` | Metres of loose-edge wobble on a wash. 0 draws the measured edge. |
| `inset_cells` | integer | `2` | Cells pulled in for the second, darker pass of pigment inside a wash. |
| `tree_spacing_m` | number | `450.0` | Metres between tree glyphs inside a wood. 0 scatters none. |
| `all_variants` | boolean | `false` | Build every relief variant rather than the one the mode asks for. |
| `line_effects` | table | `table` | Set only by the top-level `line_effects` table, one stack per line class; empty by default. |
| `casing_unions` | list | `[]` | Set only by the top-level `casing_unions` table; empty by default. |
| `water_lines` | integer | `0` | How many fading lines follow each shore of a lake or the sea out into the water. 0 draws none. |
| `water_line_gap_px` | number | `5.0` | Display pixels from the shore to the first water-line. |
| `water_line_growth` | number | `1.35` | Each gap between water-lines, as a multiple of the one before it. |
| `water_line_width_px` | number | `1.1` | Width of the first water-line, in display pixels; the others thin from it. |
| `water_line_brush` | string | `"RIV5-a"` | Brush id the water-lines are drawn with; its ink colour is the lines'. |
| `bridge_gap_px` | number | `0.0` | Display pixels of bare paper left each side of a road where it is mapped as a bridge and crosses painted water. 0 draws no bridge. Read when the basemap is fetched too. |

The roads and the rivers a map draws:

![The east of the Ambleside map three times. The first two have only the main roads, in rust, and a few short brown lanes in the second. The third is thick with brown lanes and tracks round the town and over the fells.](../images/reference/style-roads.webp)

*Painted by `examples/style_field_maps.py` (figure roads). The names are the values of `roads`. The maps are painted 800 pixels wide: this one draws no lanes or tracks below about 780, because of `brush.minor_roads_mppd`.*

![The Ambleside map three times. The first has a few long blue rivers. The second adds the streams the route touches. The third adds short lengths of stream all over the card.](../images/reference/style-rivers.webp)

*Painted by `examples/style_field_maps.py` (figure rivers). The names are the values of `rivers`.*

`water_lines` and `bridge_gap_px`, each at 0 and then set:

![The same stretch of Grasmere and Rydal Water twice. Above, the lakes are plain blue washes. Below, dark lines follow each shore and the island a little way out into the water.](../images/how-to/water-lines.webp)

*Painted by `examples/how_to_water.py` (figure lines, theme `examples/themes/ambleside.yaml`). The cells are named no water-lines and four water-lines.*

![The west side of Oxford twice. Above, the river runs over the roads that cross it. Below, the water stops short of each bridge and a short pen line marks each of its edges.](../images/how-to/water-bridges.webp)

*Painted by `examples/how_to_water.py` (figure bridges, theme `examples/themes/oxford.yaml`). The cells are named no bridges and bridges.*

The relief and wave fields (`hillshade_mode`, `hillshade_levels`, the `hachure_` fields, `sea_style` and `contour_interval`) set what `vector_layers` returns and change nothing on a painted map. The painted relief is `cover.relief`; see [Add relief or turn it off](../how-to/add-or-remove-relief.md).

### `basemap.line_effects`

Empty by default. A theme gives a stack per line class in the top-level `line_effects` table, never under `basemap`.

| Key | Default |
| --- | --- |

## Painter fields in no group

These painter fields are read by no module. They belong to no group and a theme may not name them. They are kept for the upstream consumer.

- `label_font`
- `label_pin_colour`
- `label_glow_colour`

## Ranges

A number in one of these fields must lie in its range. A value outside it is an error at load, with the file, the key and the line, like any other problem in a theme. The JSON Schema states each range as `minimum`, `exclusiveMinimum` or `maximum`, so an editor flags it too. Each range is the one the code that reads the field accepts: outside it the reader fails, or uses the nearest bound in place of the number written. `card.dark_grid` is two numbers, each in the range. A numeric field that is not listed takes any number. A style built in Python is not checked against these ranges.

| Field | Range |
| --- | --- |
| `paper.webp_quality` | from 0 to 100 |
| `paper.paper_quality` | from 0 to 100 |
| `paper.sheet_seed` | 0 or more |
| `paper.grid_opacity` | from 0 to 1 |
| `paper.km_transparency` | from 0 to 1 |
| `paper.gran_gamma` | 0 or more |
| `wash.separation_share` | from 0 to 0.9 |
| `wash.separation_transparency` | from 0 to 1 |
| `wash.sea_variation_amount` | from 0 to 1 |
| `wash.sea_variation_streak` | from 0 to 1 |
| `wash.sea_variation_elong` | 1 or more |
| `wash.sea_variation_seed` | 0 or more |
| `wash.fluid_grid` | 1 or more |
| `wash.fluid_steps` | 0 or more |
| `wash.fluid_relax` | 0 or more |
| `wash.fluid_seed` | 0 or more |
| `wash.bloom_density` | 0 or more |
| `wash.bloom_strength` | 0 or more |
| `wash.bloom_max` | 0 or more |
| `wash.wet_close_px` | 0 or more |
| `brush.ink_ss` | 1 or more |
| `brush.organic_octaves` | 1 or more |
| `nib.label_size_px` | 0 or more |
| `card.display_px` | 1 or more |
| `card.supersample` | 1 or more |
| `card.dark_grid` | 1 or more |
| `cover.dither_seed` | 0 or more |
| `cover.min_patch_px` | 0 or more |
| `route_ink.px` | 0 or more |
| `route_ink.opacity` | from 0 to 1 |
| `lettering.label_max` | 0 or more |
| `lettering.pin_angle_deg` | from -360 to 360 |
| `lettering.pin_size_mult` | more than 0 |
| `lettering.pin_gap_mult` | 0 or more |
| `lettering.placement.road_cost` | 0 or more |
| `lettering.placement.further_road_cost` | 0 or more |
| `lettering.placement.route_cost` | 0 or more |
| `lettering.placement.route_reach_px` | 0 or more |
| `lettering.placement.span_route_share` | 0 or more |
| `lettering.placement.overlap_cost` | 0 or more |
| `lettering.placement.overlap_cost_per_px2` | 0 or more |
| `lettering.placement.dark_cost` | 0 or more |
| `lettering.placement.off_paper_cost` | 0 or more |
| `lettering.placement.water_cost` | 0 or more |
| `lettering.placement.water_under_cost` | 0 or more |
| `lettering.placement.leader_cost_per_px` | 0 or more |
| `lettering.placement.leader_rails_px` | 0 or more |
| `lettering.placement.leader_far_rail_px` | 0 or more |
| `lettering.placement.leader_label_cost` | 0 or more |
| `lettering.placement.leader_route_cost` | 0 or more |
| `lettering.placement.near_cost_per_px` | 0 or more |
| `lettering.placement.near_rails_px` | 0 or more |
| `lettering.placement.separation_reward_per_px` | 0 or more |
| `lettering.placement.separation_cap_px` | 0 or more |
| `lettering.placement.slide_cost_per_px` | 0 or more |
| `lettering.placement.wrap_cost` | 0 or more |
| `lettering.placement.own_feature_cost_per_px` | 0 or more |
| `lettering.placement.own_feature_slack_px` | 0 or more |
| `lettering.placement.span_gap_cost_per_px` | 0 or more |
| `lettering.placement.span_gap_slack` | 0 or more |
| `lettering.placement.span_through_cost` | 0 or more |
| `lettering.placement.span_inboard_cost` | 0 or more |
| `lettering.placement.along_reward` | 0 or more |
| `lettering.placement.river_ground_share` | 0 or more |
| `lettering.placement.in_water_road_cost` | 0 or more |
| `lettering.placement.turn_cost_per_deg` | 0 or more |
| `lettering.placement.tilt_cost_per_deg` | 0 or more |
| `lettering.placement.bow_cost` | 0 or more |
| `lettering.placement.water_under_share` | more than 0 |
| `basemap.hachure_spacing_m` | more than 0 |
| `basemap.cell_m` | more than 0 |
| `basemap.contour_interval` | 0 or more |
| `basemap.morph_cells` | 0 or more |
| `basemap.inset_cells` | 0 or more |
| `basemap.water_lines` | 0 or more |
| `basemap.water_line_gap_px` | more than 0 |
| `basemap.water_line_growth` | more than 0 |
| `basemap.water_line_width_px` | 0.4 or more |
| `basemap.bridge_gap_px` | 0 or more |

## Fields with no reader

`hillshade_opacity` and `pick_places`, in `basemap`, are fields of the group that no module reads. They are kept for the upstream consumer.

## Not style fields

The basemap's clip margin is derived from the card for each render and is not a style field.
