<!-- Generated from GLOSSARY.md by tests/support/glossary.py. Edit GLOSSARY.md, then run: PYTHONPATH=tests uv run python -m support.glossary -->
# Glossary

Every term these docs use, what it means and where it lives in the code. The docs use one name for each of these and no other. A term underlined on a page shows its meaning when you point at it. The source is [GLOSSARY.md](https://github.com/findlaywebb/pyntpot/blob/main/GLOSSARY.md) in the repository.

## Painting

| Term | Meaning | In the code |
| --- | --- | --- |
| <span id="term-sheet"></span>sheet | The paper's noise fields, seeded; never the map. | `pyntpot.ink.Sheet` |
| <span id="term-toned-paper"></span>toned paper | Paper with a colour of its own, buff to black, that is the middle or the dark of a picture; body colour and chalk are its light. | `pyntpot.ink.PAPERS` |
| <span id="term-pulp"></span>pulp | What a toned paper shows it is made of: flecks, blotches and fibres lighter and darker than the sheet. | `pyntpot.ink.PaperStyle` |
| <span id="term-pastel"></span>pastel | Powder rubbed off a stick by the paper's tooth, in grains with dust between them, and smeared with a finger; chalk is the same mark. | `pyntpot.ink.pastel` |
| <span id="term-body-colour"></span>body colour | A pale pigment that covers what is under it, for light over dark: gouache, or the white of a heightened drawing. | `pyntpot.ink.Pigment` |
| <span id="term-damp"></span>damp | How wet a sheet is, from 0, on which a wash dries as crisp as it was laid, through the usual 1 to a soaked 3; it moves how soft the edges are and not how strong the wash is. | `pyntpot.ink.Sheet` |
| <span id="term-proof"></span>proof | A picture painted small to see how it will look, on the same paper, before it is painted at full size: a sheet with a `scale` under 1. | `pyntpot.ink.Sheet` |
| <span id="term-full-size-pixels"></span>full-size pixels | The pixels of the picture at the size it is designed for, which is a `scale` of 1. Lengths handed to a function along with a sheet are in them; positions and arrays are in render pixels. | `pyntpot.ink.Sheet` |
| <span id="term-tooth"></span>tooth | [The paper's height](https://findlaywebb.github.io/pyntpot/tutorials/paint-a-watercolour/stretch-the-paper/#vary-it), high where the paper stands up: a wash lightens where the tooth is high, and granulation settles where it is low. The sheet's `paper` field. | `pyntpot.ink.Sheet` |
| <span id="term-paper-kind"></span>paper kind | What a sheet is made of as water meets it: `hot`, `cold` or `rough` pressed, `xuan`, `washi` or `silk`. A sheet with a kind has a `height` for a brush to catch on and can be painted wet. | `pyntpot.ink.Sheet` |
| <span id="term-wet-wash"></span>wet wash | A wash worked in stages while it is wet: laid, left, dropped into, tilted, lifted and let dry into layers. | `pyntpot.ink.WetWash` |
| <span id="term-drying-time"></span>drying time | How long a full wash takes to dry, which is the unit a wet wash waits in: it is dry at about 1.2, and water let into it from about 0.7 runs back and leaves a line. | `pyntpot.ink.WetWash` |
| <span id="term-behaviour"></span>behaviour | How a pigment moves in water, as four ratings from 0 to 1: how it granulates, stains, blossoms when rewetted and spreads. | `pyntpot.ink.Behaviour`, `pyntpot.ink.BEHAVIOURS` |
| <span id="term-granulation"></span>granulation | Pigment settling into the paper's low places as a wash dries, so [the wash reads grainy](https://findlaywebb.github.io/pyntpot/explanation/how-the-wash-works/#granulation-the-pigment-finds-the-paper); the sheet's `gran_px` sets the size of its grain. | `pyntpot.ink.Sheet` |
| <span id="term-foxing"></span>foxing | The [small rust specks](https://findlaywebb.github.io/pyntpot/tutorials/paint-a-watercolour/stretch-the-paper/) of an old sheet of paper, laid by the paper plate; `PaperStyle.paper_foxing` sets how strong. | `pyntpot.ink.paper_plate`, `pyntpot.ink.PaperStyle` |
| <span id="term-canvas"></span>canvas | A world-unit box and the pixel grid it paints to. | `pyntpot.ink.Canvas` |
| <span id="term-wash"></span>wash | A pigment field laid on the paper. | `pyntpot.ink.wash` |
| <span id="term-coverage-mask"></span>coverage mask | The array in 0 to 1 that says where a wash goes, 1 inside the shape and 0 outside: the first argument of `wash`. | `pyntpot.ink.wash` |
| <span id="term-body"></span>body | The flat, even part of a wash inside its edge; `wash`'s `body` is the body's density. | `pyntpot.ink.wash` |
| <span id="term-pool"></span>pool | The extra density a wash carries in [a band just inside its edge](https://findlaywebb.github.io/pyntpot/explanation/how-the-wash-works/#edge-darkening-pigment-gathers-where-the-water-stopped), where the pigment gathers as the water dries: a real wash's edge darkening. `wash`'s `pool`; a reserve's `pool` is the same gathering in a faint line just outside its ring. | `pyntpot.ink.wash` |
| <span id="term-backrun"></span>backrun | A second front of water pushing deposited pigment ahead of it, leaving [a pale centre and a dark, crenellated ridge](https://findlaywebb.github.io/pyntpot/explanation/how-the-wash-works/#four-more-behaviours) where it dries. | `pyntpot.ink.bloom.bloom`, `pyntpot.ink.Blooms`, `pyntpot.ink.WashOptions` |
| <span id="term-charge"></span>charge | To touch drops of a second pigment into a wash while it is wet and let them run; `charge` returns what they come to as a density. | `pyntpot.ink.charge` |
| <span id="term-wash-cell"></span>wash cell | One shape of a label raster painted by `wash_cells`: a wash that touches its neighbours and keeps a pooled edge of its own. | `pyntpot.ink.wash_cells` |
| <span id="term-salt"></span>salt | Crystals dropped on a wet wash, each of which drinks the pigment under it into a pale, ragged star. | `pyntpot.ink.salt` |
| <span id="term-resist"></span>resist | Marks laid on the paper before a wash to keep it off: masking fluid at a full grip, a wax candle at about half. | `pyntpot.ink.resist` |
| <span id="term-spatter"></span>spatter | Drops of paint flicked from a brush, most of them small, as a coverage mask. | `pyntpot.ink.spatter` |
| <span id="term-glaze"></span>glaze | Laying one pigment layer over another so the light passes through both and [the colours mix as transparent films](https://findlaywebb.github.io/pyntpot/explanation/how-the-wash-works/#two-washes-multiply-then-glaze), by the Kubelka-Munk model, rather than multiplying; `PaperStyle.km_glazing` turns it on. | `pyntpot.ink.composite`, `pyntpot.ink.PaperStyle` |
| <span id="term-pigment"></span>pigment | A colour a wash or a mark lays, named by its key; what a full-strength wash of it transmits, and what it shows over black as a share of that. | `pyntpot.ink.PIGMENTS`, `pyntpot.ink.TRANSPARENCY` |
| <span id="term-painter-s-pigment"></span>painter's pigment | A pigment named by the tube a painter buys (`ultramarine`, `burnt_sienna`), not by map role; held beside `PIGMENTS` in its own table and read by no map style. | `pyntpot.ink.PAINTERS_PIGMENTS`, `pyntpot.ink.PAINTERS_TRANSPARENCY` |
| <span id="term-cover-pigment"></span>cover pigment | The pigment one cover class paints: its colour and its own transparency, written in a theme as a reference or as `{pigment, transparency}` and held in `CoverStyle.pigments`. One with no transparency of its own takes the pigment's, else the class's built-in. | `pyntpot.maps.CoverPigment` |
| <span id="term-pigment-layer"></span>pigment layer | One layer of the pigment stack `composite` lays: a density, a pigment colour and optionally its transparency. Not the basemap's layers. | `pyntpot.ink.PigmentLayer` |
| <span id="term-density"></span>density | How much pigment or ink lies at a pixel, 0 to 1: what `wash` and `ink_density` return and a pigment layer carries. | `pyntpot.ink.ink_density` |
| <span id="term-brush"></span>brush | One mark-making tool, in render pixels: a tip of bristles stamped along a path. | `pyntpot.ink.Brush` |
| <span id="term-soft-brush"></span>soft brush | A round brush of soft hairs that changes shape as it is pressed, leaned and lifted, as Chinese and Japanese painters use: a `Tuft`, as against a `Brush`, whose bristles are a row of one width. | `pyntpot.ink.Tuft`, `pyntpot.ink.lay_strokes` |
| <span id="term-dip"></span>dip | The ink and the water a soft brush holds as a stroke begins: how dark, how wet, and how far it goes before it is dry. | `pyntpot.ink.Dip` |
| <span id="term-reach"></span>reach | The share of the paper's tooth a hair of a soft brush touches. Over 1 it floods the paper; as it falls, the low places are left bare. | `pyntpot.ink.tuft_hairs.Hairs` |
| <span id="term-ink-tones"></span>ink tones | The five tones an ink painter mixes from one stick, from clear to scorched, as densities that look evenly spaced. | `pyntpot.ink.INK_TONES` |
| <span id="term-printing-block"></span>printing block | A plank with a mark left standing in it, which prints one colour of a woodblock print: a coverage mask as a knife leaves it, in facets, crisp on both sides. | `pyntpot.ink.cut_block`, `pyntpot.ink.print_block` |
| <span id="term-impression"></span>impression | How one printing block prints: the wood's grain, the baren's arcs, the bare fibres, and how far out of register it lands. | `pyntpot.ink.Impression` |
| <span id="term-baren"></span>baren | The flat round pad a printer rubs the back of the paper with, which leaves faint arcs in a wide flat colour. | `pyntpot.ink.Impression` |
| <span id="term-bokashi"></span>bokashi | A colour graded on the printing block by hand, brushed on full at one side and wiped away towards the other. | `pyntpot.ink.bokashi` |
| <span id="term-tip"></span>tip | The brush's bristles, sampled across and along a stroke as it is stamped. | `pyntpot.ink.Brush` |
| <span id="term-brush-sheet"></span>brush sheet | [The catalogue of brush cells](https://findlaywebb.github.io/pyntpot/reference/brushes/): stroke treatments by row `"1"` to `"8"`, the rows that are a nib, and ink colours by the id's three-letter prefix and column. A brush id `<PREFIX><row>-<column>` such as `MAJ2-a` is an opaque cell name; `ink` never reads the prefix as a feature class. | `pyntpot.ink.brush_from_id`, `pyntpot.ink.brush_sheet` |
| <span id="term-reference-sheet"></span>reference sheet | One picture of everything there is to choose from, each named: the pigment sheet, every pigment as three washes, and the brush sheet painted, every brush id stroked once. Not the paper's `Sheet`. | `pyntpot.letters.paint_pigment_sheet`, `pyntpot.letters.paint_brush_sheet` |
| <span id="term-treatment"></span>treatment | One row of the brush sheet, `1` to `8`: [how a brush behaves](https://findlaywebb.github.io/pyntpot/reference/brushes/), how dark, how many bristles, how dry, whatever its width and ink. | `pyntpot.ink.brush_from_id` |
| <span id="term-dab"></span>dab | One small mark of a brush pressed and lifted rather than pulled: the wood's texture is laid in dabs. |  |
| <span id="term-hatching"></span>hatching | Tone made of pen strokes laid side by side, closer together where it is darker; `hatch` gives the strokes and `ink_lines` inks them. | `pyntpot.ink.hatch`, `pyntpot.ink.ink_lines` |
| <span id="term-hachure"></span>hachure | A pen stroke straight down the fall of a hill. Old maps lay them in rows, each between two heights, thicker on the side away from the light; `hatch_rows` gives them. | `pyntpot.ink.hatch_rows`, `pyntpot.ink.HatchedRows` |
| <span id="term-looseness"></span>looseness | How far a line redrawn by hand strays from the line it was: a setting for each fault, all 0 until set. | `pyntpot.ink.Looseness` |
| <span id="term-sway"></span>sway | The slow stray of a drawn line to either side, over some tens of pixels. | `pyntpot.ink.Looseness` |
| <span id="term-tremor"></span>tremor | The quick shake of a drawn line, over a few pixels. | `pyntpot.ink.Looseness` |
| <span id="term-pull"></span>pull | One stretch of a line drawn without lifting the pen; a long line is made in several. | `pyntpot.ink.Looseness` |
| <span id="term-variation"></span>variation | How much one thing in a drawing differs from the next of its kind, in place, turn, size, bend and form. | `pyntpot.ink.Variation` |
| <span id="term-warp"></span>warp | To move a whole drawing by one smooth field, as if its paper had stretched, so that what touched still touches. | `pyntpot.ink.warp` |
| <span id="term-group"></span>group | One thing several shapes make up, as a leaf is a blade and its veins; `select` finds it whole. | `pyntpot.ink.Group` |
| <span id="term-selector"></span>selector | What picks parts of a drawing: a class, an id, everything, or a test of a shape. | `pyntpot.ink.select` |
| <span id="term-recipe"></span>recipe | How a drawing is painted, said once for every part of a kind: a handling for each selector, a later one changing what it names. | `pyntpot.ink.Recipe` |
| <span id="term-handling"></span>handling | How one kind of part is painted: its pigments, its strength, how it is filled, what it is drawn with and how loosely. | `pyntpot.ink.Handling` |
| <span id="term-pen"></span>pen | A point that lays a line of its own width, as against a brush's bristles: a nib, a ruling pen, a pencil or a crayon. A dry one, the last two, marks the paper's high places. | `pyntpot.ink.Pen` |
| <span id="term-ruled-line"></span>ruled line | A line drawn against a straightedge: steady, a little heavy where it starts, and over or short of its corner. | `pyntpot.ink.ruled` |
| <span id="term-stipple"></span>stipple | Tone made of dots, more of them where it is darker. | `pyntpot.ink.stipple` |
| <span id="term-tint"></span>tint | A tone as an old print makes it: a crayon's grain on a stone, an engraver's dots or parallel lines, or the velvet of a mezzotint. | `pyntpot.ink.tint` |
| <span id="term-misfit"></span>misfit | How far hand colouring lies off the outline it was meant to fill: over it here, short of it there. | `pyntpot.ink.misfit` |
| <span id="term-accumulator"></span>accumulator | The float array a stroke's bristles deposit ink into, before `ink_density` turns it into a density. | `pyntpot.ink.ink_density` |
| <span id="term-profile"></span>profile | Values sampled evenly from a stroke's start to its end that say how its width, its density or its mix changes along it. | `pyntpot.ink.Along`, `pyntpot.ink.stamp_along` |
| <span id="term-mix"></span>mix | The shares of the pigments one stroke is laid in, which may change along it; read back as one density a pigment, each its own pigment layer. | `pyntpot.ink.Along`, `pyntpot.ink.pigment_densities` |
| <span id="term-line-class"></span>line class | The kind of a line on the map, such as a major road, a lane or a river, by which the style picks its brush and width. | `pyntpot.ink.BrushStyle` |
| <span id="term-drawing"></span>drawing | A picture given as shapes rather than painted: an SVG file, read by `read_svg` as its shapes, back to front, fitted to a canvas. `paint_drawing` paints it whole. | `pyntpot.ink.read_svg`, `pyntpot.ink.paint_drawing` |
| <span id="term-shape"></span>shape | One filled or stroked outline of a drawing, on the canvas: its flattened lines, its fill and stroke colours, and its coverage mask. | `pyntpot.ink.Shape` |
| <span id="term-pigment-registry"></span>pigment registry | The one catalogue of pigments: each with its canonical name, colour, transparency (or none, meaning the paper's `km_transparency`) and Colour Index code, looked up by name with the nearest names suggested on a miss. Read-only: adding pigments gives a new registry. | `pyntpot.ink.PIGMENT_REGISTRY` |
| <span id="term-line-effect"></span>line effect | A casing, reserve, glow or shadow laid round a line class or the route, composited on the colours beneath rather than glazed; off unless a theme sets one. Never applied to lettering or leaders. |  |
| <span id="term-effect-stack"></span>effect stack | A line class's ordered line effects, at most one of each kind, applied in order; a theme gives one, or an effect preset's name, per line class. | `pyntpot.maps.EffectStack` |
| <span id="term-effect-preset"></span>effect preset | [A named effect stack](https://findlaywebb.github.io/pyntpot/reference/line-effects/#preset-expansions), such as `cased`, `halo` or `lifted`, that a line class takes by name. |  |
| <span id="term-casing"></span>casing | A line effect: [a band of a colour round a line](https://findlaywebb.github.io/pyntpot/reference/line-effects/#casing) and under it, so the line reads against what it crosses. A pen casing leaves the paper between [two ink lines](https://findlaywebb.github.io/pyntpot/reference/line-effects/#pen-casing), with the wash beneath it lifted back to the paper. | `pyntpot.ink.Casing`, `pyntpot.ink.casing`, `pyntpot.ink.PenCasing`, `pyntpot.ink.pen_casing` |
| <span id="term-reserve"></span>reserve | A line effect: [the paper laid back in a ring](https://findlaywebb.github.io/pyntpot/reference/line-effects/#reserve) round a line, every pigment beneath it lifted, with an optional pool of pigment gathered just outside the ring. | `pyntpot.ink.Reserve`, `pyntpot.ink.reserve` |
| <span id="term-casing-union"></span>casing union | One casing or reserve laid once round several line classes as [one footprint](https://findlaywebb.github.io/pyntpot/reference/line-effects/#casing-unions), so one class's ring never shows through another's line. |  |
| <span id="term-glow"></span>glow | A line effect that [lifts the colours round a line](https://findlaywebb.github.io/pyntpot/reference/line-effects/#glow) toward the paper, with a hard spread and a soft blur; it never darkens. | `pyntpot.ink.Glow`, `pyntpot.ink.glow` |
| <span id="term-shadow"></span>shadow | A line effect: [a soft, offset darkening](https://findlaywebb.github.io/pyntpot/reference/line-effects/#shadow) beside a line, falling away from the hillshade's light and never over the line itself. | `pyntpot.ink.Shadow`, `pyntpot.ink.shadow` |

## Lettering

| Term | Meaning | In the code |
| --- | --- | --- |
| <span id="term-hand"></span>hand | The lettering writer, reading its face through `OutlineFont`. | `pyntpot.letters.Hand` |
| <span id="term-face"></span>face | The typeface the hand writes from: a font whose glyph outlines become pen paths. | `pyntpot.letters.FaceStyle` |
| <span id="term-glyph"></span>glyph | One character's shape in the face, read as an outline and traced into strokes. | `pyntpot.letters.Hand` |
| <span id="term-trace"></span>trace | How a glyph becomes strokes: `centreline` thins it to its skeleton and writes that, `outline` draws round its edge. The face style's `label_trace` chooses it, or a hand's `trace` for that hand. | `pyntpot.letters.FaceStyle` |
| <span id="term-skeleton"></span>skeleton | The one-pixel centre line a glyph's filled shape is thinned to, which the centreline trace walks into pen strokes. | `pyntpot.letters.skeleton` |
| <span id="term-setting"></span>setting | One request to the hand: a text at a size, set along a line or flat beside an anchor, with its slant, tracking, ink and backing-wash flag. The outcome of placement, not an input to it. | `pyntpot.letters.Setting` |
| <span id="term-mark"></span>mark | One stroke the hand or a caller's furniture (the maps side's, for one) produces for the nib to run along, in display pixels, with its role, ink, size and pen tilt. | `pyntpot.letters.Mark` |
| <span id="term-backing-wash"></span>backing wash | [A pale patch of the paper's own colour](https://findlaywebb.github.io/pyntpot/explanation/the-hand-and-the-nib/#a-ground-to-write-on) lifted under a name, not under its pin or leader, so it reads over paint; a setting's `backing_wash` flag asks for it, and the nib style's `label_backing_wash` says whether a style lays any. | `pyntpot.letters.Setting` |
| <span id="term-letter-cover"></span>letter cover | A setting's letters filled, as a coverage mask for `wash`: their outlines with the counters open, each letter varied whole. | `pyntpot.letters.Hand` |
| <span id="term-carried-face"></span>carried face | One of the six faces the package ships, asked for by name: the print hand, an engraver's roman and italic, a copperplate and two cursives. | `pyntpot.letters.face_names` |
| <span id="term-joined-face"></span>joined face | A face whose letters touch, as a copperplate's or a cursive's do; along a path it is bent and not turned letter by letter. | `pyntpot.letters.face_names` |
| <span id="term-inking"></span>inking | How filled letters are put on paper: how far the hand strays, how far the ink gains and how unevenly it lies. Engraved, penned, pencilled or crayoned. | `pyntpot.letters.InkingStyle` |
| <span id="term-small-capitals"></span>small capitals | Capitals at 0.78 of the type size, set for the small letters of a text. | `pyntpot.letters.Setting` |
| <span id="term-nib-plate"></span>nib plate | The lettering's own RGBA plate: marks stroked through the ink engine on the paper's colour, composited normally rather than multiplied. The lettering stage keeps it in the fetch cache as `labels-centreline.webp` or `labels-outline.webp`; `nib_rgba` hands it back as arrays without writing it. | `pyntpot.letters.nib_plate`, `pyntpot.letters.nib_rgba`, `pyntpot.letters.letter_over`, `pyntpot.letters.NibSurface` |
| <span id="term-leader"></span>leader | [The thin line](https://findlaywebb.github.io/pyntpot/how-to/write-a-theme/#change-the-pin-at-the-end-of-a-leader) from a name set beside its anchor to that anchor, ending at its pin; on a chart, from a note to what it names. | `pyntpot.letters.leader` |
| <span id="term-pin"></span>pin | [The small icon](https://findlaywebb.github.io/pyntpot/how-to/write-a-theme/#change-the-pin-at-the-end-of-a-leader) a leader ends in, on the place it names: an open ring facing the leader, unless a theme's `pin_icon` chooses another. | `pyntpot.maps.LetteringStyle` |

## Charts

| Term | Meaning | In the code |
| --- | --- | --- |
| <span id="term-panel"></span>panel | A box of the page with a measure across it and another up it, which a chart's parts are drawn on. | `pyntpot.charts.Panel` |
| <span id="term-dial"></span>dial | A round chart's place: a centre, a radius, and how much of a turn it goes. | `pyntpot.charts.Dial` |
| <span id="term-measure"></span>measure | What says where along a side a value falls: equal steps, equal ratios, names or days. | `pyntpot.charts.Measure` |
| <span id="term-part"></span>part | One thing a chart shows, such as its grid, its bars or a note; it takes the panel or the dial it is on first. | `pyntpot.charts.ChartPart` |
| <span id="term-manner"></span>manner | What a plate is made with: paper, pens, colouring, faces and pots, as an engraver's or a lithographer's. | `pyntpot.charts.Manner` |
| <span id="term-pot"></span>pot | One of a manner's colours; a part with no colour of its own takes the first that no part before it has used. | `pyntpot.charts.Manner` |
| <span id="term-spans"></span>spans | Stretches of a panel's measure, each a box with a name, as reigns are set under a history. | `pyntpot.charts.Spans` |
| <span id="term-tallies"></span>tallies | Counts as piles of small bars, each pile off its own place, as deaths are off a street. | `pyntpot.charts.Tallies` |
| <span id="term-coil"></span>coil | Amounts as lengths of ribbon wound from the outside in, one ribbon or several side by side. | `pyntpot.charts.Coil` |
| <span id="term-flow-band"></span>flow band | A way across a panel, as wide as the amount that goes along it. | `pyntpot.charts.FlowBand` |

## Atlas

| Term | Meaning | In the code |
| --- | --- | --- |
| <span id="term-atlas"></span>atlas | The part of the package that paints countries, continents and the whole Earth; a `map` is the picture of one track. | `pyntpot.atlas` |
| <span id="term-map-panel"></span>map panel | A panel whose two values are a longitude and a latitude: a box, and how the Earth is laid flat in it. | `pyntpot.atlas.MapPanel` |
| <span id="term-globe-projection"></span>globe projection | A way to lay the round Earth flat. `pyntpot.maps.Projection` is another thing: one track's degrees as metres. | `pyntpot.atlas.GlobeProjection` |
| <span id="term-region"></span>region | An area with a name and often a code: a country, a part of one, or a county from a file. | `pyntpot.atlas.Region` |
| <span id="term-coast"></span>coast | Where land meets water on an atlas's map. | `pyntpot.atlas.Land` |
| <span id="term-border"></span>border | Where two regions meet on an atlas's map. A disputed one is drawn broken. | `pyntpot.atlas.Land` |
| <span id="term-rim"></span>rim | The edge of an atlas's map itself: its box, a globe's circle or the oval of the world. | `pyntpot.atlas.MapPanel` |
| <span id="term-graticule"></span>graticule | A map's meridians and parallels. | `pyntpot.atlas.Graticule` |
| <span id="term-degree-frame"></span>degree frame | A border of dark and light bars round an atlas's map, a bar to so many degrees, with the figures outside it. | `pyntpot.atlas.DegreeFrame` |
| <span id="term-edging"></span>edging | A country's colour laid in a band along the inside of its coast and its borders, and fading inland. | `pyntpot.atlas.Land` |
| <span id="term-city"></span>city | A town of any size that an atlas's map marks with a dot and a name. A `place` is a settlement that a caller names for a route map. | `pyntpot.atlas.City` |

## Maps

| Term | Meaning | In the code |
| --- | --- | --- |
| <span id="term-track"></span>track | The recorded GPS path being mapped: its points, and optionally their heights and times. | `pyntpot.maps.Track` |
| <span id="term-route"></span>route | The painted line of the track on the map; not the track itself. |  |
| <span id="term-map"></span>map | The picture of one track: the paper, washes, pen and lettering laid on its card, as `compose` returns it and `pyntpot map` writes it. The maps side's word: no name `ink` or `letters` exports uses it. | `pyntpot.maps.compose` |
| <span id="term-card"></span>card | The coordinate frame of one map: a box in card metres and the display and render pixel grids it maps to; converts between them. A canvas is the raster a plate is painted on; a card is the frame that says where things go on it. Not the picture: that is the map. | `pyntpot.maps.Card` |
| <span id="term-display-pixels"></span>display pixels | The card's display grid, origin top left, y down, that `Card.xy` maps card metres to; marks, settings and type sizes are in it. | `pyntpot.maps.Card` |
| <span id="term-render-pixels"></span>render pixels | The finer grid a plate is painted on: display pixels times `Card.render_scale`; brushes and canvases are in it. A sheet's `w` and `h` count them. | `pyntpot.maps.Card` |
| <span id="term-plate"></span>plate | [One painted raster layer](https://findlaywebb.github.io/pyntpot/explanation/the-painters-order/#composition): paper, wash, pen, labels; the painter writes each to disk. |  |
| <span id="term-plates"></span>plates | The set of plates plus its manifest, `plates.json`, for one render. | `pyntpot.maps.Plates` |
| <span id="term-manifest"></span>manifest | The plates' sidecar record (`plates.json`): the base hash, the files written and the measurements later stages read. | `pyntpot.maps.Manifest` |
| <span id="term-basemap"></span>basemap | The fetched and projected layers for a bounding box; it carries the cache key it was built under. | `pyntpot.maps.Basemap`, `pyntpot.maps.fetch` |
| <span id="term-ribbon"></span>ribbon | [The trimmed extent of the painted ground](https://findlaywebb.github.io/pyntpot/reference/style-fields/#ribbon) round the track: the washes stop at its edge and the paper shows beyond it; its radius grows with the root of the track's box. | `pyntpot.maps.Style`, `pyntpot.maps.RibbonStyle` |
| <span id="term-cover-class"></span>cover class | [The kind of a land cover area](https://findlaywebb.github.io/pyntpot/reference/style-fields/#cover), such as wood, meadow or water, by which the style picks its pigment and wash. | `pyntpot.maps.Style`, `pyntpot.maps.CoverStyle` |
| <span id="term-cover-patch"></span>cover patch | One four-connected piece of a single cover class on the painter's label raster; a theme's `min_patch_px` folds the small ones into their largest neighbour. | `pyntpot.maps.painter.patches.patches` |
| <span id="term-water-line"></span>water-line | One of [the fading lines](https://findlaywebb.github.io/pyntpot/how-to/draw-water-lines-and-bridges/#line-the-shores) that follow a lake's or the sea's shore out into the water, each fainter and thinner than the last; a theme's `water_lines` says how many, on a chart `Shapes(lined=8)` does, and on an atlas's map `Sea(lined=6)` and `Lakes(lined=4)` do. Not a watercourse, which is a river or a stream. | `pyntpot.maps.BasemapStyle`, `pyntpot.charts.Shapes`, `pyntpot.atlas.Sea` |
| <span id="term-dark-grid"></span>dark grid | The painter's coarse grid of how dark the painted map is, cell by cell, which label placement reads to keep names on light ground. | `pyntpot.maps.DarkGrid` |
| <span id="term-elevation-grid"></span>elevation grid | An n by n lattice of elevations over a bounding box, as an elevation provider returns it and the fetch cache stores it. | `pyntpot.maps.ElevationGrid` |
| <span id="term-lettering"></span>lettering | Placed labels and spans plus their painted plate. | `pyntpot.maps.Lettering`, `pyntpot.maps.letter`, `pyntpot.maps.LetteringStyle` |
| <span id="term-label"></span>label | One name on the map as the lettering places it: its text, its anchor, its kind and the box it takes. | `pyntpot.maps.Label` |
| <span id="term-annotations"></span>annotations | Caller-supplied landmarks, roads, places, span requests and journal notes. | `pyntpot.maps.Annotations` |
| <span id="term-landmark"></span>landmark | A named thing a map letters beside the route, such as a fell, a bridge or a bakery: one the caller names, at its own coordinates or looked up among the basemap's candidates, or one the lettering ranks and picks itself. | `pyntpot.maps.Annotations`, `pyntpot.maps.Landmark` |
| <span id="term-place"></span>place | A settlement the caller names for the lettering always to letter. | `pyntpot.maps.Annotations` |
| <span id="term-point-of-interest"></span>point of interest | A point the caller marks on the map at its own coordinates: a mapping with a `name`, a `lat` and a `lng`, and optionally a `kind`, `symbol`, `always_label` and `note`, drawn as a pin or a house with its name. `fetch` and `vector_layers` take them as `points_of_interest`. Not a place, which is a settlement named for the lettering. | `pyntpot.maps.fetch`, `pyntpot.maps.Basemap` |
| <span id="term-journal-note"></span>journal note | A sentence of the caller's own, at most 60 characters, pinned to a lat/lng on the card: lettered as a flat block with a leader, seated before any other name and never moved or dropped after it; at most 6 a map. | `pyntpot.maps.JournalNote` |
| <span id="term-span"></span>span | The placed stretch of the route with a name and an intent: resolved to a pair of track indices and drawn beside the route. | `pyntpot.maps.Span` |
| <span id="term-span-request"></span>span request | A caller's ask to mark a stretch of the route, each end stated once by point index, kilometre or seconds from the start; lettering resolves it into a span. | `pyntpot.maps.SpanRequest` |
| <span id="term-candidate"></span>candidate | One ranked annotation option for a track: a named road, a climb, a settlement or a landmark, with its rank within its kind, where it is, and the row the export writes. | `pyntpot.maps.candidates.candidate.Candidate` |
| <span id="term-candidate-export"></span>candidate export | What a track passes, for a caller to choose names from: the route's totals and the settlements it passed, in order, each climb grounded in that route, and every landmark candidate beside it, as one JSON-ready dictionary read from the fetch cache under the track's key. | `pyntpot.maps.candidate_export` |
| <span id="term-vector-layers"></span>vector layers | The basemap's layers as SVG path data in card metres, read from the fetch cache under the track's key, with the landmarks chosen for the box and the caller's points of interest (the style's picks replacing the chosen landmarks), for a caller that draws its own map instead of painting one. Not the painter's layers. | `pyntpot.maps.VectorLayers`, `pyntpot.maps.vector_layers` |
| <span id="term-style"></span>style | Every style group a map is painted, lettered and composed with, as one value. | `pyntpot.maps.Style` |
| <span id="term-style-group"></span>style group | One layer's share of the style, a frozen dataclass of the fields its readers read: `PaperStyle`, `NibStyle`, `BasemapStyle` and the rest. Each is a frozen, keyword-only dataclass named `<Group>Style`. | `pyntpot.maps.Style` |
| <span id="term-theme"></span>theme | A YAML file that names a base theme with `extends` and gives only the style fields it changes; a theme name such as `sepia` chooses a packaged one. The default theme is the model's defaults with nothing overridden. | `pyntpot.maps.Style.named`, `pyntpot.maps.Style.from_yaml`, `pyntpot.maps.Style.from_theme` |
| <span id="term-base-theme"></span>base theme | The theme an override theme's `extends` names; its values hold wherever the override is silent. `default` when `extends` is absent. | `pyntpot.maps.Style.from_theme` |
| <span id="term-colour-alias"></span>colour alias | A theme's or a palette's own name for a pigment: a named pigment, or the anonymous pigment of a hex, its transparency with it. It names no other alias and no built-in pigment, and a colour field that names it takes that pigment's colour when the theme loads. |  |
| <span id="term-palette"></span>palette | A named, shareable set of colour aliases that a theme chooses with `palette`, by name like a theme; it imports from and exports to a GIMP `.gpl` file. | `pyntpot.maps.Palette` |
| <span id="term-digest"></span>digest | A hash of some of the style's groups: `base_digest` keys the base plates, `lettering_digest` the lettering and `digest` the whole style, so a change repaints only what its digest covers. | `pyntpot.maps.Style` |
| <span id="term-route-ink"></span>route ink | How the route is drawn on the map: its `drawn_as` (`pen` or `solid`), its width in display pixels, its colour, its blend and its opacity; the width also sets how near two passes of a retraced route have to come to be drawn as one stroke. The style field `Style.route_ink`, a theme's `route_ink` table; a caller feeds its colour and width through `Style.with_route_ink`, and a fed colour also sets the ink of the "start" and "finish" markers (`nib.label_route_ink`). | `pyntpot.maps.Style`, `pyntpot.maps.RouteInkStyle` |
| <span id="term-credit"></span>credit | One data source's attribution: the full text, a link, and the short line drawn on the map. A chart has one line of it, at its foot. | `pyntpot.maps.Credit` |
| <span id="term-fetch-cache"></span>fetch cache | The directory a fetch keeps its provider payloads in, keyed on the track's box, the margin and the providers' ids, which also holds each key's plates and lettering. | `pyntpot.maps.Cache` |
| <span id="term-fetch-margins"></span>fetch margins | How far beyond a track's extent the features and elevation, and the land cover, are fetched; each 0 to 20 000 m, the land cover at least the features. `Cache.margins` holds them. | `pyntpot.maps.FetchMargins` |
| <span id="term-provider"></span>provider | A source of map data behind the `Features` or `Elevation` protocol; the shipped ones are `OverpassFeatures` and `OpenTopoData`. | `pyntpot.maps.OverpassFeatures`, `pyntpot.maps.OpenTopoData`, `pyntpot.maps.Features`, `pyntpot.maps.Elevation` |
| <span id="term-features-payload"></span>features payload | What a features provider returns for a box: its nodes, ways and relations in order, each with OpenStreetMap tags. The fetch cache keeps it as its own JSON, which is the part of an Overpass reply the basemap reads. | `pyntpot.maps.FeaturePayload`, `pyntpot.maps.FeatureNode`, `pyntpot.maps.FeatureWay`, `pyntpot.maps.FeatureRelation`, `pyntpot.maps.FeatureMember` |

## Reading the docs

| Term | Meaning | In the code |
| --- | --- | --- |
| <span id="term-rung"></span>rung | One step of the watercolour tutorial: a script in `examples/` and the section that teaches it. There are seven, from stretching the paper to composing the painting. |  |
| <span id="term-reference"></span>reference | One entry of docs/explanation/references.md: a technique, its key, its canonical source and design input, and where the code implements it. |  |
