<!-- Generated from examples/pictures/astronomy.toml. Edit that and not this, then run: PYTHONPATH=tests uv run python tests/golden/make_pictures.py -->

# Astronomy

<p class="on-github" data-search-exclude>Reading this on GitHub? The same page is on <a href="https://findlaywebb.github.io/pyntpot/pictures/astronomy/">the documentation site</a>, with search and a menu.</p>

The Sun, the Moon, the planets and what lies past them, painted as an observer at the eyepiece would draw them, from published catalogues and measurements.

## Jupiter's four moons, 1610

![A tall sheet of old laid paper lettered Jupiter and his four moons: down the left a small ring for Jupiter each night from 7 January to 2 March 1610 with pen-stroke stars beside it, down the middle four coloured threads winding across a brown band, notes in a brown hand on the right, and at the head one night drawn large with the planet's belts](astronomy/four-moons.webp)

*Painted by `examples/pictures/four_moons.py`.*

Each thread is one moon, hour by hour, and it is heavier while the moon is on our side of Jupiter. `ink_lines` takes a width for every point, so one array of nearness does that, and the thread is cut where the planet or a nearer moon is in front of it.

The left column is drawn from the distances Galileo wrote down at his first look each night, and not copied from his sketches. On the first four nights he gave none, and the stars are set where the moons stood. The words in quotation marks are his, in the translation by E. S. Carlos of 1880; the rest of the margin is what the computed places show.

**Data.** The moons' places from [NASA's JPL Horizons](https://ssd.jpl.nasa.gov/horizons/), public domain. Galileo's notes from *The Sidereal Messenger*, translated by Edward Stafford Carlos, 1880, as [Project Gutenberg 46036](https://www.gutenberg.org/ebooks/46036) has it. Public domain.

## Spots upon the Sun

![An engraved plate lettered Spots upon the Sun: fourteen pairs of wings and the end of another, black and red by turns, made of thousands of dabs that start far from the Sun's equator and close in on it, one pair to every eleven years or so from 1874 to 2026, over a pencil curve of the spots' area, with a stippled yellow Sun at the upper right](astronomy/butterflies.webp)

*Painted by `examples/pictures/butterflies.py`.*

Each dab is all the spots of one turn of the Sun in one band of latitude. There are 27,885 of them, laid by two calls of `ink_lines`: a crayon's for the red cycles and a splayed nib's for the black. A dab's place within its band is chance, because the record says no more.

The record does not number the cycles. They are divided at the years of least area, and where two meet, the spots far from the equator are given to the new one. The title says whose diagram this is: Annie and Walter Maunder drew the first in 1904.

**Data.** Areas of sunspots from [D. H. Hathaway's continuation of the Royal Greenwich Observatory's record](https://solarcyclescience.com/AR_Database/bflydata.txt), with the USAF's and NOAA's observations. The site states no licence. The observations are those of the Royal Observatory and of United States government agencies.

## The gaps in the belt of asteroids

![A quarter turn of thirty thousand ink dots about a small drawn Sun, in tinted bands parted by four thin red arcs lettered 3:1, 5:2, 7:3 and 2:1, with the orbits of the planets out to Jupiter, a thin outer arc of dots marked the Hildas, and a count of the asteroids hanging under the level line like a comb](astronomy/asteroid-gaps.webp)

*Painted by `examples/pictures/asteroid_gaps.py`.*

Each dot is one asteroid at its mean distance from the Sun. The angle is the order they were numbered in, and no direction in the sky. The dots go to `ink_lines` patch by patch, as a stippler works, so that the ink runs low by patches. The streaks at the upper left are not the pen's: the later asteroids were numbered in batches, near and far by turns.

Daniel Kirkwood saw the gaps in 1866. An asteroid there would go round in a simple share of Jupiter's year and be pulled the same way each time. The red arcs are struck where Kepler's third law puts those distances, and not where the dots are thin.

**Data.** Orbits from [NASA and JPL's Small-Body Database](https://ssd.jpl.nasa.gov/tools/sbdb_query.html), the first 30,000 numbered of its two classes between 2 and 4.6 times the Earth's distance. Public domain.

## The dark lines in the light of the Sun

![A wide plate: a band of the Sun's spectrum tinted by hand from deep red through orange, yellow, green and blue to violet, ruled with dark lines, a curve of brightness over it, the letters C, D, E, b, F, G, H and K under it, rows of red ticks for five elements, and seven narrower spectra of stars from hot to cool](astronomy/solar-spectrum.webp)

*Painted by `examples/pictures/solar_spectrum.py`.*

Ten washes make the band, each a colour laid over the edge of the last while the sheet is damp. The lines are ruled over them at each dip of the measured light, broader where the dip is deeper, by one call of `ink_lines` with a width for every line.

Fraunhofer lettered these lines in 1814. A letter is here only where the measured light has a dip to put it on. His A and B are the oxygen of our own air, and this light was gathered above it, so they are left out. The Sun's light is sampled every 10 ångströms, and every 20 in the red, so a line can stand 9 from the figure under it.

**Data.** Spectra of the Sun and of seven kinds of star (A. J. Pickles, 1998) from [the Space Telescope Science Institute's reference atlases](https://doi.org/10.17909/t9-khb7-4049), CC BY 4.0, brought here to one scale and one step. Laboratory lines from [NIST's Atomic Spectra Database](https://physics.nist.gov/asd), a work of the United States government.

## Stars known to have planets

![A tall sheet of buff paper with 4,549 stars set out by heat and brightness: orange and brick dabs rising to the giants at the upper right, a crowd of cream and yellow dabs about the Sun, and a tail of red crayon touches running down to the dwarfs, with a few blue dabs at the left and ten trial dabs of colour along the top](astronomy/planet-hosts.webp)

*Painted by `examples/pictures/planet_hosts.py`.*

**These are only the stars about which somebody has found a planet, and they are not typical of the sky.** Planets have been looked for most about stars like the Sun and about near red dwarfs, and that is where the crowds are.

A star larger than about the Sun is a dab of body colour with its own ragged edge and a darker rim, and a dwarf is a touch of crayon. The whites are Chinese white, which covers the buff paper, with a thin brown edge so that they are not lost on it. The pencil lines join stars of one size, by the law of Stefan and Boltzmann.

**Data.** Stars from [the NASA Exoplanet Archive](https://exoplanetarchive.ipac.caltech.edu/) as it stood on 27 December 2026. Its acknowledgements page asks for this sentence and names no licence: This research has made use of the NASA Exoplanet Archive, which is operated by the California Institute of Technology, under contract with the National Aeronautics and Space Administration under the Exoplanet Exploration Program. Of its 4,877 stars, 4,560 have both a heat and a brightness.

## The total eclipse of 1878

![A chalk drawing on blue-black paper of a total eclipse: two long pale green wings of light reach from a black disc to the edges of the sheet, short rays stand at its poles and rosy flames on its right limb; below on the left, the same sky as the naked eye had it, with Mercury, Mars and Venus over the horizon](astronomy/eclipse-1878.webp)

*Painted by `examples/pictures/eclipse_1878.py`.*

This is after Trouvelot's own account of what he saw. `pastel` lays a pale green three times, rubbed each time along another part of the corona, and the shape of the light is in its `pressure` and never in its cover, so that it comes apart into grains and not into a gradient. Over that are 520 strokes of the stick, white by the limb, and 54 long strokes that go out alone. The Moon is the bare paper. The flames are `ink_lines` in thick gouache. The two discs, the lean of the Sun and every planet and star are where they were from Creston in Wyoming at 22h 26m 08s by Greenwich, a few seconds before the Sun came back. The corona and the flames are not measured: they are drawn by eye from his words.

**Data.** Places of the Sun, the Moon and the planets from [JPL Horizons](https://ssd.jpl.nasa.gov/horizons/), which are free to use; stars from [d3-celestial 0.7.35](https://registry.npmjs.org/d3-celestial/-/d3-celestial-0.7.35.tgz), BSD 3-Clause. Trouvelot's account is in the manual he wrote for his astronomical drawings (1882), which is out of copyright.

## The Milky Way unrolled

![A long sheet of black paper with the Milky Way across it from end to end in blue-grey, white and cream chalk, thickest in the middle, with dark lanes and holes that are the bare paper; the two Magellanic Clouds are smudges under it, bright stars are dots of white, a few named in a pale hand, and galactic longitude is ticked along the foot](astronomy/milky-way.webp)

*Painted by `examples/pictures/milky_way.py`.*

Three coats of `pastel`: blue-grey rubbed along the band, white from 3,800 short strokes that follow the edges of the light, and cream where it is brightest. How hard each is pressed is the brightness of the sky, by equal ratios. The dark lanes are brought out against the light beside them, as an eye does it, and they are bare paper. A finger's rub longer than about 40 pixels wiped them out.

Cornelis Easton drew the Milky Way this way in 1893, by eye. This is drawn from a survey, and it copies no drawing of his. The 80 single stars are all those to magnitude 2.6 within the sheet's latitudes, and they are wider the brighter they are.

**Data.** Brightness from [NASA's Deep Star Maps 2020](https://svs.gsfc.nasa.gov/4851), United States government work: NASA/Goddard Space Flight Center Scientific Visualization Studio, Gaia DR2: ESA/Gaia/DPAC. Stars from [d3-celestial 0.7.35](https://registry.npmjs.org/d3-celestial/-/d3-celestial-0.7.35.tgz), BSD 3-Clause.

## Saturn for thirty years

![A sheet of blue-grey paper with thirty small studies of Saturn in six rows, each on its own patch of dark wash with a pencilled date from 1996 to 2025 under it: an ochre globe with brown belts, its white rings closed to a line at the start, wide open in 2002, closed again in 2009, wide open the other way in 2017 and a line once more at the end](astronomy/saturn-years.webp)

*Painted by `examples/pictures/saturn_years.py`.*

Each is one night, the one in its year when the globe looked broadest. Only every tenth night was worked out, so a date can be a week from the night the planet was nearest: 2003 has 25 December, and that was the 31st. The tilt of the rings, the size of the globe and the lean are computed for the date that is written, and all thirty are to one scale. They are painted together, a coat at a time as a miniaturist would: two washes of night, the far half of the rings, the globes, the belts, then the near half over them. The body colour thins and thickens by a noise, and lies thicker along its edge. Two of the patches end in a dry brush.

The belts are laid in by eye and are not that night's weather. One thing on a globe is: the white train on that of April 2011 is the great storm that broke out the December before, at 35 degrees north. The globe throws no shadow on the rings, because on these nights the Sun was behind the observer.

**Data.** Tilt, size and lean computed from places by [JPL Horizons](https://ssd.jpl.nasa.gov/horizons/) and Saturn's pole in [NAIF's planetary constants](https://naif.jpl.nasa.gov/pub/naif/generic_kernels/pck/pck00011.tpc). United States government work.

## The Moon at first quarter

![A large half-lit Moon in brown ink wash on cream paper: the right half is bare paper with pale grey seas, the line down the middle breaks up into brown washes, black shadows and craters, with specks of white beyond it, and the left half sinks into a dark wash brushed loosely round the whole disc](astronomy/moon-quarter.webp)

*Painted by `examples/pictures/moon_quarter.py`.*

Galileo's means at the end of 1609: brown ink, water and the paper. The light on the relief is worked out first, with every cast shadow, for the evening of 4 December 1609 over Padua. It is not painted as a tone. Each `wash` is laid where the light is under one level, on a smaller and a darker patch than the one before, so the shading is a few hard edges and no gradient. The paper is hardly damp, a `damp` of 0.12: at 1 the shadows ran into soft spots.

The slopes take the light as if they were nearly twice as steep, or the hills would hardly show; the shadows are cast by the true ones. The sky is two coats of short strokes taken round the disc. The peaks past the line are touches of `gouache`.

**Data.** Relief and albedo from NASA's [CGI Moon Kit](https://svs.gsfc.nasa.gov/4720) (LOLA and LROC): NASA's Scientific Visualization Studio. The Moon's place that evening from [JPL Horizons](https://ssd.jpl.nasa.gov/horizons/). United States government work.

## Mars from Madeira, 1877

![A disc of Mars on a dark green-black field, south at the top: a ragged white cap by the upper edge, pale ochre ground with orange in three places, and soft grey-green seas, the largest coming down the middle to a blunt point; under it the whole planet unrolled as a long map with its places named in white and brown, and a title and a note in a brown hand](astronomy/mars-from-madeira.webp)

*Painted by `examples/pictures/mars_from_madeira.py`.*

Nathaniel Green took a telescope to Madeira in 1877 and drew the planet in chalk and soft wash. This is after his manner and copies no drawing of his. The ochre is two washes over the whole disc, left to dry. The seas are two thin coats of grey-green over it and rubbed `pastel`: blue let into wet ochre dried black. Four coats that all stopped at one shore made rings like contours, so the second coat has an outline of its own. Each edge is blurred by a different amount along its length, as a damp brush lets it out.

Where the ground is light and dark is measured, and blurred by about two degrees to what an eye might have held. The heights are in the same file and are not used: from the Earth they do not show. The planet's turn, tilt and lean are computed for midnight by Greenwich on 12 September.

**What it cannot say.** The survey was made from orbit more than a century later, and the dust has moved since. The colours, the cap, the haze and the clouds are by eye, and so is the straying of every shore. Read back off the sheet, the disc is true to two pixels, its lightness follows the survey at a correlation of 0.82, and Syrtis Major is about a hundredth of the disc's breadth from its place. Hellas and Sinus Sabaeus are too loose to read back. Giovanni Schiaparelli drew his canals in that same year. There are none here, because there are none in the survey.

**Data.** Brightness of the ground from the Thermal Emission Spectrometer of Mars Global Surveyor: NASA, distributed by [USGS Astrogeology](https://planetarymaps.usgs.gov/mosaic/). The planet's place and turn from [JPL Horizons](https://ssd.jpl.nasa.gov/horizons/). Names from the Gazetteer of Planetary Nomenclature: International Astronomical Union and USGS Astrogeology. United States government work.

## The families of other suns

![An engraved round plate of fifteen sectors round a small sun, each a star with its planets on arcs, tinted yellow, green and blue: the first families lie close about the middle, each one after reaches further, and the last, the Sun's own in red, runs nearly to the rim, with a red ring at Mercury's distance, a scale of kilometres, and a title on a yellow scroll](astronomy/other-suns.webp)

*Painted by `examples/pictures/other_suns.py`.*

Printed schemes of the solar system hung on walls in the eighteenth century. This is a new one in their manner, for the fourteen stars to which the archive gives six planets or more, and for the Sun. They run clockwise from the closest family to the widest, and the widest is ours. TRAPPIST-1's seven planets are all within ten million kilometres of it.

The sheet, the pens and the tints are a `Chart` in `COPPER_ENGRAVING`, and the scale is its `Log`. The sectors, the globes and the scroll are the script's own lines, handed to it as `Drawn`.

**The way of looking shapes the finding.** Of 1,074 stars with two planets or more, each at a known distance, 731 have them all within Mercury's. Where the planets were found by crossing their star it is 89 in 100, and of the rest it is 29 in 100. A planet that nobody has seen cross its star has no measured width: it is a broken ring, as wide as its weight suggests, or a cross where the archive gives no width. Which way a planet stands from its star is chance. Kepler-90 is KOI-351 in the archive's table.

**Data.** Planets from [the NASA Exoplanet Archive](https://exoplanetarchive.ipac.caltech.edu/) as it stood on 27 December 2026. Its acknowledgements page asks for this sentence and names no licence: This research has made use of the NASA Exoplanet Archive, which is operated by the California Institute of Technology, under contract with the National Aeronautics and Space Administration under the Exoplanet Exploration Program. Where it gives no distance, the distance is reckoned from the planet's period and the star's mass. Our own planets are from [NASA's fact sheet](https://nssdc.gsfc.nasa.gov/planetary/factsheet/planet_table_ratio.html).

## The roads of the Moon's shadow

![An engraved map of Britain and Ireland in yellow, with the bands where the Moon's shadow has crossed it since 1700 ruled in grey and those to come dotted in red. Two broad bands, 1715 and 1724, cross over the south, with the shadow itself as a dark oval on the English Midlands and London; Scotland is bare. Beside the map an upright line of years from 1700 to 2100 has a dark disc for each eclipse, and a gap of 203 years](astronomy/moon-shadow.webp)

*Painted by `examples/pictures/moon_shadow.py`.*

In a total eclipse the Moon's shadow goes over the ground in a band, and only there is the Sun wholly hidden. Edmond Halley published a map of the band of 1715. This is a new map in his manner, with every such band of four centuries on it. Two broad ones came nine years apart, and the next to touch the land was in 1927.

**Halley ruled the road that had been, and dotted the one to come.** His map has 1715 in ruled lines and 1724 in dots, and this one keeps that rule: what is still to come is dotted, in red. Each road has one tint, laid once, so a crossing is darker by what it is and not by a choice of colour. The map is a `Panel.of_map`, and the roads, the coast and the line of years are the script's own lines, handed to a `Chart` in `COPPER_ENGRAVING` as `Drawn`.

**How far to trust it.** NASA publishes the edges of the bands of 1927, 1954, 1999, 2081 and 2090, and the edges drawn here are within 250 metres of them. It has no such table for 1715 or 1724. For 1715 there are the people Halley wrote to. By his own account it was dark in London for 203 seconds, and by this reckoning for 201; at Greenwich it was 191 and 192. A man at Darrington in Yorkshire just missed it, and is a kilometre outside the band here. One at Cranbrook in Kent had it for a moment, and is five kilometres inside: the southern edge is about that much too far south.

The dates are by the calendar of today. Halley's own were 22 April 1715 and 11 May 1724. The oval is as it stood at eight minutes past nine by Greenwich mean time. The map cannot say who saw anything: a cloud hides an eclipse as well as the Moon does.

**Data.** Eclipse Predictions by Fred Espenak, NASA's GSFC. The bands are worked out here from the elements in [NASA's catalogue of solar eclipses](https://eclipse.gsfc.nasa.gov/SEcat5/SEcatalog.html), and checked against [its tables of paths](https://eclipse.gsfc.nasa.gov/solar.html). The coast is [Natural Earth's](https://www.naturalearthdata.com/), in the public domain, and where the towns are is from [Wikidata](https://www.wikidata.org/), CC0. What was seen in 1715 is from Halley's account in the Philosophical Transactions, volume 29.
