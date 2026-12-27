# Data for the showpieces

Four small files that the showpiece scripts read. Each is derived from a public source by
`make_data.py`, and nothing in them is invented.

| File | What it holds | Source | Licence |
| --- | --- | --- | --- |
| `sky.npz` | `star`: right ascension, declination, magnitude and colour index of the 3,856 stars to magnitude 6 north of 38 degrees south. `name`: the names of the brightest. `join`: the constellation lines, end to end. `milky_way`: how many of five brightness outlines hold each half degree of sky, row 0 at the north pole. | [d3-celestial 0.7.35](https://registry.npmjs.org/d3-celestial/-/d3-celestial-0.7.35.tgz) | BSD 3-Clause, in `LICENSE-d3-celestial` |
| `prelude.json` | The 549 notes of Bach's Prelude in C, BWV 846, in 35 bars: start and length in semiquavers, and MIDI pitch. | [The Mutopia Project's edition](https://www.mutopiaproject.org/ftp/BachJS/BWV846/wtk1-prelude1/wtk1-prelude1.mid) | Public domain |
| `yr-wyddfa.npz` | `height`: metres above sea level round Yr Wyddfa, one value an arc second. `box`: south, west, north and east. | NASA's SRTM at one arc second, tile N53W005, from [the European Space Agency's archive](https://step.esa.int/auxdata/dem/SRTMGL1/) | Public domain |
| `cuillin.npz` | `skyline`: how high the hills stand above the horizon from the pier at Elgol, in degrees, in seven bands of distance. `azimuth`: where along the horizon, in degrees from north. `band_m`: the edges of the bands. | The same, tile N57W007 | Public domain |

The skyline allows for the curve of the Earth and for refraction. SRTM's heights are of the
surface a radar saw, a cell 31 metres high and about 17 to 19 metres wide here, so a sharp summit is lower than
its surveyed height: 1064 metres for Yr Wyddfa, against 1085.

To rebuild the files, download the sources into a folder, unpack the first one, and run
`uv run python examples/pictures/data/make_data.py FOLDER`. `SOURCES` in the script lists the names it
reads. It fetches nothing.
