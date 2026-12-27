<!-- Generated from examples/pictures/astronomy.toml. Edit that and not this, then run: PYTHONPATH=tests uv run python tests/golden/make_pictures.py -->

# Astronomy

The Sun, the Moon, the planets and what lies past them, painted as an observer at the eyepiece would draw them, from published catalogues and measurements.

## Jupiter's four moons, 1610

![A tall sheet of old laid paper lettered Jupiter and his four moons: down the left a small ring for Jupiter each night from 7 January to 2 March 1610 with pen-stroke stars beside it, down the middle four coloured threads winding across a brown band, notes in a brown hand on the right, and at the head one night drawn large with the planet's belts](astronomy/four-moons.webp)

*Painted by `examples/pictures/four_moons.py`.*

Each thread is one moon, hour by hour, and it is heavier while the moon is on our side of Jupiter. `ink_lines` takes a width for every point, so one array of nearness does that, and the thread is cut where the planet or a nearer moon is in front of it.

The left column is drawn from the distances Galileo wrote down at his first look each night, and not copied from his sketches. On the first four nights he gave none, and the stars are set where the moons stood. The words in quotation marks are his, in the translation by E. S. Carlos of 1880; the rest of the margin is what the computed places show.

**Data.** The moons' places from [NASA's JPL Horizons](https://ssd.jpl.nasa.gov/horizons/), public domain. Galileo's notes from *The Sidereal Messenger*, translated by Edward Stafford Carlos, 1880, as [Project Gutenberg 46036](https://www.gutenberg.org/ebooks/46036) has it. Public domain.
