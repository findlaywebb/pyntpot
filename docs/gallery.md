# The pictures in these docs

<p class="on-github" data-search-exclude>Reading this on GitHub? The same page is on <a href="https://findlaywebb.github.io/pyntpot/gallery/">the documentation site</a>, with search and a menu.</p>

Every picture in these docs is painted by pyntpot from a script in `examples/`, and each is pinned to that script, so a picture here is the one the script paints. Each picture is shown under the page it illustrates; the caption names its script. The finished pictures are in the [gallery](pictures/index.md).

## Tutorials

### [Stretch the paper](tutorials/paint-a-watercolour/stretch-the-paper.md)

![A piece of cream paper with a soft grain, a narrow brown edge that wanders a little, and a few small rust specks of foxing](images/tutorials/paper.webp)

*Painted by `examples/paper.py` (seed 11).*

![Six pieces of paper in two rows of three. The top row has a grey shadow round its edge and the bottom row a narrow warm brown edge. The grain grows stronger from the left column to the right.](images/tutorials/grid-paper.webp)

*Painted by `examples/tutorial_grids.py` (figure paper). The labels read 0.04, 0.085 and 0.16 across, and classic and warm down.*

### [Lay a wash](tutorials/paint-a-watercolour/lay-a-wash.md)

![A soft blue disc on cream paper, its edge a little darker than its middle and its body lightly granular](images/tutorials/wash.webp)

*Painted by `examples/wash.py` (seed 11).*

![Six pale blue discs in two rows of three, each on its own piece of paper. The discs deepen from the left column to the right. The two rows differ in the wobble of the edge and in the pattern of the mottle.](images/tutorials/grid-wash.webp)

*Painted by `examples/tutorial_grids.py` (figure wash). The labels read 0.3, 0.6 and 0.9 across, and seed 11 and seed 23 down.*

### [Pull a brush](tutorials/paint-a-watercolour/pull-a-brush.md)

![Two strokes on cream paper: a steady, wet blue stroke above a drier olive stroke that breaks into flecks towards its end](images/tutorials/brush-stroke.webp)

*Painted by `examples/brush_stroke.py` (seed 11).*

![Twelve strokes in three rows of four, each a wave across its cell. The columns are a wet blue brush, a grainy brown one, a dry olive one and a scratchy dark one. The rows get wider from the top to the bottom, and the dry brushes break up more as they widen.](images/tutorials/grid-brush.webp)

*Painted by `examples/tutorial_grids.py` (figure brush). The labels read RIV1-a, MAJ3-b, TRK4-d and MAJ7-e across, and 3 px, 6 px and 12 px down.*

### [Mix two pigments](tutorials/paint-a-watercolour/mix-two-pigments.md)

![Two panels, each with a blue disc overlapping a yellow-ochre one; the overlap is a different green in the two panels](images/tutorials/pigments.webp)

*Painted by `examples/pigments.py` (seed 11).*

![Eight pairs of overlapping discs in two rows of four. The pairs are blue over ochre, which makes green; rose over blue, which makes violet; ochre over rose, which makes orange; and sienna over blue, which makes a dark grey-brown. The top row is multiplied and the bottom row glazed, so the overlaps in the bottom row are cleaner.](images/tutorials/grid-pigments.webp)

*Painted by `examples/tutorial_grids.py` (figure pigments). The labels read 1 to 4 across, and multiply and glazed down.*

### [Take up the pen](tutorials/paint-a-watercolour/take-up-the-pen.md)

![A dark ink spiral of three turns drawn with a pen nib on cream paper, its line slightly uneven where the ink meets the grain](images/tutorials/nib-line.webp)

*Painted by `examples/nib_line.py` (seed 11).*

![The name Ambleside written six times in two rows of three. The columns turn the nib through three angles; the rows thin the line along the nib by about half and by most. In the top row the strokes keep most of their weight; in the bottom row the strokes along the nib fall away to hairlines, most plainly in the upright stems of the right-hand cell, where the nib is turned to 90 degrees.](images/tutorials/grid-nib.webp)

*Painted by `examples/tutorial_grids.py` (figure nib). The name is Ambleside. The labels read -38, 0 and 90 across, and 0.5 and 0.85 down.*

### [Letter a name](tutorials/paint-a-watercolour/letter-a-name.md)

![The name Ambleside written by hand in dark ink along a gentle wave, its letters each a little different in size and slant](images/tutorials/lettering.webp)

*Painted by `examples/lettering.py` (seed 7).*

![The name Keswick written nine times in three rows of three. Every copy is the same word and no two are alike: the letters lean differently, sit at different heights and differ in size.](images/tutorials/grid-lettering.webp)

*Painted by `examples/tutorial_grids.py` (figure lettering). The name is Keswick; the nine copies are nine hand seeds.*

### [Compose the painting](tutorials/paint-a-watercolour/compose-the-painting.md)

![A pale blue wash disc on cream paper with the name Keswick written by hand across its middle, and a wet burnt sienna brush stroke curving under the name and across the disc's foot](images/tutorials/composition.webp)

*Painted by `examples/composition.py` (seed 7).*

![Six small copies of the painting in two rows of three, a blue disc with the name Keswick centred on it and a wave of blue brushwork under the name. The three columns differ only in the hand's seed, so the name is written three ways. In the top row the name sits straight on the paint; in the bottom row a pale patch of paper shows through the paint behind the letters.](images/tutorials/grid-composition.webp)

*Painted by `examples/tutorial_grids.py` (figure composition). The name is Keswick. The labels read seed 1, seed 2 and seed 3 across, and off and on down.*

### [First map](tutorials/first-map.md)

![A hand-painted map of Ambleside and Rydal Water: a ribbon of green and ochre washes round a pink route that loops from Ambleside up Loughrigg Fell and back along Rydal Water, with blue strokes for the rivers Rothay and Brathay, rust-coloured roads and the names written by hand](images/tutorials/route-map.webp)

*Painted by `examples/route_map.py`.*

## Painting with Python

### [Curves: a rose and a spirograph in brush, a Lissajous figure in pen](tutorials/painting-with-python/curves.md)

![A five-petalled rose curve painted with a brush: each petal is washed in rose pink, deeper toward the centre, and outlined in one maroon stroke that swells and thins, on cream paper with a wide margin](images/curves/rose.webp)

*Painted by `examples/curves.py` (seed 5, figure rose).*

![A Lissajous figure in ink, three swings across to two down, crossing itself in a knot, with its enclosed loops washed pale blue](images/curves/lissajous.webp)

*Painted by `examples/curves.py` (seed 5, figure lissajous).*

![A spirograph painted with a brush: a pale blue wash fills its loops, and one long line runs round them, deep blue at the start, shading through blue to green and thinner towards its end; the washes deepen where the loops cross](images/curves/spirograph.webp)

*Painted by `examples/curves.py` (seed 5, figure spirograph).*

![A five-petalled rose drawn in one even dark pen line on cream paper. The petals are bare outlines and all meet at the centre.](images/painting-with-python/opening-curves.webp)

*Painted by `examples/opening_curves.py`.*

### [Symmetry: one motif, repeated by mirror and rotation](tutorials/painting-with-python/symmetry.md)

![A twelve-petalled blue rosette with green diamonds and tan discs, drawn in ink inside a ring, like stained glass in watercolour](images/curves/kaleidoscope.webp)

*Painted by `examples/kaleidoscope.py` (seed 9).*

![Six pale blue petals washed on cream paper, turned evenly round an empty centre like the points of a star.](images/painting-with-python/opening-symmetry.webp)

*Painted by `examples/opening_symmetry.py`.*

![One figure in three cells, each inside the same inked ring. First the motif alone, to the right of the centre: a blue petal, a pale green leaf, a green diamond, a tan disc and a spoke. Then the motif with its reflection above the spoke. Then the pair turned six times round, which makes the whole rosette.](images/curves/kaleidoscope-moves.webp)

*Painted by `examples/kaleidoscope.py` (figure moves). The names are the motif, mirrored and turned six times.*

### [Fractals: a fern, a family of ferns and a tree](tutorials/painting-with-python/fractals.md)

![A fern with a thin stem and curling fronds, washed in two greens on cream paper. The fronds are a deeper green and the two lowest leaflets a paler one.](images/painting-with-python/fern.webp)

*Painted by `examples/fern.py` (seed 7).*

![Nine ferns in a three by three grid, each in two greens on cream paper. All nine have the same pale lowest leaflets and curling tip, and no two curl or spread alike.](images/painting-with-python/fern-family.webp)

*Painted by `examples/fern.py` (seed 7, `figure="family"`).*

![A tree with a brown trunk that forks into thinner limbs and fine dark twigs, with washes of green and yellow ochre and flecks of leaf laid over its outer limbs as foliage, and a short ochre stroke of ground at its foot.](images/painting-with-python/tree.webp)

*Painted by `examples/trees.py` (seed 4, figure tree).*

![Nine trees in a three by three grid, each with a brown trunk, fine dark twigs and a crown of green and ochre washes, with a margin of paper round every tree. All nine are one kind of tree, and no two have the same shape, lean or crown.](images/painting-with-python/tree-family.webp)

*Painted by `examples/trees.py` (seed 4, figure family).*

![A fern in one soft green wash on cream paper, curling to the right at the tip. Its lower leaflets thin out to bare paper and it has no stem.](images/painting-with-python/opening-fractals.webp)

*Painted by `examples/opening_fractals.py`.*

![A fern on cream paper with each part in a colour of its own, named beside it: a short brown stem at the foot, a blue left leaflet, a rose-pink right leaflet, and everything above them, the frond, in green.](images/painting-with-python/fern-maps.webp)

*Painted by `examples/fern.py`, seed 7, `figure="maps"`. Each point takes the colour of the map that made it.*

### [Pictures: layered hill washes and a lettered Derwentwater](tutorials/painting-with-python/pictures.md)

![Five washes of hill in blue-grey, grey-brown and green recede above a streaked blue lake that mirrors them; a small wooded island sits on the water and "Derwentwater" is written below.](images/painting-with-python/derwentwater.webp)

*Painted by `examples/derwentwater.py` (seed 21).*

![Three bands of hill on cream paper, blue-grey, grey and brown, each lower and with more crests than the one behind it, with "Derwentwater" written beneath.](images/painting-with-python/opening-pictures.webp)

*Painted by `examples/opening_pictures.py`.*

![One view four times. First three fells under a pale sky, blue-grey behind and brown in front. Then a green bank at the left and a rust one at the right. Then a streaked blue lake below them. Then dark green trees along the shore, a wooded island and the name Derwentwater.](images/painting-with-python/derwentwater-stages.webp)

*Painted by `examples/derwentwater.py`, seed 21, `figure="stages"`. The names are three fells, two banks, the lake, and trees and the name.*

### [Vector drawing: a small drawing, its filled shapes washed and its strokes inked](tutorials/painting-with-python/vector-drawing.md)

![A pale ochre sun, a blue-grey far fell and a green main fell with a pen skyline stand above two green banks; a tarn sits on the fell's shoulder, a pen-ruled dry-stone wall crosses the left bank, and a track and a beck run down beside two dark green trees and a pair of birds.](images/painting-with-python/svg-drawing.webp)

*Painted by `examples/svg_drawing.py` (seed 5).*

![The drawing in flat colour on white: a pale ochre sun, a blue-grey fell behind a green fell, a pale blue tarn, two green banks, a wall of small stones, a brown track, a blue beck, two round trees and two birds, all with hard clean edges.](images/painting-with-python/svg-flat.webp)

*Painted by `examples/svg_drawing.py` (seed 5, figure flat).*

![The same drawing as washes on warm paper: the sun, the far fell, the main fell, the banks and the tarn are soft-edged washes of pigment, with two round trees in darker green. There are no lines.](images/painting-with-python/svg-washes.webp)

*Painted by `examples/svg_drawing.py` (seed 5, figure washes).*

![The same drawing as pen lines alone on warm paper: a dark skyline along the top of the main fell, a wall of small stones, a mottled orange-brown track, a blue beck, two short tree trunks and two birds. There are no washes.](images/painting-with-python/svg-ink.webp)

*Painted by `examples/svg_drawing.py` (seed 5, figure ink).*

![Two joined green peaks washed on cream paper, with one dark pen line running level below their foot.](images/painting-with-python/opening-vector-drawing.webp)

*Painted by `examples/opening_vector_drawing.py`.*

### [Cased strokes: case, light and shadow one stroke, and a pen casing](tutorials/painting-with-python/cased-strokes.md)

![One brown stroke over a wash of pale farmland and dark wood, painted six times in a grid of three across and two down: the plain stroke, then with a thin ring of paper round it, then with a soft pale margin, then with a grey shadow to its south-east, then with a reserve of bare paper round it, and last with that reserve pooled, a faint darker edge just outside it.](images/painting-with-python/cased-stroke.webp)

*Painted by `examples/cased_stroke.py`. The names are plain, cased, glow, shadow, reserved and reserved, pooled.*

![A thin ink line over a grey tint in two rows of five. The first column is the bare line; the others leave a strip of bare paper round the line, edged by two ink lines, the strip widening from left to right and the edge lines thicker in the bottom row.](images/painting-with-python/pen-casing-sweep.webp)

*Painted by `examples/line_effect_grids.py` (figure pen-casing). The labels read 1, 2, 3 and 4 across, and 0.75 and 1.5 down.*

![A brown brush stroke waving across a green wash, with a narrow pale ring of bare paper all round it.](images/painting-with-python/opening-cased-strokes.webp)

*Painted by `examples/opening_cased_strokes.py`.*

## How-to guides

### [Write a theme](how-to/write-a-theme.md)

![One route map of Ambleside six times, two across and three down: in the default theme, in near-black pen and ink, in sepia browns, in bold greens and oranges with a cased magenta route, in winter blues with a scarlet route, and in my-theme.yaml, which is the sepia map with a maroon route and greener woods.](images/how-to/theme-themes.webp)

*Painted by `examples/how_to_theme.py` (figure themes). The first five are the packaged themes; the last is the theme you write below.*

![Two maps of Ambleside side by side. The left is all sepia browns with a rust route. The right is the same map with a maroon route and green woods.](images/how-to/theme-first.webp)

*Painted by `examples/how_to_theme.py` (figure first). Two fields changed, and everything else is still sepia.*

![Two close windows on the woods above Grasmere. On the left the green of the wood is mottled, lighter and darker over the slopes. On the right it is a flatter, more even green that covers what is under it.](images/how-to/theme-transparency.webp)

*Painted by `examples/how_to_theme.py` (figure transparency). The right-hand map gives the same green a transparency of 0.9: a higher number covers more.*

![Two maps of Ambleside side by side. The left is sepia with a rust route and brown lakes. On the right the lakes are blue-green and the route is slate grey.](images/how-to/theme-colours.webp)

*Painted by `examples/how_to_theme.py` (figure colours). The lakes take `loch` and the route takes `slate`.*

![Ten small maps of one bend in the Ambleside route, on pale paper, the route in a different colour in each: blue, sky, green, brown, orange, ochre, red, maroon, navy and grey.](images/how-to/theme-palette.webp)

*Painted by `examples/how_to_theme.py` (figure palette). Each route is painted in one word of `plain`, over `pen-and-ink`.*

![Three small maps of one bend in the Ambleside route on sepia paper. The route is a bright blue, then a slightly deeper blue, then slate grey.](images/how-to/theme-pigments.webp)

*Painted by `examples/how_to_theme.py` (figure pigments). `loch_blue` is cerulean made a little deeper. The theme uses it for the route; the outer two show cerulean and `slate` in its place.*

![Three maps of Ambleside in sepia. The route is bright blue in the first two and dark indigo in the third.](images/how-to/theme-extends.webp)

*Painted by `examples/how_to_theme.py` (figure extends). The child changes what `sky` means, and only the third theme uses it again.*

![Two close windows on the Ambleside route where it crosses a river and meets the main road. On the right a soft pale margin runs along the route, clearest where it crosses the dark river.](images/how-to/theme-effects.webp)

*Painted by `examples/how_to_theme.py` (figure effects). The route has the `halo` preset and the lanes the softer glow of `soft`.*

![Two close windows on the main road into Ambleside. On the right a thin line of bare paper runs down both sides of the road and parts it from the washes, the river and the route beside it.](images/how-to/theme-reserve.webp)

*Painted by `examples/how_to_theme.py` (figure reserve). The paper is laid back 2 pixels wide.*

![Two close windows on a lane meeting the main road by a river, both cased in pale paper. On the left the main road ends in a round orange knob on top of the lane. On the right the lane runs into the road with nothing between them.](images/how-to/theme-unions.webp)

*Painted by `examples/how_to_theme.py` (figure unions). The left-hand map has the same two casings and no `casing_unions`.*

![Two maps of the middle of Oxford in bold colours. On the left the orange town is broken by many green patches, the college quads and gardens. On the right most of those patches are orange.](images/how-to/theme-cover-order.webp)

*Painted by `examples/how_to_theme.py` (figure cover-order). The quads and gardens in the middle of the city turn from green to orange. The names moved because the placer read a different map.*

![One window of the Oxford map six times: the name Magdalen Tower, a thin line from it, and a different pin where the line ends on the route. The pins are a ring with a gap, a whole ring, a dot, a cross, a small flag and nothing at all.](images/how-to/theme-pins.webp)

*Painted by `examples/how_to_theme.py` (figure pins). The leader runs from the name to the tower, and only the pin at its end changes. The pins are drawn at twice their usual size.*

![The leader from Magdalen Tower four times. Top left, a large ring whose gap meets the leader. Top right, the same ring open at the top like a cup, with the leader stopping at its side. Bottom left, a flag flying to the right. Bottom right, the same flag flying to the left.](images/how-to/theme-pin-angle.webp)

*Painted by `examples/how_to_theme.py` (figure pin-angle). Top left is `pins-fixed.yaml` with `pin_turns` left on. The last is `pins.yaml` with `pin_turns` off and `pin_angle_deg` at 0.*

![A route map of Ambleside in near-black ink on pale paper, with grey roads and rivers, no colour washes and a black route.](images/map-styles/pen-and-ink.webp)

*Painted by `examples/map_styles.py` (figure pen-and-ink).*

![A route map of Oxford in ink on pale paper: grey rivers and roads, faint grey land and a black route round the colleges and Christ Church Meadow.](images/map-styles/oxford-pen-and-ink.webp)

*Painted by `examples/map_styles.py` (figure pen-and-ink).*

![A route map of Ambleside in faded browns on yellowed, foxed paper with a dark vignette and a rust-brown route.](images/map-styles/sepia.webp)

*Painted by `examples/map_styles.py` (figure sepia).*

![A route map of Oxford in faded browns on yellowed paper, with brown rivers and a rust route round the colleges and Christ Church Meadow.](images/map-styles/oxford-sepia.webp)

*Painted by `examples/map_styles.py` (figure sepia).*

![A route map of Ambleside in saturated greens, oranges and blues, with a thick magenta route.](images/map-styles/bold.webp)

*Painted by `examples/map_styles.py` (figure bold).*

![A route map of Oxford with an orange town, bright green meadows, deep blue rivers and a thick magenta route cased in cream.](images/map-styles/oxford-bold.webp)

*Painted by `examples/map_styles.py` (figure bold).*

![A route map of Ambleside in cool greys and blues on pale blue-white paper, with a scarlet route.](images/map-styles/winter.webp)

*Painted by `examples/map_styles.py` (figure winter).*

![A route map of Oxford in cool greys and blues on pale blue-white paper, with a scarlet route.](images/map-styles/oxford-winter.webp)

*Painted by `examples/map_styles.py` (figure winter).*

![Four close windows of the Ambleside card on the slope of Loughrigg Fell, the hillside shaded more heavily from left to right as the relief strength rises.](images/how-to/relief-strength.webp)

*Painted by `examples/relief_grid.py` (the Ambleside fixture, the default style). The labels read 0, 2, 4 and 8 across.*

### [Map from the command line](how-to/map-from-the-command-line.md)

![The Oxford route map: a pink route over washes of green and stone, with the rivers, roads and names lettered by hand.](images/how-to/command-line.webp)

*Painted by `examples/route_map.py`, which makes the same map as the command.*

### [Paint a word, a drawing or a sheet of colours from the command line](how-to/paint-from-the-command-line.md)

![Rydal Water written four times on its own piece of paper: in dark ink with no options, in violet with --ink, in dark ink with slightly different letters with --seed 3, and smaller on a smaller paper with --type-size 60.](images/how-to/command-line-words.webp)

*Painted by `examples/lettering_comparisons.py` (figure words), with the function the command calls. All four are shown at one scale.*

![The brush sheet: fourteen rows named RIV1-a to TRK1-f and eight numbered columns, with one short wave stroked in each cell. The rows differ in ink, blue, orange, brown, grey, green or black. The columns differ in touch, from wet and full to dry and broken.](images/how-to/brush-ids.webp)

*Painted by `examples/brush_sheet.py` (figure sheet), which is the picture `pyntpot sheet brushes` writes.*

### [Change the route ink](how-to/change-the-route-ink.md)

![The east of the Ambleside map twice. On the left the route and the word start are the default pink. On the right they are deep violet, and the route is a little heavier. Everything else is the same.](images/how-to/route-ink.webp)

*Painted by `examples/how_to_route_ink.py` (figure pair). Both cells are composed over the same plates.*

![Six small copies of the Ambleside map, each cropped to the loop, in two rows of three. The columns are the route in maroon, in indigo and in burnt sienna and are lettered so; the rows are a wet pen line and a dry pen line that thins and breaks, lettered wet pen and dry pen.](images/how-to/route-ink-grid.webp)

*Painted by `examples/how_to_route_ink.py` (figure grid, theme `examples/themes/ambleside.yaml`). The rows are a wet pen (brush `MAJ1-e`) and a dry pen (brush `MAJ3-e`). The columns are the maroon `#7b2335`, indigo and burnt sienna, the last two from `PAINTERS_PIGMENTS`. The route is drawn in the normal blend, so it keeps its colour over water.*

### [Case, light or shadow a line](how-to/case-light-or-shadow-a-line.md)

![The Ambleside map with its main road cased in the paper's colour and its maroon route lifted off the page by a soft shadow.](images/how-to/line-effects.webp)

*Painted by `examples/how_to_line_effects.py` (figure map, theme `examples/themes/ambleside-cased.yaml`).*

![One brown road crossing farmland and wood, cased in the paper's colour in the top row and in Payne's grey in the bottom row, the casing widening from nothing at the left to five pixels at the right.](images/how-to/casing-sweep.webp)

*Painted by `examples/line_effect_grids.py` (figure casing). The labels read 0, 1, 2, 3 and 5 across, and paper and paynes_grey down.*

![One brown road crossing farmland and wood, with the paper laid back round it in a ring widening from nothing at the left to five pixels at the right, and a faint pool just outside the ring in the bottom row.](images/how-to/reserve-sweep.webp)

*Painted by `examples/line_effect_grids.py` (figure reserve). The labels read 0, 1, 2, 3 and 5 across, and pool 0 and pool 0.3 down.*

![One blue river over dark green wood in three rows of five. The first column has no glow; the others lift the wood toward the paper in a ring that widens from left to right and softens from the top row to the bottom.](images/how-to/glow-sweep.webp)

*Painted by `examples/line_effect_grids.py` (figure glow). The labels read none, 0, 2, 4 and 6 across, and 0, 3 and 6 down.*

![One crimson line over pale farmland in two rows of five. The first column has no shadow; the others add a grey shadow to the south-east of the line that moves further away from left to right and is softer in the bottom row.](images/how-to/shadow-sweep.webp)

*Painted by `examples/line_effect_grids.py` (figure shadow). The labels read 0, 1.5, 3 and 5 across, and 1 and 3 down.*

![One close window on the Ambleside loop four times, two across and two down, where the route crosses a river beside a road: the route plain, then with a ring of paper round it, then with a soft pale margin, then with a soft shadow to its south-east.](images/how-to/line-effects-presets.webp)

*Painted by `examples/how_to_line_effects.py` (figure presets). The names are none, cased, halo and lifted; each cell is the same close window on the loop.*

### [Draw water-lines and bridges](how-to/draw-water-lines-and-bridges.md)

![The same stretch of Grasmere and Rydal Water twice. Above, the lakes are plain blue washes. Below, dark lines follow each shore and the island a little way out into the water.](images/how-to/water-lines.webp)

*Painted by `examples/how_to_water.py` (figure lines, theme `examples/themes/ambleside.yaml`). The cells are named no water-lines and four water-lines.*

![The west side of Oxford twice. Above, the river runs over the roads that cross it. Below, the water stops short of each bridge and a short pen line marks each of its edges.](images/how-to/water-bridges.webp)

*Painted by `examples/how_to_water.py` (figure bridges, theme `examples/themes/oxford.yaml`). The cells are named no bridges and bridges.*

![Rydal Water twice. Above, one or two dark lines follow the shore, wide apart. Below, up to four finer lines follow it close together and evenly spaced.](images/how-to/water-lines-close.webp)

*Painted by `examples/how_to_water.py` (figure close-lines, theme `examples/themes/ambleside.yaml`). Above is `water_lines: 4` alone. The lake is too narrow for four lines at that spacing, so it gets two.*

### [Change the card's size or resolution](how-to/change-the-card-size.md)

![The east of the Ambleside map three times at one width, painted at display_px 450, 900 and 1350. At 450 the route and rivers are thick and the names are large and crowd each other. At 900 and 1350 the lines are finer and the names smaller each time, with more of the woods to be seen between them.](images/how-to/card-sizes.webp)

*Painted by `examples/map_comparisons.py` (figure card-sizes). Each card is brought to one width here, and `supersample` is 1 in all three. Names take new seats as the room round them grows.*

### [Add relief or turn it off](how-to/add-or-remove-relief.md)

![Loughrigg Fell four times without its route. At strength 0 the brown wash is flat and pale. At 1 it is very slightly darker. At 2 and at 4 it grows darker still, and at 4 the slopes stand apart from the paler ground between them.](images/how-to/relief-fell.webp)

*Painted by `examples/map_comparisons.py` (figure relief). The default is 1, and it is faint: compare 0 with 4 to see what the shading does. The route and the names are left out.*

![The country round the Ambleside loop as brown contour lines with the route in crimson, twice. On the left a few widely spaced lines. On the right many close lines, some of them heavier, that pack together on the steep ground.](images/how-to/contours.webp)

*Painted by `examples/map_comparisons.py` (figure contours). The script draws these lines itself from `layers.contours`, with the `major` ones heavier. A painted map never shows them.*

### [Use another font for the lettering](how-to/use-another-font.md)

![The name Rydal Water traced two ways, large and then small. By centreline each letter is one written line. By outline each large letter is a hollow shape with a line round it, and the small ones close up into heavy black letters.](images/how-to/font-traces.webp)

*Painted by `examples/lettering_comparisons.py` (figure traces). Both are Patrick Hand, the hand's own face, because the package carries no other. Your font is traced the same two ways.*

### [Get another variation through the seeds](how-to/get-another-variation.md)

![The same stretch of the Ambleside map three times, with Rydal Water, Rydal and Pelter Bridge. The ragged edge of the land runs differently each time, the letters are shaped a little differently, the leader from Pelter Bridge is straight or curved, and with seed 3 Rydal sits lower, beside the river.](images/how-to/seeds.webp)

*Painted by `examples/map_comparisons.py` (figure seeds), on a card 780 pixels wide. Look at the edge of the land, the washes and the leader, and at Rydal in the last.*

### [Letter your own landmarks](how-to/letter-your-own-landmarks.md)

![The Y Fenni route map: a short maroon route winding through the town between a river and a castle, with landmarks lettered by hand on leader lines.](images/places/y-fenni.webp)

*Painted by `examples/place_card.py` with `examples/themes/y-fenni.yaml` and the landmarks of `examples/places.toml`. The landmarks are Tŷ Melin, Castell y Fenni, Angel Bakery, Bean & Bread, Rate of Rise and Shepherd's Ice Cream.*

### [Letter a settlement or choose the roads](how-to/letter-places-and-roads.md)

![The south of the Ambleside map twice. Above, the map's own names: Ambleside, St Mary's, Loughrigg Fell and, at the upper right, the road A591. Below, Clappersgate and Waterhead are lettered as well, the A593 is lettered at the lower left and the A591 is gone.](images/how-to/names-places.webp)

*Painted by `examples/how_to_names_on_the_map.py` (figure places). The lower map has the guide's annotations and the upper one has none.*

### [Choose names from the candidates](how-to/choose-names-from-the-candidates.md)

![The Ambleside loop twice. Above, the map's own landmarks: Pelter Bridge, Loughrigg Fell and St Mary's. Below, the chosen summits: Todd Crag, Loughrigg Fell and Fox How.](images/how-to/names-chosen.webp)

*Painted by `examples/how_to_names_on_the_map.py` (figure chosen). The lower map has the script's choice and the upper one has no annotations. The settlements, the river and the road are the same on both.*

### [Mark a stretch of the route](how-to/mark-a-stretch-of-the-route.md)

![The same stretch of the route beside Rydal Water four times, with a thin line beside it and the name Rydal Water along the line. The line and the name are purple for note, green for good, red for warning and gold for celebration.](images/how-to/names-intents.webp)

*Painted by `examples/how_to_names_on_the_map.py` (figure intents). Only `intent` changes from map to map.*

![Most of the Ambleside map. A thin purple line follows the crimson route up the fell, lettered Up Loughrigg Fell, and a thin green line follows it below the lake, lettered Rydal Water.](images/how-to/names-stretch.webp)

*Painted by `examples/how_to_names_on_the_map.py` (figure stretch), with the guide's two stretches. Loughrigg Fell in dark ink is one of the map's own landmarks.*

### [Pin journal notes to the map](how-to/pin-journal-notes.md)

![Most of the Ambleside map. Two notes are lettered beside the route, each joined to its point by a leader line: Lunch with a view at the western tip of the loop, and Feet in the Rothay by the river at the north, above the landmark Pelter Bridge.](images/how-to/names-notes.webp)

*Painted by `examples/how_to_names_on_the_map.py` (figure notes), with the guide's two notes. The landmarks and the settlements are the map's own.*

### [Find out why a name sits where it does, and move it](how-to/move-a-name.md)

![Part of the Y Fenni map twice. On the left, with a wrap_cost of 26, the name Rate of Rise is broken over two lines beside its point. On the right, with a wrap_cost of 60, it is on one line lower down, with a longer leader that crosses a road.](images/how-to/names-wrap.webp)

*Painted by `examples/how_to_names_on_the_map.py` (figure wrap), with the guide's price set over `examples/themes/y-fenni.yaml`. Rate of Rise is on one line now, and pays for it with a longer leader. A dearer break moves nothing on a map whose names already sit on one line.*

### [Paint your own shapes](how-to/paint-your-own-shapes.md)

![A hill-shaped fell washed in pale blue-green that fades out toward its foot, with a black pen line that swells and thins along its smooth skyline, and the name Skiddaw lettered by hand, centred beneath it on clean paper.](images/how-to/own-shapes.webp)

*Painted by `examples/how_to_own_shapes.py` (seed 5).*

![The same fell four times. At the top left a black line follows its skyline over an even blue-grey wash. At the top right the line turns from blue at the left to green at the right. At the bottom left the wash has three pale round blooms. At the bottom right it has both.](images/how-to/own-shapes-more.webp)

*Painted by `examples/how_to_own_shapes.py` (figure more), with the guide's values.*

### [Paint light on dark paper](how-to/paint-light-on-dark-paper.md)

![Six squares of paper, each with a small chalk Moon over six strokes of pastel and six washes of gouache. The papers are buff, brown and grey blue above, and dark blue, black and bright blue below. The white is faint on the buff paper and strong on the dark ones.](images/how-to/dark-paper-papers.webp)

*Painted by `examples/how_to_dark_paper.py` (figure papers). The name of each paper is lettered under it.*

![A half Moon in white chalk on dark blue paper, lit from the right. Its right edge is clean and nearly white, and its left side comes apart into grains with the paper showing between them. A thin blue haze is smeared beside it, and a few white stars are scattered round.](images/how-to/dark-paper-moon.webp)

*Painted by `examples/how_to_dark_paper.py` (figure moon), seed 9.*

### [Work a wash while it is wet](how-to/work-a-wash-while-it-is-wet.md)

![Six squares of paper with a wash in each. The first is flat and grainy. The second is green with blue and rose spreading softly into it. The third is dark red with a pale middle inside a crinkled dark line. The fourth is pale at its head and dark at its foot, where it breaks out below its edge. The fifth is blue with a pale streak lifted out. The sixth is a brown band that breaks into specks at its right.](images/how-to/wet-wash-handled.webp)

*Painted by `examples/how_to_wet_wash.py` (figure handled). What was done to each wash is lettered under it.*

![Strokes of black ink on pale paper, all with soft feathered edges. At the upper left are two dark strokes, one above the other, with a fine paler line between them. At the upper right is a broad grey stroke with darker ink spread into it in lobes. Below are seven short upright strokes, each paler and narrower in its fringe than the one before.](images/how-to/wet-wash-ink.webp)

*Painted by `examples/how_to_wet_wash.py` (figure ink), in `pine_soot` on `xuan`.*

### [Change a wash colour in your own painting](how-to/change-a-wash-colour.md)

![Three round washes on paper with their names lettered under them: a green one, sap_green; a deep pink one, #b8215e; and an ochre orange one, raw_sienna, with a small flat square of redder brick orange beside it.](images/how-to/wash-colours.webp)

*Painted by `examples/how_to_wash_colour.py` (figure named). The square is `#c4572a` itself. The nearest pigment is yellower: nearest is not the same.*

### [Letter a title on your own picture](how-to/letter-a-title-on-your-picture.md)

![Two small painted pictures of a fell over a lake, one pale and one dark, each with Rydal Water written on the lake in two inks. The default ink is plain on the pale lake and nearly lost on the dark one. The cream ink is weak on the pale lake and clear on the dark one.](images/how-to/title-inks.webp)

*Painted by `examples/lettering_comparisons.py` (figure title-inks), with the title's size, place and inks as in this guide.*

### [Letter a plate or a notebook page in a period face](how-to/letter-in-a-period-face.md)

![A small engraved plate headed Heights of the Fells about Ambleside in metres, in roman, spaced small capitals and italic. Westmorland is lettered along an arc at the left, a note in italic is wrapped at the right, and along the foot runs a scale from 0 to 1000 with the names of five fells rising from it on a slant.](images/how-to/period-plate.webp)

*Painted by `examples/period_lettering.py` (figure plate).*

![A page of a notebook. Rosa canina, L. is written large in a sloping pen hand, with a note on the dog rose below it in a plain brown hand whose ink pales and darkens again. Under that are two remarks in grey pencil.](images/how-to/period-notebook.webp)

*Painted by `examples/period_lettering.py` (figure notebook).*

![A small chart headed The deepest lakes, in feet, in capitals grained like lithographic crayon. Four flat bars, black, red, yellow and green, stand for Wastwater, Windermere, Ullswater and Coniston, each named and numbered in heavy dark capitals.](images/how-to/period-poster.webp)

*Painted by `examples/period_lettering.py` (figure poster). The depths are H. R. Mill's, sounded in 1893 and 1894.*

### [Redraw and paint a drawing](how-to/redraw-and-paint-a-drawing.md)

![A small tortoiseshell with its wings spread, in pen and watercolour on cream paper. The orange of the upper wings runs from ochre to red, with black, yellow and white patches along the front edge, small blue moons in a dark border and pale hairs near the body. The colour misses its ink outline here and there. The lower left wing is only drawn, in pencil.](images/how-to/drawing-recipe-tortoiseshell.webp)

*Painted by `examples/how_to_drawing_recipe.py` (seed 3, figure tortoiseshell), from a drawing whose left side is its right side turned over.*

![A dog rose in pen and watercolour on cream paper: one open flower of five notched pink petals, paler toward a ring of yellow stamens, a bud in green sepals, a thorned stem and two leaves of toothed leaflets, each a slightly different green. Two of the leaflets are only drawn, in pencil.](images/how-to/drawing-recipe-dog-rose.webp)

*Painted by `examples/how_to_drawing_recipe.py` (seed 3, figure dog-rose).*

### [Draw a chart by hand](how-to/draw-a-chart-by-hand.md)

![The empty chart: a heavy border with a fine line inside it, a grid, years along the foot and figures from 0 to 2000 down the right side.](images/how-to/chart-from-a-table-ruled.webp)

*Painted by `examples/how_to_chart_from_a_table.py` (seed 1786, step 1): the first step.*

![The same chart with an ochre line and a red one, each with a broad stripe of colour on its upper side and its name along it. The grid stops round the names.](images/how-to/chart-from-a-table-curves.webp)

*Painted by `examples/how_to_chart_from_a_table.py` (seed 1786, step 2): the second.*

![The same chart with a rose tint between the two lines and the grid ruled over it.](images/how-to/chart-from-a-table-coloured.webp)

*Painted by `examples/how_to_chart_from_a_table.py` (seed 1786, step 3): the third.*

![A chart in the manner of 1786, on cream paper in a heavy black border. An ochre line for imports rises, dips in 1755 and climbs steeply; a red line for exports stays low until 1733, almost meets it in 1755, then rises above 1,400 and falls away. The space between them is tinted rose and lettered as the balance against England. A fine grid, years along the foot, thousands of pounds down the right side, and a title in spaced capitals and a running hand.](images/how-to/chart-from-a-table-finished.webp)

*Painted by `examples/how_to_chart_from_a_table.py` (seed 1786): England's trade with the East Indies, 1700 to 1780, after William Playfair.*

![The same chart as if painted on a drawing board: opaque rose between the lines, streaked by the brush, square-cornered capitals, and a title between ruled pencil lines on a grey-cream board.](images/how-to/chart-from-a-table-gouache.webp)

*Painted by `examples/how_to_chart_from_a_table.py` (seed 1786, manner gouache): the same chart as if on a drawing board.*

![A chart in the manner of 1786, on cream paper in a heavy black border. Two curves cross twice, in March and in September. A broad stripe of colour runs beside each, red-brown for the day and blue for the dark. Between them the paper is ochre in summer and grey-blue at both ends of the year, the blue crossed by slanting white lines. A fine grid, months along the foot, hours down the right side, and a note with an arrow to the place where day and dark are equal.](images/how-to/hand-drawn-chart.webp)

*Painted by `examples/how_to_hand_drawn_chart.py` (seed 4): the hours of day and of dark at Ambleside through a year.*

### [Paint a map of countries](how-to/paint-a-map-of-countries.md)

![A map of Britain and Ireland in the manner of an old atlas, on cream paper. Scotland is edged in ochre, England and Northern Ireland in green, Wales in blue and Ireland in red, each colour fading inward from the coast. Fine lines run round every shore and grow paler out to sea. Some forty towns are named, the seas in a spaced italic, and a frame of black and white bars has the degrees outside it.](images/how-to/map-of-countries.webp)

*Painted by `examples/map_of_countries.py` (seed 1): Britain and Ireland.*

![A map of Europe with each country washed in one of five colours, from cream in France, Norway and Sweden to dark red in Poland, Serbia, Turkey and Russia. Ukraine is hatched, and North Africa is bare. Meridians and parallels cross the sea and the land.](images/how-to/numbers-on-a-map-shaded.webp)

*Painted by `examples/how_to_numbers_on_a_map.py` (seed 1855, step 1): the first step.*

![The same map with a figure in each country: 40 in France, 340 in Germany, 608 in Poland. That of Cyprus stands in the sea beside it. The meridians stop round each.](images/how-to/numbers-on-a-map-figures.webp)

*Painted by `examples/how_to_numbers_on_a_map.py` (seed 1855, step 2): the second.*

![The finished map, headed The Carbon in Europe's Electricity in spaced capitals. A key in the Atlantic has a box of each colour, from under 50 grams to 400 and over, and a hatched one for no figures. The credit is under the map.](images/how-to/numbers-on-a-map-finished.webp)

*Painted by `examples/how_to_numbers_on_a_map.py` (seed 1855): the carbon in Europe's electricity in 2024, from Ember's figures.*

## Reference

### [Style fields](reference/style-fields.md)

![The Ambleside map three times. The painted ground round the loop is a narrow band in the first, wider in the second and wider again in the third. The rivers, the roads and the route are the same in all three.](images/reference/style-ribbon.webp)

*Painted by `examples/style_field_maps.py` (figure ribbon). The labels read 0.5, 1 and 1.5 across. The value is `ribbon_mult`.*

![The Ambleside map twice. On the left the painted ground is green woods, buff fell and grey town. On the right it is one pale green wash.](images/reference/style-land-cover.webp)

*Painted by `examples/style_field_maps.py` (figure land-cover). The cells are `land_cover` on and off.*

![The east of the Ambleside map three times. The first two have only the main roads, in rust, and a few short brown lanes in the second. The third is thick with brown lanes and tracks round the town and over the fells.](images/reference/style-roads.webp)

*Painted by `examples/style_field_maps.py` (figure roads). The names are the values of `roads`. The maps are painted 800 pixels wide: this one draws no lanes or tracks below about 780, because of `brush.minor_roads_mppd`.*

![The Ambleside map three times. The first has a few long blue rivers. The second adds the streams the route touches. The third adds short lengths of stream all over the card.](images/reference/style-rivers.webp)

*Painted by `examples/style_field_maps.py` (figure rivers). The names are the values of `rivers`.*

### [Pigments](reference/pigments.md)

![The fifteen map pigments, one row each: farmland, meadow, orchard, scrub, heath, sand, rock, wetland, built, works, wood, pale, water, relief and rim. Each row holds three washes of the pigment, light to deep from left to right, with its transparency lettered at the right. The land covers are pale greens, tans and greys; wood and water are the deepest.](images/reference/pigment-gallery-roles.webp)

*Painted by `examples/pigment_gallery.py` (`figure="roles"`), seed 7.* The labels read 0.3, 0.6 and 0.9 across, and the pigment's key down, in the order of the page's table.

### [Pigment gallery](reference/pigment-gallery.md)

![The ten tube pigments, one row each: ultramarine, cerulean, burnt sienna, raw sienna, yellow ochre, sap green, indigo, perylene maroon, quinacridone rose and Payne's grey. Each row holds three washes, light to deep from left to right, with the transparency and the Colour Index code lettered at the right where there is one.](images/reference/pigment-gallery-painters.webp)

*Painted by `examples/pigment_gallery.py` (`figure="painters"`), seed 7.* The labels read 0.3, 0.6 and 0.9 across, and the pigment's key down.

![The six body colours, one row each: Chinese white, lead white, titanium white, Naples yellow, blue verditer and potter's pink. Each row holds four washes on a dark indigo ground, thin to thick from left to right: a veil, a half tone, a pale tone and nearly the paint's own colour, with the transparency and the Colour Index code lettered at the right.](images/reference/pigment-gallery-body.webp)

*Painted by `examples/pigment_gallery.py` (`figure="body"`), seed 7.* The labels read 0.05, 0.15, 0.4 and 0.9 across, and the pigment's key down. Each wash lies on full-strength indigo.

![The five pigments of ink painting, one row each: pine soot, oil soot, cinnabar, azurite and malachite. Each row holds three washes, light to deep from left to right.](images/reference/pigment-gallery-inks.webp)

*Painted by `examples/pigment_gallery.py` (`figure="inks"`), seed 7.* The labels read 0.3, 0.6 and 0.9 across, and the pigment's key down.

![Eighteen pairs of overlapping watercolour discs in three rows of six. Each column is one pair, named on two lines above it: cerulean with yellow ochre, cerulean with burnt sienna, ultramarine with yellow ochre, yellow ochre with indigo, yellow ochre with perylene maroon, and cerulean with quinacridone rose. The top row multiplies the two; the middle row glazes the first over the second and the bottom row the second over the first, and the overlap is plainly a different colour in each row: the pigment laid on top shows more of itself.](images/reference/pigment-gallery-glazes.webp)

*Painted by `examples/pigment_gallery.py` (`figure="glazes"`), seed 7.* Each column is one pair, and the rows read multiply, A over B and B over A down.

![The plain palette: ten swatches in two rows of five. Each is a wash with its alias lettered above and the pigment it names below: blue is ultramarine, sky cerulean, green sap green, brown burnt sienna, orange raw sienna, ochre yellow ochre, red quinacridone rose, maroon perylene maroon, navy indigo and grey Payne's grey.](images/reference/palettes.webp)

*Painted by `examples/pigment_gallery.py` (`figure="palettes"`), seed 7.* Each swatch has its alias above and the pigment it names below.

### [Brushes](reference/brushes.md)

![The brush grid: eight brush treatments in one brown ink, stroked as a wave at 3, 6 and 12 pixels wide in three rows. The wet treatments stay whole at every width, the dry ones break into flecks as they widen, and the nibs leave a blot where they touch down.](images/reference/brush-sheet.webp)

*Painted by `examples/brush_sheet.py` (seed 11, figure grid).* The labels read the treatment numbers 1 to 8 across, the widths 3 px, 6 px and 12 px down, and wet, soft, gritty, dry, nib, pen, driest and light nib under the columns.

![One brown stroke in a grid of three rows by four: a solid line at the left that breaks into speckle towards the right, and a heavier blot at the start of the stroke in the lower rows.](images/reference/brush-dryness-sweep.webp)

*Painted by `examples/setting_grids.py` (figure dryness). The labels read 0.1, 0.4, 0.7 and 0.9 across, and load 0.5, 3 and 8 down.*

### [Brush gallery](reference/brush-gallery.md)

![Eight rows of strokes in two columns. The left column, lettered RIV = STR, is a blue ink and the right, LAN, a brown one. Down the rows the treatments go from a wet, whole line through gritty and dry strokes that break into flecks, to nibs with a blot where they touch down, to a driest row that is mostly paper showing between specks. Each cell has a narrow stroke over a wide one and its id beneath.](images/reference/brush-gallery-riv-str-lan.webp)

*Painted by `examples/brush_gallery.py` (`figure="riv-str-lan"`), seed 7.* Each cell is lettered with its id; the treatments run 1 wet to 8 light nib down.

![Eight rows of strokes in five columns, lettered a to e: a terracotta, an ochre brown, a dark brown, a warm grey and a near-black ink. Each cell has a narrow stroke over a wide one with its MAJ id beneath. The treatments run from wet and whole at the top, through gritty and dry strokes that fleck, to nibs, and a driest row where the paint barely covers the paper.](images/reference/brush-gallery-maj.webp)

*Painted by `examples/brush_gallery.py` (`figure="maj"`), seed 7.* The five ink columns `a` to `e`.

![Eight rows of strokes in six columns, lettered a to f: a dark brown, a terracotta, a grey, an olive, a dusty rose and a near-black ink. Each cell has a narrow stroke over a wide one with its TRK id beneath. The treatments run from wet and whole at the top, through gritty and dry strokes that fleck, to nibs, and a driest row where the paint barely covers the paper.](images/reference/brush-gallery-trk.webp)

*Painted by `examples/brush_gallery.py` (`figure="trk"`), seed 7.* The six ink columns `a` to `f`.

### [Letters](reference/letters.md)

![The glyph sheet: every printable ASCII glyph of the hand in brown-black ink on cream paper. Sixteen cells a row hold the capitals, the small letters, the digits and the 32 symbols at 32 pixels; below them the same characters run as three lines at 14 pixels, the size a map label is read at.](images/reference/glyph-sheet.webp)

*Painted by `examples/glyph_sheet.py`, seed 11, with the default face, hand, nib and ink: each glyph alone at 32 px, then running at the 14 px of a map label. Every cell and every running line is a render of its own, seeded from its character or its line, so a change to one glyph moves only its cell and the lines that hold it.*

## Explanation

### [How the wash works](explanation/how-the-wash-works.md)

![A flat, evenly tinted blue disc with a hard, clean edge on cream paper.](images/explanation/wash-mask.webp)

*Painted by `examples/wash_stages.py` (seed 11, figure mask, size 480).*

![The same disc as a wash: the edge is soft and a little uneven, and the blue deepens and fades slowly across the disc.](images/explanation/wash-body.webp)

*Painted by `examples/wash_stages.py` (seed 11, figure body, size 480).*

![The same wash with a darker band of blue just inside the edge, so the disc looks outlined by its own pigment.](images/explanation/wash-rim.webp)

*Painted by `examples/wash_stages.py` (seed 11, figure rim, size 480).*

![A blue disc four times, from no darker band to a heavy dark ring just inside the edge, on two sheets with different seeds.](images/explanation/wash-pool-sweep.webp)

*Painted by `examples/setting_grids.py` (figure pool). The labels read 0, 0.25, 0.6 and 1.2 across, and seed 11 and seed 29 down.*

![The same wash on paper with a fine grain: the blue is broken into a pale speckle with darker flecks, and the edge band is still there.](images/explanation/wash-grain.webp)

*Painted by `examples/wash_stages.py` (seed 11, figure grain, size 480).*

![A blue disc in a grid of four columns and three rows. The discs of the top row are smooth and alike. In the rows below, the blue breaks into a fine speckle at the left, blotches in the middle and a broad cloud at the right, faint in the second row and strong in the third.](images/explanation/wash-granulation-sweep.webp)

*Painted by `examples/setting_grids.py` (figure granulation). The labels read 3, 6, 12 and 24 across, and 0, 0.26 and 0.7 down. The grain is `gran_px` in pixels and the rows are `gran`; the pool is 0.25 throughout.*

![Two overlapping discs, blue on the left and yellow-green on the right, with a deep, dull green where they cross.](images/explanation/wash-overlap.webp)

*Painted by `examples/wash_stages.py` (seed 11, figure overlap, size 480).*

![Eight pairs of overlapping discs in two rows of four: a blue disc, then a warm sienna disc over it. The top row is multiplied and its four overlaps are the same dark brown. In the bottom row, glazed, the overlap is nearly as dark in the first column and grows lighter and warmer across, until in the last column it is the colour of the sienna alone.](images/explanation/wash-glaze.webp)

*Painted by `examples/wash_stages.py` (seed 11, figure glaze, size 800). The labels read 0.04, 0.2, 0.5 and 0.9 across, and multiply and glazed down.*

![Four rows of oval washes, each wash twice. A blue wash, then the same wash with a pale, ragged patch ringed in dark blue. A wash half blue and half ochre with a hard join, then the same with the two running together. A plain green wash, then a greyer one speckled with dark grey. A blue wash, then the same wash broken by dark slanting streaks.](images/explanation/wash-behaviours.webp)

*Painted by `examples/wash_stages.py` (seed 11, `figure="behaviours"`). The columns are named without and with; the rows are backrun, bleed, separation and shallow water. The values are exaggerated so that each shows at this size: `separation_share` is 0.3 where a theme's default is 0.05, for example, and `fluid_amount` is 0.5 where the default is 0.051.*

### [The hand and the nib](explanation/the-hand-and-the-nib.md)

![The word Keswick written along a faint pencil guide line in an even, unmodulated pen line, every stroke the same width.](images/explanation/nib-centreline.webp)

*Painted by `examples/nib_stages.py` (seed 7, figure centreline, size 360).*

![The word Skye written twelve times in three rows of four. The columns turn the nib through four angles and the rows thin the line along the nib by none, about half and most. In the top row every stroke is one width. In the bottom row some strokes are hairlines: the rising arm of the k in the first column, the top of the S in the second, the two ends of the S in the third and the upright of the k in the last.](images/explanation/nib-angles.webp)

*Painted by `examples/nib_stages.py` (seed 7, `figure="angles"`). The name is Skye. The labels read -38, 0, 38 and 90 across, the nib's angle in degrees, and 0, 0.52 and 0.85 down, `label_pen_thin`.*

![The word Keswick written in dark ink over an irregular patch of deep sap green, with a faint pencil line under the name. The ink is legible but low in contrast against the green.](images/explanation/nib-ground.webp)

*Painted by `examples/nib_stages.py` (seed 7, figure ground, size 360).*

![The same word and pencil line on the same green, with a pale, soft-edged patch of paper showing through the green wash behind the name, so the ink is much clearer.](images/explanation/nib-backing.webp)

*Painted by `examples/nib_stages.py` (seed 7, figure backing, size 360).*

![The starts of two wide grey pen strokes, one above the other, running off to the right. The upper one is an even grey from its first touch. The lower one starts in a black blot that fades into the same grey within about the pen's own width.](images/explanation/nib-set-down.webp)

*Painted by `examples/nib_stages.py` (seed 7, `figure="set-down"`). The pen is 26 pixels wide, and its darkness is 0.5 where the brush sheet's is 6.*

![A long black pen stroke in two arcs across paper. It thins a little along each run and swells back at each reload.](images/explanation/nib-runs-dry.webp)

*Painted by `examples/nib_stages.py` (seed 7, `figure="runs-dry"`). The reservoir is set to 22 nib widths, far shorter than the default, so the thinning shows in a small figure.*

![The word Keswick written nine times in three rows of three, in dark pen lettering. Every copy is the same word and no two are alike: the letters lean differently, sit at different heights and differ in size.](images/explanation/nib-hands.webp)

*Painted by `examples/nib_stages.py` (seed 7, figure hands, size 840). The name is Keswick; the nine copies are nine hand seeds.*

### [The painter's order](explanation/the-painters-order.md)

![One route map of Ambleside at four stages. First bare cream paper. Then the washes with blue rivers and rust roads. Then the same with the crimson route. Then with the names, their leaders and the map credit.](images/explanation/map-stages.webp)

*Painted by `examples/map_stages.py` (figure stages).*

![The four plates of that map alone: cream paper; the washes, rivers and roads on white; the route as one dark line on a plain tint; and the names with their leaders on a plain tint.](images/explanation/map-plates.webp)

*Painted by `examples/map_stages.py` (figure plates). The pen plate is white on nothing; it is shown here as dark ink.*

![One small picture six times, two across and three down, with one more layer each time. Bare cream paper. Then a blue oval lake. Then a brown brush stroke under it. Then an ochre hill that turns olive where it crosses the lake. Then a black pen line along the top of the hill. Then the name Keswick, with the paint lifted to a paler patch behind the letters.](images/explanation/painting-stages.webp)

*Painted by `examples/painting_stages.py` (seed 7). The cells are named for the layers: paper, wash, brush, pigments, pen and hand.*

### [Line effects: why they work on colours, not as glazes](explanation/line-effects.md)

![A two by two grid over one dark green wood wash. The top row lays a pale cream ring round a brown road and a blue-green river as a glaze, and the rings barely show; the bottom row lays the same rings as RGB, a clear pale casing and a soft pale glow.](images/explanation/line-effects-glaze-or-rgb.webp)

*Painted by `examples/line_effect_reasons.py` (figure glaze-or-rgb). The labels read casing and glow across, and glaze and RGB down.*

![Three cells, each a river crossed by two roads that fork. On the left each road is cased and drawn in turn, and a pale seam cuts across the first road at the fork. In the middle both casings are laid first and the fork is one road, with a faint pale ring inside the first road. On the right the casings are laid as one union, with one outline round the fork and no ring inside either road.](images/explanation/line-effects-draw-order.webp)

*Painted by `examples/line_effect_reasons.py` (figure draw-order). The labels read each stroke cased, casings first and casings as a union.*

## Places

The five showcase maps, each painted from a recorded fixture by one script, `examples/place_card.py`, in its own theme with its curated landmarks. Every route follows public OpenStreetMap ways. Each map links its fixture.

### [Ambleside, the Lake District](https://github.com/findlaywebb/pyntpot/tree/main/tests/fixtures/ambleside)

![A hand-painted map of Ambleside and Rydal Water: tawny fell and green wood washes, two blue lakes and a maroon route looping from the town out to Loughrigg Terrace, lettered Ambleside, Grasmere, Rydal Water, Loughrigg Terrace, Loughrigg Fell and Bridge House](images/places/ambleside.webp)

*Painted by `examples/place_card.py` with `examples/themes/ambleside.yaml`.* The hero: a fell walk. Among the names it letters are Ambleside, Grasmere, Rydal Water, Loughrigg Terrace, Loughrigg Fell, Bridge House, Rothay and Brathay; the list is not complete.

### [Skye](https://github.com/findlaywebb/pyntpot/tree/main/tests/fixtures/skye)

![A hand-painted map of the Isle of Skye: pale washes of land and sea, a dark route looping across the island, four journal notes lettered in the hand, one for each day of the trip, and the names Portree and The Cuillin](images/places/skye.webp)

*Painted by `examples/place_card.py` with `examples/themes/skye.yaml`.* An island road trip with journal notes: each day of the trip is a sentence of the walker's own pinned to a point, Monday to Thursday.

### [Over Crib Goch to the summit of Yr Wyddfa, Eryri](https://github.com/findlaywebb/pyntpot/tree/main/tests/fixtures/yr-wyddfa)

![A hand-painted map of the route over Crib Goch to Yr Wyddfa: a long pale ribbon of ground with a dark route along its ridge, lettered Garnedd Ugain, Crib Goch, Glaslyn and Llyn Llydaw](images/places/yr-wyddfa.webp)

*Painted by `examples/place_card.py` with `examples/themes/yr-wyddfa.yaml`.* A mountain ridge: Crib Goch, Garnedd Ugain and the lakes below them. Among the names it letters are Crib Goch, Garnedd Ugain, Glaslyn, Llyn Llydaw and Afon Nant Peris; the list is not complete.

### [Central Oxford](https://github.com/findlaywebb/pyntpot/tree/main/tests/fixtures/oxford)

![A hand-painted map of central Oxford: washes for the city and the meadows, the rivers Cherwell and Thames as blue strokes and a maroon route round Christ Church Meadow, lettered Radcliffe Camera, Christ Church, Magdalen Bridge and The Bridge of Sighs](images/places/oxford.webp)

*Painted by `examples/place_card.py` with `examples/themes/oxford.yaml`.* A city of colleges and bridges. Among the names it letters are Radcliffe Camera, Christ Church, Magdalen Bridge, The Bridge of Sighs, Cherwell and Thames; the list is not complete.

### [Y Fenni](https://github.com/findlaywebb/pyntpot/tree/main/tests/fixtures/y-fenni)

![A hand-painted map of Y Fenni: washes for the town, the blue river Wysg and a maroon route winding through the town centre, with landmarks lettered Tŷ Melin, Castell y Fenni, Angel Bakery, Bean & Bread, Rate of Rise and Shepherd's Ice Cream](images/places/y-fenni.webp)

*Painted by `examples/place_card.py` with `examples/themes/y-fenni.yaml`.* A food tour in a Welsh-named market town: the town is lettered Y Fenni where OpenStreetMap carries the Welsh name. Among the names it letters are Tŷ Melin, Castell y Fenni, Angel Bakery, Bean & Bread, Rate of Rise, Shepherd's Ice Cream, Afon Wysg and Llan-ffwyst; the list is not complete.

## The README

The pictures that open the [README](https://github.com/findlaywebb/pyntpot#readme), and the preview GitHub shows for the repository.

![pyntpot, lettered by hand in dark ink on a washed blue disc with a green wash overlapping it](images/word.webp)

*Painted by `examples/word.py`. The word is pyntpot.*

![A hand-painted map of Ambleside and Rydal Water: tawny fell and green wood washes, two blue lakes, the river Rothay in dark blue, and a maroon route looping from Ambleside out to Loughrigg Terrace and back, with the names written by hand](images/hero.webp)

*Painted by `examples/place_card.py` (size 1200, theme `examples/themes/ambleside-hero.yaml`, place `ambleside`).*

![A wide crop of the Ambleside map with the word pyntpot lettered large in dark ink over a soft patch of paper in the middle, the maroon route looping round it](images/social-preview.jpg)

*Painted by `examples/social_preview.py` (theme `examples/themes/ambleside-hero.yaml`, place `ambleside`). The word is pyntpot.*

### The strip of eight

The README's strip is one thumbnail for each rung of the [tutorials](tutorials/index.md), from the paper to the route map.

![A piece of cream paper with a soft grain, a narrow brown edge that wanders a little, and a few small rust specks of foxing](images/gallery/paper.webp)

*Painted by `examples/paper.py` (seed 11).*

![A soft blue disc on cream paper, its edge a little darker than its middle](images/gallery/wash.webp)

*Painted by `examples/wash.py` (seed 11).*

![Two strokes on cream paper: a wet blue one above a drier olive one that breaks into flecks](images/gallery/brush-stroke.webp)

*Painted by `examples/brush_stroke.py` (seed 11).*

![Two panels, each with a blue disc overlapping a yellow-ochre one, the overlap a different green in each](images/gallery/pigments.webp)

*Painted by `examples/pigments.py` (seed 11).*

![A dark ink spiral of three turns drawn with a pen nib](images/gallery/nib-line.webp)

*Painted by `examples/nib_line.py` (seed 11).*

![The name Ambleside written by hand in dark ink along a gentle wave](images/gallery/lettering.webp)

*Painted by `examples/lettering.py` (seed 7).*

![A blue wash disc with the name Keswick written by hand across it and a wet sienna brush stroke curving under it](images/gallery/composition.webp)

*Painted by `examples/composition.py` (seed 7).*

![A hand-painted map of Ambleside and Rydal Water in the showcase theme: tawny fell and green wood washes, two blue lakes and a maroon route looping out to Loughrigg Terrace](images/gallery/route-map.webp)

*Painted by `examples/place_card.py` in `examples/themes/ambleside.yaml`, with the curated landmarks of `examples/places.toml`.*
