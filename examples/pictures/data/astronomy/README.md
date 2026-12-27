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

The next five sets come from the Horizons service, <https://ssd.jpl.nasa.gov/api/horizons.api>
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

### The Moon over Padua on 4 December 1609: `moon-1609.npz` (`make_moon_1609.py`)

One hour, 17:00 UT (Gregorian), seen from Padua: `illuminated_percent`, `diameter_arcsec`,
`observer_longitude_deg` and `observer_latitude_deg` (the point of the Moon under the observer, east
and north positive), `sun_longitude_deg`, `sun_latitude_deg` (the point under the Sun),
`pole_angle_deg` (position angle of the north pole), `azimuth_deg`, `height_deg` and `hour`. With it
`height_m`, relief finer than `moon.npz` has it, for the ground where the light ends: int16 metres
rounded to 20 m, eight cells to a degree, between the two longitudes of `west_east_deg`.

Sources: `moon1609.txt` (`COMMAND=301`, `CENTER=coord@399`, `SITE_COORD=11.877,45.407,0.012`, 29
November to 8 December 1609, `STEP_SIZE=1h`, `QUANTITIES=4,10,13,14,15,17,20,23,24`), and
`ldem_16_uint.tif`, as for `moon.npz`.

Check: the Sun stands on the horizon at 10.9 W, and Plato (9.4 W), Eratosthenes (11.3 W) and Tycho
(11.2 W) are on the line where the light ends.

### The total eclipse of 29 July 1878: `eclipse-1878.npz` (`make_eclipse_1878.py`)

Every minute from 21:00 to 23:00 UT, from Creston, Wyoming, where Trouvelot drew it. `place_deg` is
5 by 121 by 4: for each `body` (Sun, Moon, Mercury, Venus, Mars) at each `time`, right ascension and
declination of date, azimuth and height, all as seen without the air. `diameter_arcsec` is the Sun's
and the Moon's, and `pole_angle_deg` the position angle of the Sun's north pole.

Source: `10.txt`, `301.txt`, `199.txt`, `299.txt` and `499.txt` (`COMMAND` the same,
`CENTER=coord@399`, `SITE_COORD=-107.72,41.71,2.1`, `STEP_SIZE=1m`, `ANG_FORMAT=DEG`; `QUANTITIES`
`2,4,9,13,14,17,20` for the Sun, `2,4,13,25` for the Moon and `2,4,9,13` for the planets).

Check: the Moon's disc covers the Sun's from 22:23.2 to 22:26.2, so the place and the day are those of
the eclipse. What the eye saw is in E. L. Trouvelot, The Trouvelot Astronomical Drawings Manual, New
York 1882, pages 24 to 27 (public domain), <https://archive.org/details/trouvelotastrono00trouuoft>.

## Stars: `exoplanet-hosts.npz` (`make_exoplanets.py`)

This is a table of **the stars that are known to have planets**, 4,877 of them, not a sample of
the sky. It has 6,488 rows, because a star has one for each of its planets: count a star once, by
its `hostname`. 4,560 of the stars have both a heat and a brightness. They are mostly near, Sun-like
or red dwarfs and orange giants, with very few hot stars and no white dwarf sequence worth the name.
A colour and brightness diagram painted from it must say so in its caption. Columns under the
archive's names: `hostname`, `st_teff` (K), `st_lum` (log of the Sun's), `st_rad`, `st_logg`,
`st_spectype`, `sy_vmag`, `sy_bmag`, `sy_dist` (parsecs), NaN where the archive has no value.

Source, downloaded on 27 December 2026: `hosts.csv`,
<https://exoplanetarchive.ipac.caltech.edu/TAP/sync> with `format=csv` and
`select hostname,st_teff,st_lum,st_rad,st_logg,st_spectype,sy_vmag,sy_bmag,sy_dist from pscomppars`
(NASA Exoplanet Archive, United States government funded service). Its acknowledgements page,
<https://exoplanetarchive.ipac.caltech.edu/docs/acknowledge.html>, names no licence and asks for this
sentence wherever its data is used: "This research has made use of the NASA Exoplanet Archive, which is
operated by the California Institute of Technology, under contract with the National Aeronautics and
Space Administration under the Exoplanet Exploration Program."

Why no true Hertzsprung-Russell sample: the Hipparcos and Gaia catalogues are CC BY-NC 3.0 IGO.
NASA HEASARC says of the Bright Star Catalogue that it offers it "solely for the purposes of
scientific research" and "does not own the copyright". The Gliese and Jahreiss catalogue of nearby
stars (CNS3) is served there and at CDS with no terms stated at all, so no freedom to use it can
be shown. All were left out.

## Exoplanet systems: `exoplanet-systems.npz` (`make_exoplanets.py`)

Every planet of every star with two or more, one row a planet: `hostname`, `pl_name`, `sy_pnum`,
`pl_orbper` (days), `pl_orbsmax` (au), `pl_rade`, `pl_radj`, `pl_bmasse`, `st_teff`, `st_rad`,
`st_mass`, `sy_dist`, `disc_year`, `discoverymethod`.

Source: `systems.csv`, the same service on the same day, those columns `from pscomppars where sy_pnum>1 order by
hostname,pl_orbper`. Check: TRAPPIST-1 has its seven planets.

Two things to know before painting it. A width in `pl_rade` is measured only where the planet crosses its star. Of
the 94 planets that have `sy_pnum` over 5, 67 do. Of the other 27 the archive marks 22 widths "Calculated Value" in
its column `pl_rade_reflink`, takes two of HD 219134 from a model, and gives none for three of HD 10180. And `sy_pnum` counts
the planets of a companion star: 55 Cancri's seven are five, and two of 55 Cancri B. Count by `hostname`.

## Asteroids: `asteroids.npz` (`make_small_bodies.py`)

`asteroids.npz`: `number`, `semi_major_au`, `eccentricity`, `inclination_deg`, `magnitude` (H) of the
first 30,000 numbered asteroids of the belt, in the order of their numbers, up to 31,329. It leans
towards the large and bright. They are JPL's classes MBA, which ends at 3.2 au by definition, and OMB,
from there to 4.6 au: 28,909 and 1,091 of them. A list of MBA alone stops short of the 2:1 gap.

Source, JPL (United States government work): `asteroids.json` from
`https://ssd-api.jpl.nasa.gov/sbdb_query.api?fields=pdes,a,e,i,H,class&sb-kind=a&sb-ns=n&sb-class=MBA,OMB&limit=30000`.

Check: the Kirkwood gaps are there. Within 0.01 au of the 3:1, 5:2, 7:3 and 2:1 distances are 10, 79,
144 and 2 asteroids, against 516, 451, 445 and 93 in the same width beside them; 168 gather at 3:2,
from 3.9 to 4.05 au.

## Mars: `mars.npz` (`make_planets.py`)

Both 720 by 1,440, longitude 0 in the middle, east to the right: `height_m`, int16, MOLA's median
topography rounded to 10 m; `albedo`, uint8, the albedo times 500.

Sources, United States government work: `megt90n000cb.img` from
<https://pds-geosciences.wustl.edu/mgs/mgs-m-mola-5-megdr-l3-v1/mgsl_300x/meg004/> (MGS MOLA,
NASA Planetary Data System); `Mars_MGS_TES_Albedo_mosaic_global_7410m.tif` from
<https://planetarymaps.usgs.gov/mosaic/> (MGS TES albedo, distributed by USGS Astrogeology). The
albedo map's values are clipped to 0.06 to 0.32.

Check: the highest cell is Olympus Mons, 21,134 m at 17.4 N, 133.1 W (published summit 21.2 km);
Syrtis Major is dark (0.11) and Arabia Terra bright (0.28).

`mars_from_madeira.py` and `mars_lettering.py` hold two more sets of values in their own code. The
view is from <https://ssd.jpl.nasa.gov/horizons/>, for a place at 16.9 W, 32.65 N at 0h UT on 13
September 1877: the Earth overhead at 285.94 W, 20.69 S, the Sun at 279.39 W, 25.30 S, and the pole
at 341.95 degrees. The names and their places are the centre points of the albedo features in the
Gazetteer of Planetary Nomenclature (International Astronomical Union, USGS Astrogeology),
`MARS_nomenclature_center_pts.kmz` from
<https://asc-planetarynames-data.s3.us-west-2.amazonaws.com/>.

## Total eclipses over the British Isles: `eclipses.npz` (`make_eclipses.py`)

`date` (12 eclipses, 1715 to 2090, by the calendar of today), and for each a 240 by 270 grid over 49 to
61 N, 11 W to 2.5 E (`latitude`, `longitude`, north first): `totality_s`, seconds of totality, 0 outside
the path, and `middle_ut_h`, the Universal Time of mid totality in hours, NaN outside. The box holds sea
and a strip of France, so some paths touch no British or Irish land. The shadow is followed every 2
seconds: at 30, the narrow path of 1927 came out as a row of ovals. `eclipse_paths.py` finds the edges
from how the seconds fall away toward them, which is finer than the grid.

Source: `besselian.csv`, Fred Espenak and Jean Meeus, Five Millennium Catalog of Solar Eclipses,
<https://eclipse.gsfc.nasa.gov/eclipse_besselian_from_mysqldump2.csv>. NASA's terms: reproduce
with the acknowledgement "Eclipse Predictions by Fred Espenak, NASA's GSFC". The paths are
computed here from the elements.

Checks. NASA publishes the limits of the paths of 1927, 1954, 1999, 2081 and 2090
(<https://eclipse.gsfc.nasa.gov/SEpath/SEpath1901/SE1927Jun29Tpath.html> and its like): the edges found
here are within 0.25 km of all of them in the box, and the seconds on the central line within 1. It
has no such table for 1715 or 1724. For 1715 there is Edmond Halley's own account, Philosophical
Transactions 29, 1715. Seconds of totality here and as he reports them: the Royal Society's house in
London 201 and 203, Greenwich 192 and 191, Upminster 188 and 188; and by letters from farther off,
Shrewsbury 126 and 100, Haverfordwest 75 and 90. Darrington in Yorkshire just missed totality, and is
1 km outside here. Cranbrook in Kent had it "but for a Moment", and is 5 km inside here: the southern edge
is about that much too far south. The Moon is not a smooth ball, and these elements take it for one.

## Spectra: `spectra.npz` (`make_spectra.py`)

`wavelength_angstrom` is 3,800 to 7,700 every 4. `sun` is the Sun's spectrum and `star` has one row
for each type in `star_type`, O5V to M5V and K5III, each scaled to 1 at its median. `line_angstrom`
(in air), `line_element` and `line_strength` (1 for the strongest of its element and charge) are 157
laboratory lines of H, He, Na, Mg, Ca and iron. Strengths do not compare between elements, and they
are emission strengths in a laboratory, not depths in the Sun. Fraunhofer's letters are not in the
file: no licence-clear table of them was found.

Sources: `sun_reference_stis_002.fits` from
<https://archive.stsci.edu/hlsps/reference-atlases/cdbs/current_calspec/> and
`pickles_uk_N.fits` from `.../cdbs/grid/pickles/dat_uvk/` (Pickles 1998, PASP 110, 863), both CC
BY 4.0, STScI reference atlases, <https://doi.org/10.17909/t9-khb7-4049>. `nist-lines.tsv`: NIST
Atomic Spectra Database, <https://physics.nist.gov/cgi-bin/ASD/lines1.pl> (United States government
work), tab-delimited, H I, He I, Na I, Mg I, Ca I, Ca II and Fe I, 380 to 770 nm, air wavelengths.

Check: the Sun dips at Ca K (3934), and the A0 star at H beta (4861) and H alpha (6563); NIST's
sodium pair is 5889.95 and 5895.92.

## The bright stars: `bright-stars.npz` (`make_bright_stars.py`)

The 177 stars of the whole sky to magnitude 3. `star`: right ascension, declination and magnitude,
in degrees of J2000. `name`: what each is called, or nothing. The pictures' own `sky.npz` goes
fainter, but stops at 38 degrees south.

Source: `stars.6.json` and `starnames.json` of
[d3-celestial 0.7.35](https://registry.npmjs.org/d3-celestial/-/d3-celestial-0.7.35.tgz), BSD
3-Clause; its notice is in `../LICENSE-d3-celestial`.

Check: Sirius is the brightest, at 101.29, -16.72, and Canopus the next, at 95.99, -52.70.

## The Milky Way: `milky-way.npz` (`make_milkyway.py`)

`celestial` and `galactic`, each 512 by 1,024 uint8: the brightness of the sky without its bright
stars, tone mapped, so a shade to paint from and not a measurement. Right ascension 0 (or galactic
longitude 0) is in the middle and increases to the left, as the sky is seen.

Source: NASA's Scientific Visualization Studio, Deep Star Maps 2020,
<https://svs.gsfc.nasa.gov/4851>, `milkyway_2020_4k_print.jpg` and `milkyway_2020_4k_gal_print.jpg`
(United States government work; credit NASA/Goddard Space Flight Center Scientific Visualization
Studio, Gaia DR2: ESA/Gaia/DPAC).

Check: the galactic map is seven times brighter at the centre of the Galaxy than near its pole.
