# 033: Astronomy pictures

Fills the gallery's `astronomy` family, which spec 032 made room for. The letters A1 to A15 are the pictures' names in the plan.

## Problem

The first charts of the gallery were "too clean and sharp, not like they'd been hand drawn". These pictures should pass for
pages of an observer's portfolio, and every mark in them should still be true to published measurements.
This is science and not astrology: no figures drawn round the constellations, and no zodiac.

## Acceptance criteria

Of every picture, and ticked for the five painted so far:

- [x] It is painted at 2,400 to 3,600 pixels on the long side, from a file under `examples/pictures/data/astronomy/`, and fetches nothing.
- [x] Three or more values are read back off the finished PNG, in pixels, and agree with the file. They are in the table below.
- [x] Nothing is invented, moved or left out unless the plate or its entry says so.
- [x] Words given as a quotation are in the source word for word, and the entry names the source and its year.
- [x] Its entry names each data file it reads, whose it is and its licence, or says that none is stated.
- [ ] `examples/pictures/README.md`'s checks pass, and the family stays within its 4,500,000 bytes.

Of each:

- [x] A3, `four_moons`: four moons from January to March 1610. A thread is broken where its moon is behind the planet. The left column is from the distances Galileo wrote.
- [x] A2, `butterflies`: a dab for each of the 27,885 filled cells of the record, black and red by cycles.
- [x] A10, `asteroid_gaps`: 30,000 asteroids. The arcs are struck where Kepler's third law puts them, and the asteroids are thin there.
- [x] A8, `solar_spectrum`: a letter stands only over a dip in the measured light. Those that are not confirmed are left out, and the plate says which.
- [x] A4, `planet_hosts`: each star once. The title and the caption say that these are stars known to have planets and not typical of the sky.
- [x] A13, `other_suns`: every star to which the archive gives six planets or more, and the Sun, on one scale. A planet whose width nobody has measured is drawn otherwise than one that has, and the plate says how the way of looking shapes what is found.
- [ ] A1, A5 to A7, A9 and A11 to A15: for the painters who follow, one line each here.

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

## Out of scope

- Changes to the engine. What is missing goes in a report.
- New data, save the outer half of the asteroid belt: the first list ended at 3.2 times the Earth's distance by definition, short of the 2:1 gap.
