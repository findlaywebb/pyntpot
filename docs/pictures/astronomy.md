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

**Data.** Areas of sunspots from [D. H. Hathaway's continuation of the Royal Greenwich Observatory's record](https://solarcyclescience.com/AR_Database/bflydata.txt), with the USAF's and NOAA's observations. The observations are those of the Royal Observatory and of United States government agencies.

## The gaps in the belt of asteroids

![A quarter turn of thirty thousand ink dots about a small drawn Sun, in tinted bands parted by four thin red arcs lettered 3:1, 5:2, 7:3 and 2:1, with the orbits of the planets out to Jupiter, a thin outer arc of dots marked the Hildas, and a count of the asteroids hanging under the level line like a comb](astronomy/asteroid-gaps.webp)

*Painted by `examples/pictures/asteroid_gaps.py`.*

Each dot is one asteroid at its mean distance from the Sun. The angle is the order they were numbered in, and no direction in the sky. The dots go to `ink_lines` patch by patch, as a stippler works, so that the ink runs low by patches. The streaks at the upper left are not the pen's: the later asteroids were numbered in batches, near and far by turns.

Daniel Kirkwood saw the gaps in 1866. An asteroid there would go round in a simple share of Jupiter's year and be pulled the same way each time. The red arcs are struck where Kepler's third law puts those distances, and not where the dots are thin.

**Data.** Orbits from [NASA and JPL's Small-Body Database](https://ssd.jpl.nasa.gov/tools/sbdb_query.html), the first 30,000 numbered of its two classes between 2 and 4.6 times the Earth's distance. Public domain.
