# 033: Astronomy pictures

Fills the gallery's `astronomy` family, which spec 032 made room for. The letters A1 to A15 are short names for the pictures
that were planned; each is spelt out below. Ten are painted.

## Problem

The first charts of the gallery were "too clean and sharp, not like they'd been hand drawn". These pictures should pass for
pages of an observer's portfolio, and every mark in them should still be true to published measurements.
This is science and not astrology: no figures drawn round the constellations, and no zodiac.

## Acceptance criteria

Of every picture, checked against all ten that are painted:

- [x] It is painted at 2,400 to 3,600 pixels on the long side, from a file under `examples/pictures/data/astronomy/`, and fetches nothing.
- [x] Three or more values are read back off the finished PNG, in pixels, and agree with the file. They are in the table below.
- [x] Nothing is invented, moved or left out unless the plate or its entry says so.
- [x] Words given as a quotation are in the source word for word, and the entry names the source and its year.
- [x] Its entry names each data file it reads, whose it is and its licence, or says that none is stated.
- [ ] `examples/pictures/README.md`'s checks pass, and the family stays within its 4,500,000 bytes.
      Met but for one check that this audit did not make. The family is 1,508,828 bytes, and the tests of the docs, of the architecture and
      of each picture painted small pass. The pins, which paint each picture at full size, are left to the job in CI that is for them.

Of each:

- [x] A3, `four_moons`: four moons from January to March 1610. A thread is broken where its moon is behind the planet. The left column is from the distances Galileo wrote.
- [x] A2, `butterflies`: a dab for each of the 27,885 filled cells of the record, black and red by cycles.
- [x] A10, `asteroid_gaps`: 30,000 asteroids. The arcs are struck where Kepler's third law puts them, and the asteroids are thin there.
- [x] A8, `solar_spectrum`: a letter stands only over a dip in the measured light. Those that are not confirmed are left out, and the plate says which.
- [x] A4, `planet_hosts`: each star once. The title and the caption say that these are stars known to have planets and not typical of the sky.
- [x] A13, `other_suns`: every star to which the archive gives six planets or more, and the Sun, on one scale. A planet whose width nobody has measured is drawn otherwise than one that has, and the plate says how the way of looking shapes what is found.
- [x] A1, `moon_quarter`: the Moon at 17h on 4 December 1609 from Padua. The light ends where the Sun stood on the horizon that hour, the
      seas are where the map of the ground's brightness has them, and the entry says that the slopes are lit as if nearly twice as steep.
- [x] A5, `saturn_years`: thirty studies to one scale, 1996 to 2025. The rings are as far open, the globe as broad and the pole as far
      over as the file has them for the date written, and the plate says that the belts are laid in by eye.
- [x] A7, `eclipse_1878`: the two discs, the planets and the stars are where they stood over Creston. The plate says that the corona and
      the flames are drawn by eye.
- [x] A15, `milky_way`: chalk as thick as the sky is bright, lanes of bare paper, and all 80 stars to magnitude 2.6 on the sheet.
- [x] A9, `mars_from_madeira`: one side of Mars at midnight on 12 September 1877, and the planet unrolled under it, in place of two
      hemispheres. The seas are where the ground is measured dark, and loose. The plate says that the cap, the haze and the clouds are by
      eye, and the entry says which places are too loose to read back.
- [x] A12, `moon_shadow`: every path of totality from 1700 to 2100 that comes over the map, ruled if it has been and dotted if it is to
      come. Its edges are within 0.25 km of the limits NASA publishes for five of them, and the entry says how far the southern
      edge of 1715 is from what was reported in Kent.
- [ ] A6, the great nebula in Orion, or the Whirlpool, in chalk. Not painted: the user asked for no more new pictures.
- [ ] A11, the comets of the nineteenth century. Not painted: the user asked for no more new pictures, and the data file has been taken out.
- [ ] A14, a year of Moons, 2027. Not painted: the user asked for no more new pictures, and the data file has been taken out.

## Values read back

| Picture | Value | In the file | Off the picture |
| --- | --- | --- | --- |
| A3 | Callisto from Jupiter, 17 January 1610, minutes of arc east | -9.65 | -9.63 |
| A3 | Ganymede, 2 February | 4.52 | 4.51 |
| A3 | Callisto, 16 February | -4.93 | -4.92 |
| A2 | The largest dab, early in 1947, in pixels across and down | 1745, 1298 | 1743, 1296 |
| A2 | Area of the spots at the end of 1957, in millionths | 3,563 | 3,527 |
| A2 | The same in the middle of 1928 | 1,357 | 1,364 |
| A2 | The same in the spring of 2014 | 1,186 | 1,194 |
| A2 | The same at each of the 2,042 turns of the Sun; a pixel is 12 | as the file | half are within 19 |
| A10 | Vesta from the Sun, in the Earth's distance | 2.361 | 2.364 |
| A10 | Hygiea | 3.151 | 3.152 |
| A10 | Hilda | 3.968 | 3.968 |
| A10 | Asteroids at the 3:1 gap, as a share of those beside it; inked paper likewise | 0.02 | 0.02 |
| A8 | The dip at F, in angstroms, and the letter's line | 4,868 | 4,869 |
| A8 | The dip at G | 4,308 | 4,309 |
| A8 | The middle of the broad bar at H | 3,968 | 3,970 |
| A8 | The middle of the broad bar at K | 3,936 | 3,939 |
| A4 | KELT-9, in kelvins, and the logarithm of its light in Suns | 9,270 and 1.59 | 9,269 and 1.59 |
| A4 | HR 8799 | 7,204 and 0.69 | 7,196 and 0.69 |
| A4 | TRAPPIST-1 | 2,566 and -3.26 | 2,568 and -3.25 |
| A4 | WD 1856+534, a white dwarf | 4,710 and -4.12 | 4,709 and -4.12 |
| A13 | Kepler-90 h, in millions of kilometres by the printed scale, and its width in Earths | 145.2 and 11.25 | 144.7 and 11.27 |
| A13 | HD 191939 e | 60.9 and 13.00 | 60.7 and 13.04 |
| A13 | HIP 41378 f | 208.5 and 9.47 | 207.6 and 9.49 |
| A13 | Kepler-11 f | 37.4 and 2.49 | 37.2 and 2.45 |
| A13 | The ring at Mercury's distance | 57.9 | 57.7 |
| A12 | The southern edge of 1927 where it leaves the map in the east, degrees north; the file is NASA's table of limits | 56.616 | 56.607 |
| A12 | The southern edge of 1954 at the same side, by the same table | 60.066 | 60.064 |
| A12 | The northern edge of 1999 where it comes on in the west, by the same table | 50.669 | 50.670 |
| A12 | The northern edge of 2090 at the same side, by the same table | 52.120 | 52.106 |
| A12 | The two edges of 1715 in the east | 55.369 and 52.054 | 55.367 and 52.044 |
| A12 | The two edges of 1724 in the west | 54.628 and 52.427 | 54.623 and 52.423 |
| A1 | The disc's radius, in pixels as the script tells them | 1,120 | 1,119 |
| A1 | The middle of the Mare Crisium, degrees east and north | 59.1 and 17.0 | 58.9 and 17.2 |
| A1 | The Mare Nectaris, laid against the map of the ground's brightness | 34.6 and -15.2 | 34.7 and -15.2 |
| A5 | How far the rings are open in 2002, 2012 and 2020, in degrees | 26.6, 13.8 and 21.6 | 26.6, 13.6 and 21.3 |
| A5 | The same in each of the thirty years | as the file | within 0.8; half within 0.4 |
| A5 | The globe's breadth in each year, in seconds of arc, worked out from how far the rings reach | as the file | within 0.13, but 18.8 for 19.4 in 2025, when the rings are a line whose tips thin out to nothing |
| A5 | The same, read at the globe's own edge in the 16 years when it stands clear of the rings | as the file | 0.2 to 0.5 over, which is a pixel or two; 19.8 for 19.4 in 2025, so that globe is as true as the rest |
| A5 | The lean of the pole in each year, in degrees | as the file | within 0.8 |
| A7 | The breadth of the Moon, in seconds of arc | 1,974 | 1,972 |
| A7 | Venus on the small sketch, degrees of azimuth and of height | 282.0 and 20.8 | 282.0 and 20.9 |
| A7 | Mercury | 222.7 and 53.6 | 222.6 and 53.7 |
| A7 | Mars | 233.3 and 52.5 | 233.2 and 52.6 |
| A15 | Sirius, in galactic longitude and latitude | 227.2 and -8.9 | 227.3 and -8.8 |
| A15 | Vega | 67.4 and 19.2 | 67.5 and 19.3 |
| A15 | Canopus | 261.2 and -25.3 | 261.3 and -25.2 |
| A9 | The disc's radius at four places on the limb, in pixels as the script tells them | 810 | 809 to 811 |
| A9 | Syrtis Major, across and down, laid against the map of the ground's brightness | 1,196 and 1,479 | 1,202 and 1,497 |
| A9 | The Mare Tyrrhenum | 905 and 924 | 893 and 948 |
| A9 | The lightness of the disc, and of the map, as a correlation with the ground's brightness | 1 | 0.82 and 0.81 |
| A9 | Hellas and the Sinus Sabaeus | in the file | too loose to read |

The rows for A1, A5, A7 and A15 were read in the audit of December 2026, off the full-size pictures that the committed files were made
from. The others were read by their painters.

## Out of scope

- Changes to the engine. What is missing goes in a report.
- New data, save the outer half of the asteroid belt: the first list ended at 3.2 times the Earth's distance by definition, short of the 2:1 gap.
