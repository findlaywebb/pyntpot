# Data for the atlas pictures

Small files that the pictures of the Earth and of countries read, beside the outlines in `pyntpot.atlas`. Each is derived from a public source by the
script beside it, which fetches nothing. A test fails for a file no picture reads.

In every file `box` is the west, south, east and north it fills, in degrees, and its first row is the north.

| File | What it holds | Made by |
| --- | --- | --- |
| `relief-world.npz` | `height`: metres above the sea, or below it, a cell of ten minutes. Land is rounded to 20 metres and depths to 50. | `make_relief.py` |
| `relief-iceland.npz` | The same round Iceland, a cell of half a minute, rounded to 5 metres and to 10. | `make_relief.py` |
| `relief-antarctica.npz` | South of 60 degrees, a cell of six minutes down and fifteen across. `height`: the top of the ice, rounded to 5 metres, with all of the sea at -1. `ground`: what the ice stands on, rounded to 20 metres, and 0 at sea and under a shelf. `shelf`: where the ice floats. | `make_relief.py` |
| `ground-world.npz` | `colour`: the mean colour of the land in July, as a satellite saw it, a cell of half a degree. A cell that is all sea is 0. | `make_ground.py` |
| `ground-iceland.npz` | The same round Iceland in August, a cell of one minute, with its sea. | `make_ground.py` |
| `ice-iceland.npz` | `white`: how bright the ground round Iceland is, of 255, a cell of a quarter of a minute, where it is ice, snow or bare rock. The rest is 0. | `make_ground.py` |
| `rivers-iceland.npz` | Nine great rivers of Iceland, each from the ice to the sea. `name`; `places`: longitude and latitude along each, end to end; `start`: where each begins; `drains`: the square kilometres that drain through each place. | `make_rivers.py` |

A cell of relief is a mean, so a sharp summit is lower than it should be, and a height above nought is not the same as land: the shore of the Caspian lies below.
The rivers are worked out from the relief and are not a survey. In the southern lowland, which is flatter than the relief is true, Þjórsá and Hvítá were read by eye off the satellite's picture.

## Sources

Downloaded on 27 December 2026.

- **Relief**: NOAA's [ETOPO 2022](https://www.ncei.noaa.gov/products/etopo-global-relief-model), the surface at 60 and at 15 seconds, and the bed under the ice at 60.
  [CC0 1.0](https://doi.org/10.25921/fd45-gt74). Credit, a courtesy: "Relief: NOAA National Centers for Environmental Information, ETOPO 2022".
- **Ice shelves**: [Natural Earth](https://www.naturalearthdata.com/) 1:50m, public domain.
- **Ground**: [Blue Marble: Next Generation](https://science.nasa.gov/earth/earth-observatory/blue-marble-next-generation/), July and August 2004, by Reto Stöckli.
  NASA's images are [generally not subject to copyright](https://www.nasa.gov/nasa-brand-center/images-and-media/) in the United States. The credit it asks for: "NASA Earth Observatory".
