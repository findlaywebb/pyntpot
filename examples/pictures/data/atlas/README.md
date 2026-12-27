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
| `godwits.npz` | The stops of eighteen bar-tailed godwits in a year, `stop_…`, and the flights between them, `flight_…`: a row a stop or a flight. Days are from the start of the year, in universal time. | `make_godwits.py` |
| `earthquakes.npz` | 23,557 earthquakes of magnitude 5.5 and more, 1976 to 2025, in the order they came: `at`, `depth_km` in whole kilometres with the rest left off, `magnitude` and `year`. | `make_earthquakes.py` |

A cell of relief is a mean, so a sharp summit is lower than it should be, and a height above nought is not the same as land: the shore of the Caspian lies below.
The rivers are worked out from the relief and are not a survey. In the southern lowland, which is flatter than the relief is true, Þjórsá and Hvítá were read by eye off the satellite's picture.

A godwit's stop comes from a recorder of daylight, so its place is rough: about 50 km in the Yellow Sea, and 470 at worst (`stop_range`). No range is given for Alaska.
The road between two stops was not recorded: `flight_km` is the shortest way over the Earth. A long flight may hide a stop, as may those of 19 days home and of 36 days north.
One recorder of the eighteen stopped in Alaska, so seventeen birds were followed home, and one of those came by way of Sydney.

The depth of more than a third of the earthquakes is given as exactly 10 or 33 km, which is [often set and not measured](https://earthquake.usgs.gov/data/comcat/data-eventterms.php):
show depth by bands, such as to 70 km, to 300 and deeper. Do not count by whole magnitudes, since many are rounded on to the line. They say nothing of harm.

The catalogue calls two nuclear tests under Nevada earthquakes, and `make_earthquakes.py` leaves them out: Hermosa on 2 April 1985 and Darwin on 25 June 1986.
Both stand at the same second and place in the Department of Energy's [list of its tests](https://www.osti.gov/servlets/purl/1351809) (DOE/NV-209, revision 16).
No other test on that list is in the table. Of other countries only the rows at six test grounds were looked at (Semipalatinsk, Novaya Zemlya, Mururoa, Lop Nor,
Punggye-ri and Pokhran), and none is a test. That is not a full search.

## Sources

Downloaded on 27 December 2026.

- **Relief**: NOAA's [ETOPO 2022](https://www.ncei.noaa.gov/products/etopo-global-relief-model), the surface at 60 and at 15 seconds, and the bed under the ice at 60.
  [CC0 1.0](https://doi.org/10.25921/fd45-gt74). Credit, a courtesy: "Relief: NOAA National Centers for Environmental Information, ETOPO 2022".
- **Ice shelves**: [Natural Earth](https://www.naturalearthdata.com/) 1:50m, public domain.
- **Ground**: [Blue Marble: Next Generation](https://science.nasa.gov/earth/earth-observatory/blue-marble-next-generation/), July and August 2004, by Reto Stöckli.
  NASA's images are [generally not subject to copyright](https://www.nasa.gov/nasa-brand-center/images-and-media/) in the United States. The credit it asks for: "NASA Earth Observatory".
- **Godwits**: Battley PF, Lisovski S, Conklin JR. 2024. Data from: Bar-tailed Godwit geolocator tracking New Zealand 2013-2014. Movebank Data Repository.
  [doi:10.5441/001/1.327](https://doi.org/10.5441/001/1.327). [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/): the credit has to go with the picture.
- **Earthquakes**: the United States Geological Survey's [catalogue](https://earthquake.usgs.gov/earthquakes/search/), magnitude 5.5 and over, asked for as 1976 to 2000 and 2001 to 2025.
  Public domain in the United States. Credit, a courtesy: "Earthquakes: U.S. Geological Survey".
