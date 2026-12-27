# Astronomy data

Small files for the astronomy pictures. Each is derived from a public source by a `make_*.py`
script beside it, and nothing in them is invented. The scripts fetch nothing: download the sources
named below into one folder under the file names given, then run
`uv run python examples/data/astronomy/make_NAME.py FOLDER`.

Maps are equirectangular, row 0 at the north.

## The Sun: `sunspots.npz` (`make_sun.py`)

| Key | What it holds |
| --- | --- |
| `area` | Sunspot area in millionths of a hemisphere: one row a Carrington rotation, 50 bands of latitude, south first. This is Maunder's butterfly diagram. |
| `sine_edge` | The 51 edges of the bands, as the sine of latitude. |
| `rotation`, `rotation_start` | Each row's rotation number, and the decimal year it began, worked out from a mean rotation of 27.2753 days and rotation 1 on 9 November 1853. |
| `year`, `yearly` | Group sunspot number, 1610 to 1995, by year. |
| `month`, `monthly` | The same by month, NaN where there was no observation. |

Sources:

- `bflydata.txt`: <https://solarcyclescience.com/AR_Database/bflydata.txt>, D. H. Hathaway's
  continuation of the Royal Greenwich Observatory record with USAF and NOAA observations (areas
  after 1976 multiplied by 1.4 by the compiler). The site states no licence; the observations are
  those of the Royal Observatory and of United States government agencies.
- `yearrg.txt`, `monthrg.txt`: Hoyt and Schatten's group sunspot numbers, the files
  `group-sunspot-numbers_yearly-means(yearrg).txt` and
  `group-sunspot-numbers_monthly-means(monthrg).txt` under
  <https://www.ngdc.noaa.gov/stp/space-weather/solar-data/solar-indices/sunspot-numbers/group/daily-values-and-means/>.
  United States government data service (NOAA).

SILSO's sunspot numbers were left out: they are licensed CC BY-NC.

Check: against NASA Marshall's own copy, <https://solarscience.msfc.nasa.gov/greenwch/bflydata.txt>
(rotations 275 to 2181), the summed area agrees to 0.02 per cent; single cells differ by up to
223 where the record has been revised. The largest yearly group number is 1958, the peak of
cycle 19.

## The Moon: `moon-albedo.jpg` and `moon.npz` (`make_moon.py`)

`moon-albedo.jpg` is a grey 2,880 by 1,440 map and `height_m` in `moon.npz` is 720 by 1,440,
int16, metres above the 1,737.4 km sphere rounded to 10 m. Longitude 0 is in the middle.

Sources, NASA's Scientific Visualization Studio, CGI Moon Kit, <https://svs.gsfc.nasa.gov/4720>
(LROC colour and LOLA elevation, United States government work):
`lroc_color_poles_4k.tif` and `ldem_16_uint.tif`.

Check: the highest cell is at 5.4 N, 158.6 W, where LOLA's published highest point is
(5.44 N, 158.63 W).
