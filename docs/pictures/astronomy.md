<!-- Generated from examples/pictures/astronomy.toml. Edit that and not this, then run: PYTHONPATH=tests uv run python tests/golden/make_pictures.py -->

# Astronomy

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

**Data.** Stars from [the NASA Exoplanet Archive](https://exoplanetarchive.ipac.caltech.edu/), whose acknowledgements page asks for this sentence and names no licence: This research has made use of the NASA Exoplanet Archive, which is operated by the California Institute of Technology, under contract with the National Aeronautics and Space Administration under the Exoplanet Exploration Program. Of its 4,877 stars, 4,560 have both a heat and a brightness.
