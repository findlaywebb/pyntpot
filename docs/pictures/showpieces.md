<!-- Generated from examples/pictures/showpieces.toml. Edit that and not this, then run: PYTHONPATH=tests uv run python tests/golden/make_pictures.py -->

# Showpieces

<p class="on-github" data-search-exclude>Reading this on GitHub? The same page is on <a href="https://findlaywebb.github.io/pyntpot/pictures/showpieces/">the documentation site</a>, with search and a menu.</p>

Ten pictures of ten kinds: four works of art, two of design and four that show data. They were painted to find out how far the engine goes.

## Koi

![A pond seen from above: five koi in white, orange, black and gold turning among green lily pads, with a pink water lily, rings on dark jade water and a shadow under each fish](showpieces/koi.webp)

*Painted by `examples/pictures/koi.py`.*

A koi's markings are bleeds, not edges. Each patch is a few touches of the brush on a wet fish, and `charge` lets them run until the paint is too thin to go further. The white is bare paper, and the pond is washed round it. The rings on the water are candle wax: `resist` with a `grip` of about a half keeps only the high places of the paper dry, so the rings come out broken. `salt` makes the pale stars in the water.

## Agate

![A slice of agate: a brown and orange rind, then some fifty thin bands of cream, blue and white following its outline inward to a grey hollow of angular crystals](showpieces/agate.webp)

*Painted by `examples/pictures/agate.py`.*

The stone is one raster of labels, a whole number for each band and each face of a crystal. `wash_cells` paints them all in one call, each with a pooled edge of its own.

## Murmuration

![Thousands of small dark birds in a twisting ribbon over a marsh at dusk, the sky running from green-blue through rose to gold, with reeds in the foreground](showpieces/murmuration.webp)

*Painted by `examples/pictures/murmuration.py`.*

The flock is a ribbon that twists, and each of its fourteen thousand birds is one short stroke of the pen. `ink_lines` inks them together, so a crowd of birds is as dark as one heavy stroke and no darker. The sky is four washes, each graded by an array you pass as the `body` of `wash`.

## Dahlia

![A pink dahlia with 233 pointed petals in crossing spirals, on a green stem with three toothed and veined leaves, lettered Dahlia](showpieces/dahlia.webp)

*Painted by `examples/pictures/dahlia.py`.*

Petal `n` opens 137.5 degrees round from the one before it, and the spirals follow from that. `wash_cells` paints the petals, and two arrays shade them: one dark where a petal goes under the next, one for its veins. A second colour is charged into the leaves while they are wet.

## Alphabet

![The twenty-six capitals in rows of five, each painted a different way with the name of the technique under it: flat wash, graded, charged, mosaic, hatched, salt, masking fluid, wax, spatter, blooms and sixteen more, and the words Twenty-six ways to paint a letter](showpieces/alphabet.webp)

*Painted by `examples/pictures/alphabet.py`.*

`Hand.cover` fills a letter as a mask, and a mask is all that a wash, a hatching or a glow needs. Each letter is one short function in the script, so this is the place to look for how to do one thing.

## Skye poster

![A poster in flat shapes: a cream sun in rings of gold, orange, rose and violet over dark layered mountains, the same rings broken by waves in the sea below, a small sailing boat, and SKYE in large letters that turn from rose to blue](showpieces/skye-poster.webp)

*Painted by `examples/pictures/skye_poster.py`.*

The hills are the Cuillin as they stand from the pier at Elgol, worked out from radar heights in seven bands of distance and drawn twice as steep. Sky, hills, sea and boat are one call of `wash_cells`. The title is a wash inside `Hand.cover`, graded down the letters. The sun is where the design wanted it.

**Data.** Heights from NASA's SRTM at one arc second, tile N57W007, as [the European Space Agency's archive](https://step.esa.int/auxdata/dem/SRTMGL1/) serves it. Public domain.

## Star chart

![A round chart of the northern sky in dark indigo: thousands of cream dots of different sizes, some orange, joined into constellations, the Milky Way as a violet band across it, star names in small cream letters and the months round the rim](showpieces/star-chart.webp)

*Painted by `examples/pictures/star_chart.py`.*

The pole is in the middle, and a month stands beside the stars that are due south at midnight halfway through it. The 3,856 stars are kept white with `resist` before the night is washed over them, and the wash is thin where the Milky Way is. Each name is written along the circle its star turns on, set about its middle with `align="middle"`.

**Data.** Stars, names, constellation lines and the Milky Way's outlines from [d3-celestial 0.7.35](https://registry.npmjs.org/d3-celestial/-/d3-celestial-0.7.35.tgz). BSD 3-Clause.

## Prelude in C

![A sheet of old music paper ruled with two staves, across which five broad brush strokes in coloured inks run from left to right, blue-black at the bottom and rose at the top, with the marks of the brush's hairs in them. They rise and fall as the notes do and are darker in places. The notes are over them in pen, joined by thin lines, with bar numbers along the head, the octaves of C at the left and the title in a copperplate hand.](showpieces/prelude.webp)

*Painted by `examples/pictures/prelude.py`.*

Every note of Bach's prelude, BWV 846. In all but the last three bars it is five voices, and each is one pull of a flat brush, as high as its note. A voice is dark where its note is a semitone or a tone from another in the same bar, in any octave, so you can see the harmony tighten and let go. `line_distances` says how far each pixel is along the stroke and across it, and that is where the hairs' marks are read from; the brush is full at the first bar and nearly dry at the last. Height is by the semitone, so the ten ruled lines are the real staves, not quite evenly spaced. The staves, the notes and the lettering are drawn with `pyntpot.charts`. In bars 33 and 34, which run through more notes, the voices follow the two lowest notes and the lowest, middle and highest of the run above.

**Data.** The notes of [the Mutopia Project's edition](https://www.mutopiaproject.org/ftp/BachJS/BWV846/wtk1-prelude1/wtk1-prelude1.mid). Public domain.

## The dark hours

![An engraved almanac plate, tinted by hand: a year at Ambleside with the months across and the hours from noon to noon down. Day is pale straw at the top and bottom, dusk and dawn are bands of rose, and a dark blue night runs across the middle, wide in winter and narrow in June, ruled with one fine line for each night. A pale upright bar of moonlight crosses it in every month but June, long in winter and short in May and July, and it has two steps, marked where the clocks change.](showpieces/dark-hours.webp)

*Painted by `examples/pictures/dark_hours.py`.*

How dark it is at Ambleside through every night of 2027, worked out from the heights of the Sun and the Moon. The colour goes on in coats, as a colourist would lay it: straw for day, rose for the Sun near the horizon, and four of blue, begun when the Sun is 3, 7, 12 and 17 degrees down and laid on one another in one `WetWash`. Moonlight is left out of the later coats, so it is the paler wash under them. The engraver's part is a line for each night, ruled while the Sun is twelve degrees down and the Moon gives no light. The frame, the lines and the lettering are drawn with `pyntpot.charts`. In the script, `sky_positions.py` holds the formulas; they agree with published sunrises and sunsets to a few minutes.

**Data.** Computed from the Astronomical Almanac's low-precision formulas for the Sun and the Moon, in `sky_positions.py`.

## Hachures

![An engraved map of Yr Wyddfa on cream paper: thousands of short brown-black strokes in rows run down every slope, dark on the south-east sides and fine on the lit ones, with the crests and the valley floors left white. Six summits are named with their heights, Llyn Llydaw is pale blue-green with ruled water lines, and a border marks the degrees and minutes](showpieces/hachures.webp)

*Painted by `examples/pictures/hachures.py`.*

Maps showed hills this way before contours, and this sheet is after Guillaume-Henri Dufour's survey of Switzerland. Each row of strokes runs between two heights 30 metres apart, straight down the fall, so that a stroke is short where the ground is steep and long where it is gentle. `hatch_rows` lays the 35,000 of them, each thick at its top and thin at its foot and heavier away from the light, and `ink_lines` inks them all together. They stop a few pixels from every letter, so that no name needs a box. Of the lakes the radar holds only Llyn Llydaw level, so the others are not drawn.

**Data.** Heights from NASA's SRTM at one arc second, tile N53W005, as [the European Space Agency's archive](https://step.esa.int/auxdata/dem/SRTMGL1/) serves it. Public domain. The six heights beside the names are the surveyed ones, up to 21 metres over the radar's own.
