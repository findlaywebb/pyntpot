# Data for the pictures after nineteenth-century data graphics

Every file is derived from a public source by a `make_*.py` script beside it, and nothing in
them is invented. The scripts fetch nothing: download the sources into one folder, then run
`uv run python examples/pictures/data/history/make_NAME.py FOLDER`.

## Minard, Nightingale, Playfair, Snow, Arbuthnot, Galton

Sources: the CRAN source packages [HistData 1.1.1](https://cran.r-project.org/src/contrib/HistData_1.1.1.tar.gz)
and [GDAdata](https://cran.r-project.org/package=GDAdata), unpacked so that `HistData/data` and
`GDAdata/data` sit in the folder, and Natural Earth's
[`ne_10m_rivers_lake_centerlines.zip` and `ne_10m_rivers_europe.zip`](https://naciscdn.org/naturalearth/10m/physical/),
saved without the `ne_10m_` prefix. `make_minard.py` and `make_statistics.py` build these.

Licence: the figures are facts read off works published before 1929 (Minard 1869, Nightingale
1858, Playfair 1786 and 1821, Snow 1855, Arbuthnot 1710, Galton 1886). The transcriptions are
from HistData and GDAdata, which are distributed under the GPL. Natural Earth is in the public
domain.

| File | What it holds | Check |
| --- | --- | --- |
| `minard.json` | `troops`: `long`, `lat`, `survivors`, `direction` (A advance, R retreat) and `group`, 51 points. `cities`: `long`, `lat`, `city`, 20. `temperatures`: `long`, `temp` (degrees Réaumur), `days`, `date` (one missing), 9. `rivers`: 111 lines of `name` and `line` (longitude, latitude) between 23 and 39 east, 52.5 and 57 north. | The three columns set out with 340,000, 60,000 and 22,000, together 422,000, as lettered where Minard's chart starts (read from a small copy). |
| `nightingale.json` | `month`, `year`, `army`, `disease`, `wounds`, `other` (deaths) and each cause's `_rate` a year per 1,000, April 1854 to March 1856, 24. | January 1855: 2,761 deaths by disease in an army of 32,393 gives the file's rate, 1,022.8. This checks the table against itself only. |
| `playfair.json` | `wheat`: `Year`, `Wheat` (shillings the quarter), `Wages` (shillings a week), 1565 to 1821, 53. `monarchs`: `name`, `start`, `end`, `commonwealth`, 12. `east_indies`: `Year`, `Exports`, `Imports` in thousands of pounds, 1700 to 1780, 81, estimated from Playfair's plate, so approximate. GDAdata's help page says millions; the figures are thousands. | None outside GDAdata: Playfair's East Indies plate was not to hand. |
| `snow.npz` | `death` (578 by 2), `pump` (13 by 2), `pump_name`, `street` (1241 by 2) with `street_start` (528 first indices), in inches of Snow's map, which is drawn at 30 inches to the mile, so 53.6 metres each, from an arbitrary origin (HistData's help page says 100 metres: that would put Oxford Circus 778 metres from the Broad Street pump, and it is about 417); `date`, `attacks`, `deaths` by day, 44, the last with an empty date for those undated. | `deaths` sums to 616, Snow's total; the map holds 578 of them. |
| `arbuthnot.json` | `Year`, `Males`, `Females`, `Plague`, `Mortality`, `Ratio`, `Total` (thousands), London christenings 1629 to 1710, 82. | Males exceed females in all 82 years, Arbuthnot's argument of 1710. |
| `galton-families.json` | `family`, `father`, `mother`, `midparentHeight`, `children`, `childNum`, `gender`, `childHeight` in inches, 934 children. | 205 families, the number HistData's help page gives; nothing outside it was checked. |

## Du Bois, Paris 1900

Source: the tables of the #DuBoisChallenge, from
[rfordatascience/tidytuesday, 2021-02-16](https://github.com/rfordatascience/tidytuesday/tree/main/data/2021/2021-02-16)
(CC0). The plates are at the Library of Congress, collection "African American photographs
assembled for 1900 Paris Exposition", and are in the public domain. `make_dubois.py` builds it.

| File | What it holds | Check |
| --- | --- | --- |
| `dubois.json` | A list of eight plates (7, 10, 11, 14, 25, 27, 31, 51), each `plate`, `title`, `columns`, `rows`. Percentages, except numbers of people (11) and dollars (25; the averages of 31). Plate 7's figures are read off a ruled graph and are approximate. | Each plate's image was read beside its table. Five figures differed and the plate is followed (`CORRECTIONS` in the script). Plate 14 has no table and was read off the plate. The titles and the names of people are in today's words and not the plates'; the figures are untouched. |

## Central England Temperature

Source: the Met Office Hadley Centre,
[`meantemp_monthly_totals.txt`](https://www.metoffice.gov.uk/hadobs/hadcet/data/meantemp_monthly_totals.txt).
Contains Met Office data under the Open Government Licence v3. `make_cet.py` builds it.

| File | What it holds | Check |
| --- | --- | --- |
| `cet.npz` | `year` (368, 1659 to 2026), `month` (368 by 12), `annual`, degrees Celsius; a month not yet measured is NaN, December 2026 among them. | The separate daily series averages to -3.07 for January 1795, -2.11 for January 1963 and 19.83 for July 2006, agreeing with the monthly -3.1, -2.1 and 19.8. |

## The Royal Charter storm, 1859

Source: the NOAA/CIRES/DOE 20th Century Reanalysis, version 3, ensemble means:
[`miscSI/prmsl.1859.nc`](https://downloads.psl.noaa.gov/Datasets/20thC_ReanV3/miscSI/prmsl.1859.nc)
and `10mSI/uwnd.10m.1859.nc`, `10mSI/vwnd.10m.1859.nc` beside it, from NOAA PSL. A US government
data set; the project was supported by the US Department of Energy and NOAA. `make_storm.py`
builds it, and needs h5py: `uv run --with h5py python examples/pictures/data/history/make_storm.py FOLDER`.

| File | What it holds | Check |
| --- | --- | --- |
| `royal-charter.npz` | `time` (9, six-hourly from 25 to 27 October 1859, UTC), `lat` (29, 40 to 68 north, south first), `lon` (43, 30 west to 12 east), `pressure` in hPa, `u` and `v` (10 m wind, m/s), each 9 by 29 by 43. | Dickens dates the wreck off Anglesey to the morning of 26 October (The Uncommercial Traveller). At 53 north, 4 west, the wind that morning is from the north-east turning north, and pressure falls to 992 hPa. |

The ensemble mean is a smoothed estimate from surface pressure observations: its strongest wind
in the box is 17 m/s, far short of the hurricane force reported at the time. Draw it as the shape
of the storm, not its strength.

The coast the storm is drawn over is in `coast.npz`. Sources: Natural Earth's
[`ne_10m_coastline.zip`](https://naciscdn.org/naturalearth/10m/physical/ne_10m_coastline.zip), public
domain; and [Wikidata](https://query.wikidata.org/), CC0, asked on 27 December 2026 for the
coordinates (`P625`) of the towns and of the wreck, and saved as `places.json`. `make_coast.py` builds it.

| File | What it holds | Check |
| --- | --- | --- |
| `coast.npz` | `coast` (longitude, latitude) with `coast_start` (first indices), from 17 west to 12 east and 46 to 63 north, thinned to 0.012 degrees; `place` and `place_at` (longitude, latitude) for 26 places, `Royal Charter` among them. | The wreck's place is 0.6 km from Moelfre, where Dickens says she struck. |

## Mountains and rivers

Source: [Wikidata](https://query.wikidata.org/), CC0, asked on 27 December 2026 for the
best-ranked height (`P2044`) or length (`P2043`) of each thing, normalised to metres, with its
English and Welsh labels, by English label or English Wikipedia title.
`make_heights.py` builds it from the saved JSON answers and lists what it keeps.

| File | What it holds | Check |
| --- | --- | --- |
| `heights.json` | `british mountains` (30), `world mountains` (19): `name`, `wikidata`, `height_m`. `british rivers` (18), `world rivers` (19): `name`, `wikidata`, `length_km`. Each greatest first. | The CIA World Factbook's lists (public domain) give Everest 8,849 m, K2 8,611, Aconcagua 6,960, Kilimanjaro 5,895, the Nile 6,650 km, the Amazon 6,436 and the Yangtze 6,300: each within 1% here. SRTM's highest cell at Ben Nevis is 1,338 m against 1,345. |

A river here is the named river alone: the Factbook measures the Mississippi with the Missouri,
the Ob with the Irtysh and the Amur with the Argun, and is much longer for those three, and for
the Yenisei with the Angara. The British heights and lengths have no second published list behind
them but the one Ben Nevis check.

## A world grid for isotherm maps

Source: the NCEP/NCAR Reanalysis 1 long-term monthly means for 1991 to 2020, from NOAA PSL:
[`air.2m.mon.ltm.1991-2020.nc` and `prate.sfc.mon.ltm.1991-2020.nc`](https://downloads.psl.noaa.gov/Datasets/ncep.reanalysis.derived/surface_gauss/).
A US government data set. `make_climate.py` builds it, with `uv run --with h5py`.

| File | What it holds | Check |
| --- | --- | --- |
| `climate-grid.npz` | `lat` (94, north first), `lon` (192, from 180 west), `temperature` at 2 m in degrees Celsius and `rainfall` in millimetres a month, each 12 by 94 by 192, January first. About 1.9 degrees a cell. | The cell at 52.4 north, 1.9 west averages 10.5 degrees a year against Central England's 10.3 for the same thirty years. Weighted by area the world averages 14.2 degrees. Rain is a model's: that cell has 682 mm a year, well under the 971 of the England and Wales series. |

## England and Wales rainfall since 1766

Source: the Met Office Hadley Centre,
[`HadEWP_monthly_totals.txt`](https://www.metoffice.gov.uk/hadobs/hadukp/data/monthly/HadEWP_monthly_totals.txt).
Contains Met Office data under the Open Government Licence v3. `make_rain.py` builds it.

| File | What it holds | Check |
| --- | --- | --- |
| `england-wales-rain.npz` | `year` (261, 1766 to 2026), `month` (261 by 12), `annual`, in millimetres; a month not yet measured is NaN. 1872 is the wettest year, 1,284.9 mm; 1788 the driest, 612.0. | Each year's total is the sum of its months, which checks the table against itself only. |

## A geological section, Yr Wyddfa to London

Sources: NASA's SRTM at one arc second, tiles N53W005, N53W004, N52W004, N52W003, N52W002,
N51W002 and N51W001, from [the European Space Agency's archive](https://step.esa.int/auxdata/dem/SRTMGL1/)
(public domain); and the BGS Geology 625k bedrock layer,
[`bgsgeology625kbedrock`](https://ogcapi.bgs.ac.uk/collections/bgsgeology625kbedrock), asked for
the box round each tenth of the line and saved as `seg00.json` to `seg09.json`; and `ends.json`,
the Wikidata answer giving the coordinates (`P625`) of Yr Wyddfa (Q217142) and St Paul's
Cathedral (Q173882), as `m`, `lat` and `lon`. Contains British
Geological Survey materials, copyright UKRI 2026, under the Open Government Licence v3.
`make_section.py` builds it.

| File | What it holds | Check |
| --- | --- | --- |
| `section.npz` | 801 points from the summit of Yr Wyddfa to St Paul's: `distance` (km, 0 to 321), `height` (m), `lat`, `lon`, `unit` (index of the rock under each point). For the 39 units: `unit_map_code`, `unit_lex_d` (name), `unit_rcs_d` (rock), `unit_max_period`, `unit_min_period`. | Eastward the rocks run Ordovician, Silurian, Devonian, Carboniferous, Permian, Triassic, Jurassic, Cretaceous and Palaeogene, the order William Smith's section of 1815 along much the same road shows; no point is without a unit. |

`height` is the highest SRTM cell within 60 m or so of each point; the radar's summit is 1,064 m
against a surveyed 1,085. The data give the rock at the surface only: the dip of the beds under
it is for the painter to draw, and to say is drawn. A unit's `max_period` is its oldest, so a
unit that begins in the Triassic may reach into the Jurassic.
