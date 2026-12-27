# Data for the showpieces

Small files that the pictures read. Each is derived from a public source by the script beside it, and nothing in them is invented.
A file's source and its licence are in one place: the `data` line of each picture that reads it, in the family files one
directory up, which is what the gallery shows. A test fails for a file no picture reads.

These four are the showpieces', made by `make_data.py`. Another family's are in a directory of their own.

| File | What it holds |
| --- | --- |
| `sky.npz` | `star`: right ascension, declination, magnitude and colour index of the 3,856 stars to magnitude 6 north of 38 degrees south. `name`: the names of the brightest. `join`: the constellation lines, end to end. `milky_way`: how many of five brightness outlines hold each half degree of sky, row 0 at the north pole. Its licence asks for the notice kept in `LICENSE-d3-celestial`. |
| `prelude.json` | The 549 notes of Bach's Prelude in C, BWV 846, in 35 bars: start and length in semiquavers, and MIDI pitch. |
| `yr-wyddfa.npz` | `height`: metres above sea level round Yr Wyddfa, one value an arc second. `box`: south, west, north and east. |
| `cuillin.npz` | `skyline`: how high the hills stand above the horizon from the pier at Elgol, in degrees, in seven bands of distance. `azimuth`: where along the horizon, in degrees from north. `band_m`: the edges of the bands. |

The skyline allows for the curve of the Earth and for refraction. The heights are of the
surface a radar saw, a cell 31 metres high and about 17 to 19 metres wide here, so a sharp summit is lower than
its surveyed height: 1064 metres for Yr Wyddfa, against 1085.

To rebuild the files, download the sources into a folder, unpack the first one, and run
`uv run python examples/pictures/data/make_data.py FOLDER`. `SOURCES` in the script lists the names it
reads. It fetches nothing.
