# Astronomy data

Small files for the astronomy pictures. Each is derived from a public source by a `make_*.py`
script beside it, and nothing in them is invented. The scripts fetch nothing: download the sources
named below into one folder under the file names given, then run
`uv run python examples/pictures/data/astronomy/make_NAME.py FOLDER`.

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

## JPL Horizons

The next three sets come from the Horizons service, <https://ssd.jpl.nasa.gov/api/horizons.api>
(United States government work). Every request has `format=text`, `CSV_FORMAT=YES`,
`ANG_FORMAT=DEG`; the other parameters are given with each file.

### Jupiter's moons in 1610: `jupiter-1610.npz`, `galileo-1610.json` (`make_horizons.py`)

`east_arcsec` and `north_arcsec` are 4 by 2,161: each moon's offset from Jupiter's centre, one a
moon in `moon` and one an hour in `time` (UT, 1 January to 1 April 1610, Gregorian calendar).
`jupiter_diameter_arcsec` and `jupiter_pole_angle_deg` are by `day`. A moon within half a
diameter of the centre is behind or before the planet.

`galileo-1610.json` is a list of `date` and `text`: Galileo's dated notes, 7 January to 2 March,
in E. S. Carlos's translation of 1880. Galileo gives hours from sunset; in Padua in January the
first hour of the night is about 17:00 UT. The diagrams are not transcribed.

Sources: `j501.txt` to `j504.txt` (`EPHEM_TYPE=OBSERVER`, `COMMAND` 501 to 504,
`CENTER=coord@399`, `SITE_COORD=11.877,45.407,0.012` for Padua, `STEP_SIZE=1h`, `QUANTITIES=6`);
`j599.txt` (the same for 599, `STEP_SIZE=1d`, `QUANTITIES=13,17`); `pg46036.txt`, Project
Gutenberg eBook 46036, <https://www.gutenberg.org/cache/epub/46036/pg46036.txt> (public domain).

Check against Galileo's own words at 17:00 UT: 7 January, "two stars on the east side and a
single one towards the west" (computed: Io and Europa together and Callisto east, Ganymede west);
8 January, "three little stars all west" (computed: the same three west, Callisto far off east);
1 March, "four satellites, all on the east" (computed: all four east).

### Saturn's rings: `saturn.npz` (`make_saturn.py`)

Two spans, their keys ending `_1655` (1655 to 1686) and `_1995` (1995 to 2026), every ten days:
`jd`, `opening_deg` (the Earth's latitude above the ring plane, north face positive),
`pole_angle_deg` (position angle of the north pole), `distance_au` and `diameter_arcsec` (of the
globe's equator). Horizons has no body-centre Saturn before 1749, so these are computed here from
the positions of Saturn's system centre and the Earth and from Saturn's pole, without light time.

Sources: `saturn-1655.txt`, `saturn-1995.txt`, `earth-1655.txt`, `earth-1995.txt`
(`EPHEM_TYPE=VECTORS`, `COMMAND` 6 or 399, `CENTER=500@10`, `REF_PLANE=FRAME`,
`OUT_UNITS=KM-S`, `VEC_TABLE=1`, `STEP_SIZE=10d`); `pck00011.tpc` from
<https://naif.jpl.nasa.gov/pub/naif/generic_kernels/pck/pck00011.tpc>.

Check: over 1995 to 2025 the computed angles agree with Horizons' own sub-observer latitude
(made planetocentric), pole angle and diameter to 0.001, 0.12 and 0.001 (degrees, degrees,
arcseconds). The rings turn edge on between the samples at May and August 1995, February 1996,
September 2009 and March 2025, the published ring plane crossings.

### The Moon through 2027: `moon-2027.npz` (`make_horizons.py`)

One value a day at 00 UT, geocentric: `illuminated_percent`, `waxing`, `diameter_arcsec`,
`libration_longitude_deg` and `libration_latitude_deg` (the point of the Moon under the Earth,
east and north positive), `subsolar_longitude_deg`, `subsolar_latitude_deg`, `pole_angle_deg`,
`distance_au`, `elongation_deg`, `phase_angle_deg` and `day`.

Source: `moon2027.txt` (`COMMAND=301`, `CENTER=500@399`, 1 January to 31 December 2027,
`STEP_SIZE=1d`, `QUANTITIES=10,13,14,15,17,20,23,24`).
