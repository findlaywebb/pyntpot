# 033: Astronomy pictures

Fills the gallery's `astronomy` family, which spec 032 made room for. The letters A1 to A15 are the pictures' names in the plan.

## Problem

The first charts of the gallery were "too clean and sharp, not like they'd been hand drawn". These pictures should pass for
pages of an observer's portfolio, and every mark in them should still be true to published measurements.
This is science and not astrology: no figures drawn round the constellations, and no zodiac.

## Acceptance criteria

Of every picture:

- [ ] It is painted at 2,400 to 3,600 pixels on the long side, from a file under `examples/pictures/data/astronomy/`, and fetches nothing.
- [ ] Three or more values are read back off the finished PNG, in pixels, and agree with the file. They are in the table below.
- [ ] Nothing is invented, moved or left out unless the plate or its entry says so.
- [ ] Words given as a quotation are in the source word for word, and the entry names the source and its year.
- [ ] Its entry names each data file it reads, whose it is and its licence.
- [ ] `examples/pictures/README.md`'s checks pass, and the family stays within its 4,500,000 bytes.

Of each:

- [x] A3, `four_moons`: four moons from January to March 1610. A thread is broken where its moon is behind the planet. The left column is from the distances Galileo wrote.
- [x] A2, `butterflies`: a dab for each of the 27,885 filled cells of the record, black and red by cycles.
- [x] A10, `asteroid_gaps`: 30,000 asteroids. The arcs are struck where Kepler's third law puts them, and the asteroids are thin there.
- [ ] A8, `solar_spectrum`: a letter stands only over a dip in the measured light. Those that are not confirmed are left out, and the plate says which.
- [ ] A4, `planet_hosts`: each star once. The title and the caption say that these are stars known to have planets and not typical of the sky.
- [ ] A1, A5 to A7, A9 and A11 to A15: for the painters who follow, one line each here.

## Values read back

| Picture | Value | In the file | Off the picture |
| --- | --- | --- | --- |
| A3 | Callisto from Jupiter, 17 January 1610, minutes of arc east | -9.65 | -9.63 |
| A3 | Ganymede, 2 February | 4.52 | 4.51 |
| A3 | Callisto, 16 February | -4.93 | -4.92 |
| A2 | The largest dab, early in 1947, in pixels across and down | 1745, 1298 | 1743, 1296 |
| A2 | Area of the spots at the end of 1957, in millionths | 3,572 | 3,588 |
| A2 | The same in the middle of 1928 | 1,401 | 1,394 |
| A2 | The same in the spring of 2014 | 1,226 | 1,224 |
| A10 | Vesta from the Sun, in the Earth's distance | 2.361 | 2.364 |
| A10 | Hygiea | 3.151 | 3.152 |
| A10 | Hilda | 3.968 | 3.968 |
| A10 | Asteroids at the 3:1 gap, as a share of those beside it; inked paper likewise | 0.02 | 0.02 |

## Out of scope

- Changes to the engine. What is missing goes in a report.
- New data, save the outer half of the asteroid belt: the first list ended at 3.2 times the Earth's distance by definition, short of the 2:1 gap.
