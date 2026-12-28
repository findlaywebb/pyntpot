# Glossary

One canonical name per concept; no synonyms. Check here before introducing a term, and
add the term here when you coin one. The terms a reader meets are on the docs site, the
terms a contributor meets are for the code and its tests, and the retired words are ones
no page uses any more. The site's glossary page and the tooltips that underline a term on
every page are generated from this file: after an edit, run
`PYTHONPATH=tests uv run python -m support.glossary`.

## Terms a reader meets

### Painting

| Term | Meaning | In the code | Tooltip |
| --- | --- | --- | --- |
| sheet | The paper's noise fields, seeded; never the map. | `pyntpot.ink.Sheet` | no |
| toned paper | Paper with a colour of its own, buff to black, that is the middle or the dark of a picture; body colour and chalk are its light. | `pyntpot.ink.PAPERS` | toned paper, toned papers |
| pulp | What a toned paper shows it is made of: flecks, blotches and fibres lighter and darker than the sheet. | `pyntpot.ink.PaperStyle` | no |
| pastel | Powder rubbed off a stick by the paper's tooth, in grains with dust between them, and smeared with a finger; chalk is the same mark. | `pyntpot.ink.pastel` | pastel |
| body colour | A pale pigment that covers what is under it, for light over dark: gouache, or the white of a heightened drawing. | `pyntpot.ink.Pigment` | body colour, body colours |
| damp | How wet a sheet is, from 0, on which a wash dries as crisp as it was laid, through the usual 1 to a soaked 3; it moves how soft the edges are and not how strong the wash is. | `pyntpot.ink.Sheet` | no |
| proof | A picture painted small to see how it will look, on the same paper, before it is painted at full size: a sheet with a `scale` under 1. | `pyntpot.ink.Sheet` | no |
| full-size pixels | The pixels of the picture at the size it is designed for, which is a `scale` of 1. Lengths handed to a function along with a sheet are in them; positions and arrays are in render pixels. | `pyntpot.ink.Sheet` | full-size pixels |
| tooth | [The paper's height](https://findlaywebb.github.io/pyntpot/tutorials/paint-a-watercolour/stretch-the-paper/#vary-it), high where the paper stands up: a wash lightens where the tooth is high, and granulation settles where it is low. The sheet's `paper` field. | `pyntpot.ink.Sheet` | tooth, Tooth |
| paper kind | What a sheet is made of as water meets it: `hot`, `cold` or `rough` pressed, `xuan`, `washi` or `silk`. A sheet with a kind has a `height` for a brush to catch on and can be painted wet. | `pyntpot.ink.Sheet` | no |
| wet wash | A wash worked in stages while it is wet: laid, left, dropped into, tilted, lifted and let dry into layers. | `pyntpot.ink.WetWash` | no |
| drying time | How long a full wash takes to dry, which is the unit a wet wash waits in: it is dry at about 1.2, and water let into it from about 0.7 runs back and leaves a line. | `pyntpot.ink.WetWash` | no |
| behaviour | How a pigment moves in water, as four ratings from 0 to 1: how it granulates, stains, blossoms when rewetted and spreads. | `pyntpot.ink.Behaviour`, `pyntpot.ink.BEHAVIOURS` | no |
| granulation | Pigment settling into the paper's low places as a wash dries, so [the wash reads grainy](https://findlaywebb.github.io/pyntpot/explanation/how-the-wash-works/#granulation-the-pigment-finds-the-paper); the sheet's `gran_px` sets the size of its grain. | `pyntpot.ink.Sheet` | granulation, Granulation |
| foxing | The [small rust specks](https://findlaywebb.github.io/pyntpot/tutorials/paint-a-watercolour/stretch-the-paper/) of an old sheet of paper, laid by the paper plate; `PaperStyle.paper_foxing` sets how strong. | `pyntpot.ink.paper_plate`, `pyntpot.ink.PaperStyle` | foxing, Foxing |
| canvas | A world-unit box and the pixel grid it paints to. | `pyntpot.ink.Canvas` | no |
| wash | A pigment field laid on the paper. | `pyntpot.ink.wash` | no |
| coverage mask | The array in 0 to 1 that says where a wash goes, 1 inside the shape and 0 outside: the first argument of `wash`. | `pyntpot.ink.wash` | coverage mask, coverage masks |
| body | The flat, even part of a wash inside its edge; `wash`'s `body` is the body's density. | `pyntpot.ink.wash` | no |
| pool | The extra density a wash carries in [a band just inside its edge](https://findlaywebb.github.io/pyntpot/explanation/how-the-wash-works/#edge-darkening-pigment-gathers-where-the-water-stopped), where the pigment gathers as the water dries: a real wash's edge darkening. `wash`'s `pool`; a reserve's `pool` is the same gathering in a faint line just outside its ring. | `pyntpot.ink.wash` | edge darkening, Edge darkening |
| backrun | A second front of water pushing deposited pigment ahead of it, leaving [a pale centre and a dark, crenellated ridge](https://findlaywebb.github.io/pyntpot/explanation/how-the-wash-works/#four-more-behaviours) where it dries. | `pyntpot.ink.bloom.bloom`, `pyntpot.ink.Blooms`, `pyntpot.ink.WashOptions` | backrun, backruns, Backruns |
| charge | To touch drops of a second pigment into a wash while it is wet and let them run; `charge` returns what they come to as a density. | `pyntpot.ink.charge` | no |
| wash cell | One shape of a label raster painted by `wash_cells`: a wash that touches its neighbours and keeps a pooled edge of its own. | `pyntpot.ink.wash_cells` | no |
| salt | Crystals dropped on a wet wash, each of which drinks the pigment under it into a pale, ragged star. | `pyntpot.ink.salt` | no |
| resist | Marks laid on the paper before a wash to keep it off: masking fluid at a full grip, a wax candle at about half. | `pyntpot.ink.resist` | resist, Resist |
| spatter | Drops of paint flicked from a brush, most of them small, as a coverage mask. | `pyntpot.ink.spatter` | spatter, Spatter |
| glaze | Laying one pigment layer over another so the light passes through both and [the colours mix as transparent films](https://findlaywebb.github.io/pyntpot/explanation/how-the-wash-works/#two-washes-multiply-then-glaze), by the Kubelka-Munk model, rather than multiplying; `PaperStyle.km_glazing` turns it on. | `pyntpot.ink.composite`, `pyntpot.ink.PaperStyle` | glaze, glazes, glazed, glazing, Glazing, Kubelka-Munk |
| pigment | A colour a wash or a mark lays, named by its key; what a full-strength wash of it transmits, and what it shows over black as a share of that. | `pyntpot.ink.PIGMENTS`, `pyntpot.ink.TRANSPARENCY` | no |
| painter's pigment | A pigment named by the tube a painter buys (`ultramarine`, `burnt_sienna`), not by map role; held beside `PIGMENTS` in its own table and read by no map style. | `pyntpot.ink.PAINTERS_PIGMENTS`, `pyntpot.ink.PAINTERS_TRANSPARENCY` | painter's pigment, painter's pigments |
| cover pigment | The pigment one cover class paints: its colour and its own transparency, written in a theme as a reference or as `{pigment, transparency}` and held in `CoverStyle.pigments`. One with no transparency of its own takes the pigment's, else the class's built-in. | `pyntpot.maps.CoverPigment` | cover pigment, cover pigments |
| pigment layer | One layer of the pigment stack `composite` lays: a density, a pigment colour and optionally its transparency. Not the basemap's layers. | `pyntpot.ink.PigmentLayer` | pigment layer, pigment layers |
| density | How much pigment or ink lies at a pixel, 0 to 1: what `wash` and `ink_density` return and a pigment layer carries. | `pyntpot.ink.ink_density` | no |
| brush | One mark-making tool, in render pixels: a tip of bristles stamped along a path. | `pyntpot.ink.Brush` | no |
| soft brush | A round brush of soft hairs that changes shape as it is pressed, leaned and lifted, as Chinese and Japanese painters use: a `Tuft`, as against a `Brush`, whose bristles are a row of one width. | `pyntpot.ink.Tuft`, `pyntpot.ink.lay_strokes` | soft brush, soft brushes |
| dip | The ink and the water a soft brush holds as a stroke begins: how dark, how wet, and how far it goes before it is dry. | `pyntpot.ink.Dip` | no |
| reach | The share of the paper's tooth a hair of a soft brush touches. Over 1 it floods the paper; as it falls, the low places are left bare. | `pyntpot.ink.tuft_hairs.Hairs` | no |
| ink tones | The five tones an ink painter mixes from one stick, from clear to scorched, as densities that look evenly spaced. | `pyntpot.ink.INK_TONES` | ink tones |
| printing block | A plank with a mark left standing in it, which prints one colour of a woodblock print: a coverage mask as a knife leaves it, in facets, crisp on both sides. | `pyntpot.ink.cut_block`, `pyntpot.ink.print_block` | printing block, printing blocks |
| impression | How one printing block prints: the wood's grain, the baren's arcs, the bare fibres, and how far out of register it lands. | `pyntpot.ink.Impression` | no |
| baren | The flat round pad a printer rubs the back of the paper with, which leaves faint arcs in a wide flat colour. | `pyntpot.ink.Impression` | baren |
| bokashi | A colour graded on the printing block by hand, brushed on full at one side and wiped away towards the other. | `pyntpot.ink.bokashi` | bokashi |
| tip | The brush's bristles, sampled across and along a stroke as it is stamped. | `pyntpot.ink.Brush` | no |
| brush sheet | [The catalogue of brush cells](https://findlaywebb.github.io/pyntpot/reference/brushes/): stroke treatments by row `"1"` to `"8"`, the rows that are a nib, and ink colours by the id's three-letter prefix and column. A brush id `<PREFIX><row>-<column>` such as `MAJ2-a` is an opaque cell name; `ink` never reads the prefix as a feature class. | `pyntpot.ink.brush_from_id`, `pyntpot.ink.brush_sheet` | brush sheet |
| reference sheet | One picture of everything there is to choose from, each named: the pigment sheet, every pigment as three washes, and the brush sheet painted, every brush id stroked once. Not the paper's `Sheet`. | `pyntpot.letters.paint_pigment_sheet`, `pyntpot.letters.paint_brush_sheet` | no |
| treatment | One row of the brush sheet, `1` to `8`: [how a brush behaves](https://findlaywebb.github.io/pyntpot/reference/brushes/), how dark, how many bristles, how dry, whatever its width and ink. | `pyntpot.ink.brush_from_id` | treatment, treatments |
| dab | One small mark of a brush pressed and lifted rather than pulled: the wood's texture is laid in dabs. | | dab, dabs |
| hatching | Tone made of pen strokes laid side by side, closer together where it is darker; `hatch` gives the strokes and `ink_lines` inks them. | `pyntpot.ink.hatch`, `pyntpot.ink.ink_lines` | hatching, Hatching |
| hachure | A pen stroke straight down the fall of a hill. Old maps lay them in rows, each between two heights, thicker on the side away from the light; `hatch_rows` gives them. | `pyntpot.ink.hatch_rows`, `pyntpot.ink.HatchedRows` | hachure, hachures |
| looseness | How far a line redrawn by hand strays from the line it was: a setting for each fault, all 0 until set. | `pyntpot.ink.Looseness` | no |
| sway | The slow stray of a drawn line to either side, over some tens of pixels. | `pyntpot.ink.Looseness` | no |
| tremor | The quick shake of a drawn line, over a few pixels. | `pyntpot.ink.Looseness` | no |
| pull | One stretch of a line drawn without lifting the pen; a long line is made in several. | `pyntpot.ink.Looseness` | no |
| variation | How much one thing in a drawing differs from the next of its kind, in place, turn, size, bend and form. | `pyntpot.ink.Variation` | no |
| warp | To move a whole drawing by one smooth field, as if its paper had stretched, so that what touched still touches. | `pyntpot.ink.warp` | no |
| group | One thing several shapes make up, as a leaf is a blade and its veins; `select` finds it whole. | `pyntpot.ink.Group` | no |
| selector | What picks parts of a drawing: a class, an id, everything, or a test of a shape. | `pyntpot.ink.select` | no |
| recipe | How a drawing is painted, said once for every part of a kind: a handling for each selector, a later one changing what it names. | `pyntpot.ink.Recipe` | no |
| handling | How one kind of part is painted: its pigments, its strength, how it is filled, what it is drawn with and how loosely. | `pyntpot.ink.Handling` | no |
| pen | A point that lays a line of its own width, as against a brush's bristles: a nib, a ruling pen, a pencil or a crayon. A dry one, the last two, marks the paper's high places. | `pyntpot.ink.Pen` | no |
| ruled line | A line drawn against a straightedge: steady, a little heavy where it starts, and over or short of its corner. | `pyntpot.ink.ruled` | no |
| stipple | Tone made of dots, more of them where it is darker. | `pyntpot.ink.stipple` | stipple, Stipple |
| tint | A tone as an old print makes it: a crayon's grain on a stone, an engraver's dots or parallel lines, or the velvet of a mezzotint. | `pyntpot.ink.tint` | no |
| misfit | How far hand colouring lies off the outline it was meant to fill: over it here, short of it there. | `pyntpot.ink.misfit` | misfit |
| accumulator | The float array a stroke's bristles deposit ink into, before `ink_density` turns it into a density. | `pyntpot.ink.ink_density` | accumulator, accumulators |
| profile | Values sampled evenly from a stroke's start to its end that say how its width, its density or its mix changes along it. | `pyntpot.ink.Along`, `pyntpot.ink.stamp_along` | no |
| mix | The shares of the pigments one stroke is laid in, which may change along it; read back as one density a pigment, each its own pigment layer. | `pyntpot.ink.Along`, `pyntpot.ink.pigment_densities` | no |
| line class | The kind of a line on the map, such as a major road, a lane or a river, by which the style picks its brush and width. | `pyntpot.ink.BrushStyle` | line class, line classes |
| drawing | A picture given as shapes rather than painted: an SVG file, read by `read_svg` as its shapes, back to front, fitted to a canvas. `paint_drawing` paints it whole. | `pyntpot.ink.read_svg`, `pyntpot.ink.paint_drawing` | no |
| shape | One filled or stroked outline of a drawing, on the canvas: its flattened lines, its fill and stroke colours, and its coverage mask. | `pyntpot.ink.Shape` | no |
| pigment registry | The one catalogue of pigments: each with its canonical name, colour, transparency (or none, meaning the paper's `km_transparency`) and Colour Index code, looked up by name with the nearest names suggested on a miss. Read-only: adding pigments gives a new registry. | `pyntpot.ink.PIGMENT_REGISTRY` | pigment registry |
| line effect | A casing, reserve, glow or shadow laid round a line class or the route, composited on the colours beneath rather than glazed; off unless a theme sets one. Never applied to lettering or leaders. | | line effect, line effects |
| effect stack | A line class's ordered line effects, at most one of each kind, applied in order; a theme gives one, or an effect preset's name, per line class. | `pyntpot.maps.EffectStack` | effect stack, effect stacks |
| effect preset | [A named effect stack](https://findlaywebb.github.io/pyntpot/reference/line-effects/#preset-expansions), such as `cased`, `halo` or `lifted`, that a line class takes by name. | | effect preset, effect presets |
| casing | A line effect: [a band of a colour round a line](https://findlaywebb.github.io/pyntpot/reference/line-effects/#casing) and under it, so the line reads against what it crosses. A pen casing leaves the paper between [two ink lines](https://findlaywebb.github.io/pyntpot/reference/line-effects/#pen-casing), with the wash beneath it lifted back to the paper. | `pyntpot.ink.Casing`, `pyntpot.ink.casing`, `pyntpot.ink.PenCasing`, `pyntpot.ink.pen_casing` | casing, casings, pen casing |
| reserve | A line effect: [the paper laid back in a ring](https://findlaywebb.github.io/pyntpot/reference/line-effects/#reserve) round a line, every pigment beneath it lifted, with an optional pool of pigment gathered just outside the ring. | `pyntpot.ink.Reserve`, `pyntpot.ink.reserve` | reserve, reserves |
| casing union | One casing or reserve laid once round several line classes as [one footprint](https://findlaywebb.github.io/pyntpot/reference/line-effects/#casing-unions), so one class's ring never shows through another's line. | | casing union, casing unions |
| glow | A line effect that [lifts the colours round a line](https://findlaywebb.github.io/pyntpot/reference/line-effects/#glow) toward the paper, with a hard spread and a soft blur; it never darkens. | `pyntpot.ink.Glow`, `pyntpot.ink.glow` | no |
| shadow | A line effect: [a soft, offset darkening](https://findlaywebb.github.io/pyntpot/reference/line-effects/#shadow) beside a line, falling away from the hillshade's light and never over the line itself. | `pyntpot.ink.Shadow`, `pyntpot.ink.shadow` | no |

### Lettering

| Term | Meaning | In the code | Tooltip |
| --- | --- | --- | --- |
| hand | The lettering writer, reading its face through `OutlineFont`. | `pyntpot.letters.Hand` | no |
| face | The typeface the hand writes from: a font whose glyph outlines become pen paths. | `pyntpot.letters.FaceStyle` | no |
| glyph | One character's shape in the face, read as an outline and traced into strokes. | `pyntpot.letters.Hand` | glyph, glyphs |
| trace | How a glyph becomes strokes: `centreline` thins it to its skeleton and writes that, `outline` draws round its edge. The face style's `label_trace` chooses it, or a hand's `trace` for that hand. | `pyntpot.letters.FaceStyle` | no |
| skeleton | The one-pixel centre line a glyph's filled shape is thinned to, which the centreline trace walks into pen strokes. | `pyntpot.letters.skeleton` | skeleton, skeletons |
| setting | One request to the hand: a text at a size, set along a line or flat beside an anchor, with its slant, tracking, ink and backing-wash flag. The outcome of placement, not an input to it. | `pyntpot.letters.Setting` | no |
| mark | One stroke the hand or a caller's furniture (the maps side's, for one) produces for the nib to run along, in display pixels, with its role, ink, size and pen tilt. | `pyntpot.letters.Mark` | no |
| backing wash | [A pale patch of the paper's own colour](https://findlaywebb.github.io/pyntpot/explanation/the-hand-and-the-nib/#a-ground-to-write-on) lifted under a name, not under its pin or leader, so it reads over paint; a setting's `backing_wash` flag asks for it, and the nib style's `label_backing_wash` says whether a style lays any. | `pyntpot.letters.Setting` | backing wash, backing washes, Backing wash |
| letter cover | A setting's letters filled, as a coverage mask for `wash`: their outlines with the counters open, each letter varied whole. | `pyntpot.letters.Hand` | no |
| carried face | One of the six faces the package ships, asked for by name: the print hand, an engraver's roman and italic, a copperplate and two cursives. | `pyntpot.letters.face_names` | no |
| joined face | A face whose letters touch, as a copperplate's or a cursive's do; along a path it is bent and not turned letter by letter. | `pyntpot.letters.face_names` | no |
| inking | How filled letters are put on paper: how far the hand strays, how far the ink gains and how unevenly it lies. Engraved, penned, pencilled or crayoned. | `pyntpot.letters.InkingStyle` | no |
| small capitals | Capitals at 0.78 of the type size, set for the small letters of a text. | `pyntpot.letters.Setting` | small capitals |
| nib plate | The lettering's own RGBA plate: marks stroked through the ink engine on the paper's colour, composited normally rather than multiplied. The lettering stage keeps it in the fetch cache as `labels-centreline.webp` or `labels-outline.webp`; `nib_rgba` hands it back as arrays without writing it. | `pyntpot.letters.nib_plate`, `pyntpot.letters.nib_rgba`, `pyntpot.letters.letter_over`, `pyntpot.letters.NibSurface` | nib plate, nib plates, Nib plate |
| leader | [The thin line](https://findlaywebb.github.io/pyntpot/how-to/write-a-theme/#change-the-pin-at-the-end-of-a-leader) from a name set beside its anchor to that anchor, ending at its pin; on a chart, from a note to what it names. | `pyntpot.letters.leader` | leader, leaders |
| pin | [The small icon](https://findlaywebb.github.io/pyntpot/how-to/write-a-theme/#change-the-pin-at-the-end-of-a-leader) a leader ends in, on the place it names: an open ring facing the leader, unless a theme's `pin_icon` chooses another. | `pyntpot.maps.LetteringStyle` | no |

### Charts

| Term | Meaning | In the code | Tooltip |
| --- | --- | --- | --- |
| panel | A box of the page with a measure across it and another up it, which a chart's parts are drawn on. | `pyntpot.charts.Panel` | no |
| dial | A round chart's place: a centre, a radius, and how much of a turn it goes. | `pyntpot.charts.Dial` | no |
| measure | What says where along a side a value falls: equal steps, equal ratios, names or days. | `pyntpot.charts.Measure` | no |
| part | One thing a chart shows, such as its grid, its bars or a note; it takes the panel or the dial it is on first. | `pyntpot.charts.ChartPart` | no |
| manner | What a plate is made with: paper, pens, colouring, faces and pots, as an engraver's or a lithographer's. | `pyntpot.charts.Manner` | no |
| pot | One of a manner's colours; a part with no colour of its own takes the first that no part before it has used. | `pyntpot.charts.Manner` | no |
| spans | Stretches of a panel's measure, each a box with a name, as reigns are set under a history. | `pyntpot.charts.Spans` | no |
| tallies | Counts as piles of small bars, each pile off its own place, as deaths are off a street. | `pyntpot.charts.Tallies` | no |
| coil | Amounts as lengths of ribbon wound from the outside in, one ribbon or several side by side. | `pyntpot.charts.Coil` | no |
| flow band | A way across a panel, as wide as the amount that goes along it. | `pyntpot.charts.FlowBand` | flow band, flow bands |

### Atlas

| Term | Meaning | In the code | Tooltip |
| --- | --- | --- | --- |
| atlas | The part of the package that paints countries, continents and the whole Earth; a `map` is the picture of one track. | `pyntpot.atlas` | no |
| map panel | A panel whose two values are a longitude and a latitude: a box, and how the Earth is laid flat in it. | `pyntpot.atlas.MapPanel` | map panel, map panels |
| globe projection | A way to lay the round Earth flat. `pyntpot.maps.Projection` is another thing: one track's degrees as metres. | `pyntpot.atlas.GlobeProjection` | no |
| region | An area with a name and often a code: a country, a part of one, or a county from a file. | `pyntpot.atlas.Region` | no |
| coast | Where land meets water on an atlas's map. | `pyntpot.atlas.Land` | no |
| border | Where two regions meet on an atlas's map. A disputed one is drawn broken. | `pyntpot.atlas.Land` | no |
| rim | The edge of an atlas's map itself: its box, a globe's circle or the oval of the world. | `pyntpot.atlas.MapPanel` | no |
| graticule | A map's meridians and parallels. | `pyntpot.atlas.Graticule` | graticule |
| degree frame | A border of dark and light bars round an atlas's map, a bar to so many degrees, with the figures outside it. | `pyntpot.atlas.DegreeFrame` | degree frame |
| edging | A country's colour laid in a band along the inside of its coast and its borders, and fading inland. | `pyntpot.atlas.Land` | no |
| city | A town of any size that an atlas's map marks with a dot and a name. A `place` is a settlement that a caller names for a route map. | `pyntpot.atlas.City` | no |

### Maps

| Term | Meaning | In the code | Tooltip |
| --- | --- | --- | --- |
| track | The recorded GPS path being mapped: its points, and optionally their heights and times. | `pyntpot.maps.Track` | no |
| route | The painted line of the track on the map; not the track itself. | | no |
| map | The picture of one track: the paper, washes, pen and lettering laid on its card, as `compose` returns it and `pyntpot map` writes it. The maps side's word: no name `ink` or `letters` exports uses it. | `pyntpot.maps.compose` | no |
| card | The coordinate frame of one map: a box in card metres and the display and render pixel grids it maps to; converts between them. A canvas is the raster a plate is painted on; a card is the frame that says where things go on it. Not the picture: that is the map. | `pyntpot.maps.Card` | no |
| display pixels | The card's display grid, origin top left, y down, that `Card.xy` maps card metres to; marks, settings and type sizes are in it. | `pyntpot.maps.Card` | display pixels |
| render pixels | The finer grid a plate is painted on: display pixels times `Card.render_scale`; brushes and canvases are in it. A sheet's `w` and `h` count them. | `pyntpot.maps.Card` | render pixels |
| plate | [One painted raster layer](https://findlaywebb.github.io/pyntpot/explanation/the-painters-order/#composition): paper, wash, pen, labels; the painter writes each to disk. | | no |
| plates | The set of plates plus its manifest, `plates.json`, for one render. | `pyntpot.maps.Plates` | no |
| manifest | The plates' sidecar record (`plates.json`): the base hash, the files written and the measurements later stages read. | `pyntpot.maps.Manifest` | no |
| basemap | The fetched and projected layers for a bounding box; it carries the cache key it was built under. | `pyntpot.maps.Basemap`, `pyntpot.maps.fetch` | basemap, basemaps |
| ribbon | [The trimmed extent of the painted ground](https://findlaywebb.github.io/pyntpot/reference/style-fields/#ribbon) round the track: the washes stop at its edge and the paper shows beyond it; its radius grows with the root of the track's box. | `pyntpot.maps.Style`, `pyntpot.maps.RibbonStyle` | ribbon |
| cover class | [The kind of a land cover area](https://findlaywebb.github.io/pyntpot/reference/style-fields/#cover), such as wood, meadow or water, by which the style picks its pigment and wash. | `pyntpot.maps.Style`, `pyntpot.maps.CoverStyle` | cover class, cover classes |
| cover patch | One four-connected piece of a single cover class on the painter's label raster; a theme's `min_patch_px` folds the small ones into their largest neighbour. | `pyntpot.maps.painter.patches.patches` | cover patch, cover patches |
| water-line | One of [the fading lines](https://findlaywebb.github.io/pyntpot/how-to/draw-water-lines-and-bridges/#line-the-shores) that follow a lake's or the sea's shore out into the water, each fainter and thinner than the last; a theme's `water_lines` says how many, on a chart `Shapes(lined=8)` does, and on an atlas's map `Sea(lined=6)` and `Lakes(lined=4)` do. Not a watercourse, which is a river or a stream. | `pyntpot.maps.BasemapStyle`, `pyntpot.charts.Shapes`, `pyntpot.atlas.Sea` | water-line, water-lines |
| dark grid | The painter's coarse grid of how dark the painted map is, cell by cell, which label placement reads to keep names on light ground. | `pyntpot.maps.DarkGrid` | dark grid |
| elevation grid | An n by n lattice of elevations over a bounding box, as an elevation provider returns it and the fetch cache stores it. | `pyntpot.maps.ElevationGrid` | elevation grid, elevation grids |
| lettering | Placed labels and spans plus their painted plate. | `pyntpot.maps.Lettering`, `pyntpot.maps.letter`, `pyntpot.maps.LetteringStyle` | no |
| label | One name on the map as the lettering places it: its text, its anchor, its kind and the box it takes. | `pyntpot.maps.Label` | no |
| annotations | Caller-supplied landmarks, roads, places, span requests and journal notes. | `pyntpot.maps.Annotations` | no |
| landmark | A named thing a map letters beside the route, such as a fell, a bridge or a bakery: one the caller names, at its own coordinates or looked up among the basemap's candidates, or one the lettering ranks and picks itself. | `pyntpot.maps.Annotations`, `pyntpot.maps.Landmark` | no |
| place | A settlement the caller names for the lettering always to letter. | `pyntpot.maps.Annotations` | no |
| point of interest | A point the caller marks on the map at its own coordinates: a mapping with a `name`, a `lat` and a `lng`, and optionally a `kind`, `symbol`, `always_label` and `note`, drawn as a pin or a house with its name. `fetch` and `vector_layers` take them as `points_of_interest`. Not a place, which is a settlement named for the lettering. | `pyntpot.maps.fetch`, `pyntpot.maps.Basemap` | no |
| journal note | A sentence of the caller's own, at most 60 characters, pinned to a lat/lng on the card: lettered as a flat block with a leader, seated before any other name and never moved or dropped after it; at most 6 a map. | `pyntpot.maps.JournalNote` | journal note, journal notes |
| span | The placed stretch of the route with a name and an intent: resolved to a pair of track indices and drawn beside the route. | `pyntpot.maps.Span` | no |
| span request | A caller's ask to mark a stretch of the route, each end stated once by point index, kilometre or seconds from the start; lettering resolves it into a span. | `pyntpot.maps.SpanRequest` | span request, span requests |
| candidate | One ranked annotation option for a track: a named road, a climb, a settlement or a landmark, with its rank within its kind, where it is, and the row the export writes. | `pyntpot.maps.candidates.candidate.Candidate` | no |
| candidate export | What a track passes, for a caller to choose names from: the route's totals and the settlements it passed, in order, each climb grounded in that route, and every landmark candidate beside it, as one JSON-ready dictionary read from the fetch cache under the track's key. | `pyntpot.maps.candidate_export` | candidate export |
| vector layers | The basemap's layers as SVG path data in card metres, read from the fetch cache under the track's key, with the landmarks chosen for the box and the caller's points of interest (the style's picks replacing the chosen landmarks), for a caller that draws its own map instead of painting one. Not the painter's layers. | `pyntpot.maps.VectorLayers`, `pyntpot.maps.vector_layers` | vector layers |
| style | Every style group a map is painted, lettered and composed with, as one value. | `pyntpot.maps.Style` | no |
| style group | One layer's share of the style, a frozen dataclass of the fields its readers read: `PaperStyle`, `NibStyle`, `BasemapStyle` and the rest. Each is a frozen, keyword-only dataclass named `<Group>Style`. | `pyntpot.maps.Style` | style group, style groups |
| theme | A YAML file that names a base theme with `extends` and gives only the style fields it changes; a theme name such as `sepia` chooses a packaged one. The default theme is the model's defaults with nothing overridden. | `pyntpot.maps.Style.named`, `pyntpot.maps.Style.from_yaml`, `pyntpot.maps.Style.from_theme` | no |
| base theme | The theme an override theme's `extends` names; its values hold wherever the override is silent. `default` when `extends` is absent. | `pyntpot.maps.Style.from_theme` | base theme |
| colour alias | A theme's or a palette's own name for a pigment: a named pigment, or the anonymous pigment of a hex, its transparency with it. It names no other alias and no built-in pigment, and a colour field that names it takes that pigment's colour when the theme loads. | | colour alias, colour aliases |
| palette | A named, shareable set of colour aliases that a theme chooses with `palette`, by name like a theme; it imports from and exports to a GIMP `.gpl` file. | `pyntpot.maps.Palette` | palette, palettes |
| digest | A hash of some of the style's groups: `base_digest` keys the base plates, `lettering_digest` the lettering and `digest` the whole style, so a change repaints only what its digest covers. | `pyntpot.maps.Style` | no |
| route ink | How the route is drawn on the map: its `drawn_as` (`pen` or `solid`), its width in display pixels, its colour, its blend and its opacity; the width also sets how near two passes of a retraced route have to come to be drawn as one stroke. The style field `Style.route_ink`, a theme's `route_ink` table; a caller feeds its colour and width through `Style.with_route_ink`, and a fed colour also sets the ink of the "start" and "finish" markers (`nib.label_route_ink`). | `pyntpot.maps.Style`, `pyntpot.maps.RouteInkStyle` | route ink |
| credit | One data source's attribution: the full text, a link, and the short line drawn on the map. A chart has one line of it, at its foot. | `pyntpot.maps.Credit` | no |
| fetch cache | The directory a fetch keeps its provider payloads in, keyed on the track's box, the margin and the providers' ids, which also holds each key's plates and lettering. | `pyntpot.maps.Cache` | fetch cache |
| fetch margins | How far beyond a track's extent the features and elevation, and the land cover, are fetched; each 0 to 20 000 m, the land cover at least the features. `Cache.margins` holds them. | `pyntpot.maps.FetchMargins` | fetch margins |
| provider | A source of map data behind the `Features` or `Elevation` protocol; the shipped ones are `OverpassFeatures` and `OpenTopoData`. | `pyntpot.maps.OverpassFeatures`, `pyntpot.maps.OpenTopoData`, `pyntpot.maps.Features`, `pyntpot.maps.Elevation` | no |
| features payload | What a features provider returns for a box: its nodes, ways and relations in order, each with OpenStreetMap tags. The fetch cache keeps it as its own JSON, which is the part of an Overpass reply the basemap reads. | `pyntpot.maps.FeaturePayload`, `pyntpot.maps.FeatureNode`, `pyntpot.maps.FeatureWay`, `pyntpot.maps.FeatureRelation`, `pyntpot.maps.FeatureMember` | features payload |

### Reading the docs

| Term | Meaning | In the code | Tooltip |
| --- | --- | --- | --- |
| rung | One step of the watercolour tutorial: a script in `examples/` and the section that teaches it. There are seven, from stretching the paper to composing the painting. | | rung, rungs |
| reference | One entry of docs/explanation/references.md: a technique, its key, its canonical source and design input, and where the code implements it. | | no |

## Terms a contributor meets

| Term | Meaning | In the code |
| --- | --- | --- |
| keyed generator | A random generator of one item's own, seeded from a seed and words naming the item (its points, its wash's name, its position, a glyph's row, place in the row and character), never from how many draws the items before it took. | `pyntpot.ink.keyed.keyed_rng` |
| ink pad | One line class's accumulator on a plate's grid, which strokes are laid into and density is read back from. | `pyntpot.ink.pad.InkPad` |
| layers | The typed geometry and measurements of a basemap that the painter reads; the base hash covers exactly these and the card. | `pyntpot.maps.Layers` |
| elevation patch | The elevation samples a basemap carries, placed in card metres. | `pyntpot.maps.ElevationPatch` |
| deck | The stretch of a drawn road that a mapped bridge carries over painted water, its ends on the banks: the water is broken under it and a parapet, a short pen line, is drawn along each side. Read off the painted river, which is wider than the real one, not off the mapped bridge's length. | `pyntpot.maps.painter.bridges.decks` |
| backdrop | What every name on the card is priced against: the card, the route in display pixels, the dark grid, the named road centrelines and the water. | `pyntpot.maps.lettering.placement_costs.Backdrop` |
| terms | What one name is priced against where it is tried: the card, the dark grid, the boxes already on the map, the roads it is charged for crossing, the weighted route, the water and the route's segments its leader is charged for crossing. | `pyntpot.maps.lettering.placement_costs.Terms` |
| seat | One place a name could be written: the box it would take, with its leader or the window of its line. The placer prices many and gives the name the cheapest. | `pyntpot.maps.SeatReport` |
| price | What one fault of a seat costs a name, or what clear space is worth to it; a theme sets them under `lettering.placement`. | `pyntpot.maps.PlacementStyle` |
| placement report | Why each name on a card went where it did: its seat, the cost of every term, the runners-up, and the card's metrics. | `pyntpot.maps.PlacementReport` |
| water | The lakes and watercourse strokes a flat name and its backing wash keep off, in display pixels. | `pyntpot.maps.lettering.placement_water.Water` |
| rail | One step of an offset ladder the lettering tries nearest first: the line a span is drawn on beside the route, a side of the route carrying as many as `place_spans`'s `rails`, or the clear gap between a flat name and its anchor. Not a rung, which is a step of the tutorial. | `pyntpot.maps.lettering.spans.place_spans`, `pyntpot.maps.PlacementStyle` |
| review image | Either picture `diff_images.py` draws of a golden or docs image whose pixels changed, the diff image or the crop image, written under the output directory at the image's own path; `publish_diffs.py` commits them to `pr-assets` for a PR body. Test tooling only. | |
| diff image | The review image of a whole changed image: before, after, a heat map of the change and its key, shrunk to fit a phone-width PR body. Written as `<path>.diff.png` by the golden tests' `diff_render.py`. | |
| crop image | The review image of the most-changed region at 1:1: before, after and the heat map over the changed pixels' padded box, and a locator. Written as `<path>.crop.png` by the golden tests' `diff_render.py`. | |
| gallery picture | A finished painting the gallery shows: one script in `examples/pictures/` and one entry in its family's file. Not a docs image, which illustrates a page. | |
| family | The gallery pictures of one page, in the file `examples/pictures/<family>.toml`, with a title, a place in the gallery and an opening paragraph. | |
| contact sheet | The gallery's first page as GitHub shows it: every gallery picture's thumbnail, each linked to the picture on its family's page. Generated. The site has the hang in its place. | |
| hang | The gallery on the site: its pictures on walls, in rooms, in place of the contact sheet and the families' Markdown pages. A family's `hang` lists its walls, by hand; a picture it leaves out is hung by a rule. | |
| room | A family's page in the hang, and its part of the first page. | |
| wall | What is seen together in a room: one, two or three gallery pictures, or a detail. | |
| detail | A piece of a gallery picture's sheet, shown pixel for pixel. A picture has one at most. Committed. | |
| tile | One of the squares of 512 pixels that a whole sheet is cut into for the close view, where the sheet is seen at full size. Painted by CI after a publish and never committed. | |
| stage | The sheet as one painting call of its own script left it. A gallery picture's page steps through them. Kept with the tiles. | |
| reading | The figure behind a mark that is drawn and not lettered, shown when the mark is pointed at. It comes from the data and the scale the script draws with. | |
| block means | The mean colour of every 16-pixel block of a gallery picture before it was encoded, kept as a small PNG; a fresh paint is compared with them. | |
| crop sheet | Seven crops of a picture at 1:1 and a key to where they were cut, written by `examples/look.py` to judge a picture at its own size. | |
| test place | The focus place whose fixture the map tests read and whose card the parity goldens hold: Ambleside. `tests/support/paths.py` holds its fixture's directory and key. Test tooling only. | |

## Retired words

| Retired | Say instead |
| --- | --- |
| label plate | nib plate |
| callout | landmark |
| raster card | map |
| recorded route | track |
| centreline route | centreline trace |
| outline route | outline trace |
