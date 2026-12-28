# Modern data for the pictures in the manner of nineteenth-century data graphics

Every file is derived from a public source by a `make_*.py` script beside it, and nothing in
them is invented. The scripts fetch nothing: download the sources into one folder, then run
`uv run --with openpyxl python examples/pictures/data/modern/make_NAME.py FOLDER`. All the
sources were downloaded on 27 December 2026.

A picture made from one of these files prints the credit given under **Credit**, on the picture
or beside it: the licences ask for it.

## The price of a house and a year's wages, after Playfair

Sources, in one folder:

- HM Land Registry's UK House Price Index,
  [`Average-prices-2026-10.csv`](https://www.gov.uk/government/statistical-data-sets/uk-house-price-index-data-downloads-october-2026).
- The Bank of England's [`a-millennium-of-macroeconomic-data-for-the-uk.xlsx`](https://www.bankofengland.co.uk/statistics/research-datasets),
  version 3.1, sheet A47, "Composite Average Weekly Earnings series".
- The Office for National Statistics' average weekly earnings, whole economy, total pay, series
  [KAB9](https://www.ons.gov.uk/employmentandlabourmarket/peopleinwork/earningsandworkinghours/timeseries/kab9/emp), saved as `kab9.csv`.
- The same office's [house price to workplace-based earnings ratio](https://www.ons.gov.uk/peoplepopulationandcommunity/housing/datasets/ratioofhousepricetoworkplacebasedearningslowerquartileandmedian),
  `aff1ratioofhousepricetoworkplacebasedearnings.xlsx`, tables 1a to 1c.
- Its consumer prices index, all items, series [D7BT](https://www.ons.gov.uk/economy/inflationandpriceindices/timeseries/d7bt/mm23),
  saved as `d7bt.csv`, and its [estimates of that index for 1949 to 1988](https://www.ons.gov.uk/economy/inflationandpriceindices/datasets/consumerpriceinflationhistoricaldatauk1950to1988),
  `publicationtablesdataset.xlsx`, table 6.
- [Wikidata](https://query.wikidata.org/), CC0: everyone who has held the office of prime minister
  (`P39`, `Q14211`), with the days they took it and left it, as `p`, `pLabel`, `s` and `e`, saved
  as `prime-ministers.json`.

Licence: the Open Government Licence v3 for all but the last. **Credit**: "Contains HM Land Registry
data © Crown copyright and database right 2026. Sources: Office for National Statistics; Bank of
England. Licensed under the Open Government Licence v3.0." `make_house_and_wages.py` builds it.

| File | What it holds | Check |
| --- | --- | --- |
| `house-and-wages.json` | `year` (58, 1968 to 2025); `price`, the average price of a house in England, in pounds; `wage_week` and `wage_year` (52 weeks), average earnings in Great Britain, in pounds; `years_of_wages`, the one over the other; `prices`, the level of consumer prices in the United Kingdom with 2025 as 1, so that a sum divided by it is in the money of 2025. `median`: `year` (29, 1997 to 2025), `price`, `pay` and `ratio`, the median house and the median full-time year's pay in England. `prime_ministers`: `name`, `start`, `end`, 14 terms. | The Office for National Statistics' own ratio, from other surveys, is 7.63 for 2025 and 7.84 for 2024: here 7.63 and 7.83. In 1997 it is 3.54 against 3.93. The years each prime minister served agree with [the government's list](https://www.gov.uk/government/history/past-prime-ministers). Prices: the Bank's workbook, sheet A47, has 0.345 for 1987 and 0.127 for 1975 on the same footing, against 0.345 and 0.129 here; for 1968 it has 0.062 against 0.065. |

The price is mixed and weighted so that a year's houses are like the last year's, and is not the
mean of what was paid; 1968 has only April to December. The wage is a mean over all employees,
part-time among them. From 2000 it is the monthly survey's; before that it is the Bank's long
series, brought down by 1.5 per cent so that the two agree in 2000. The two series are for Great
Britain, and the price for England.

`prices` is the consumer prices index from 1988. Before that it is the same office's estimates of
what the index would have been, brought to the index by the mean of the twelve months of 1988; the
office calls them indicative and does not count them among its accredited statistics. The retail
prices index, the older measure, rose faster and would make the pounds of 1968 worth half as much
again: 0.041.

## Sewage spills round Windermere, after Snow

Sources, in one folder:

- The Environment Agency's [Event Duration Monitoring annual returns](https://environment.data.gov.uk/dataset/21e15f12-0df8-4bfc-b763-45226c16a8ac),
  `EDM_2021_Storm_Overflow_Annual_Return.zip` to `EDM_2025_Storm_Overflow_Annual_Return.zip`.
- The same agency's [start and stop data](https://www.data.gov.uk/dataset/39ba1e24-69ca-4031-badf-e02649b74a7b),
  `2024 Detailed EDM Start-Stop Data.zip` and `2025 Detailed EDM Start-Stop Data.zip`.
- [Bathing water classifications 2025](https://www.gov.uk/government/publications/bathing-waters-in-england-compliance-reports/bathing-water-classifications-2025),
  the page saved as `bathing-water-classifications-2025.html`.
- Ordnance Survey's [open data](https://osdatahub.os.uk/downloads/open), October 2026: OS Open Rivers
  as a geopackage (`oprvrs_gpkg_gb.zip`), OS OpenMap Local as shapefiles for squares SD and NY
  (`opmplc_essh_sd.zip`, `opmplc_essh_ny.zip`), and OS Open Names (`opname_csv_gb.zip`).

Licence: the Open Government Licence v3 for all of them. **Credit**: "Contains Environment Agency
information © Environment Agency and database right 2026. Contains OS data © Crown copyright and
database right 2026. Licensed under the Open Government Licence v3.0." `make_windermere.py` builds
it with `windermere_water.py`, and needs
`uv run --with openpyxl --with pyshp --with shapely`.

| File | What it holds | Check |
| --- | --- | --- |
| `windermere.npz` | Places are kilometres east and north on the National Grid. The six storm overflows whose water reaches the lake: `site`, `site_permit`, `site_at`, `site_kind`, `site_water` (what each runs into). `year` (2021 to 2025) with `spills`, `hours` and `share` (per cent of the year monitored), each 5 by 6; Ambleside was not monitored in 2021 and is NaN. `day_hours_2025` (6 by 365) and `day_hours_2024` (6 by 366), the hours each ran on each day, and `starts_2025`, `starts_2024`. `river` with `river_start`, `river_name` and `river_lake` (true where the line runs through a lake): 506 reaches, all that drains to the lake. `shore` with `shore_start`, `shore_lake` (which water) and `shore_island`; `lake`, the name of each of the 25 waters, Windermere first, empty where the map gives none; Grasmere and Rydal Water are one, joined by the Rothay. `place`, `place_kind`, `place_at`, 23. `bathing` and `bathing_class`, the lake's four bathing waters. | 2023 comes to 491 spills and 8,787 hours, the figures [a law firm published](https://www.leighday.co.uk/news/blog/2024-blogs/lake-windermere-united-utilities-proposed-investment-to-tackle-sewage-pollution/) from the same returns, and 2024 to 6,327 hours, as campaigners reckoned from the company's own records. The hours of each day add up to the annual return at all six sites in both years, within a minute. |

A spill is counted as the agency counts it: the first 12 hours of running are one, and each 24
hours after that one more. So `spills` is near to the number of days on which a site ran, and
neither is the number of times it started, which at Grasmere in 2025 is 1,260. In 2025 the six
have 373 spills by that count, and 364 of what a map would draw as a bar each: one site, one day
(474 in 2024). An overflow runs when rain fills the sewer, and what comes out is sewage and rain
together. The data give the time, not the volume, and are the company's own, not verified by the
agency. No position is given for the bathing waters.

## Electricity by cable, in and out of Great Britain, 2025, after Minard

Sources, in one folder:

- The National Energy System Operator's [historic demand data for 2025](https://www.neso.energy/data-portal/historic-demand-data/historic_demand_data_2025),
  `demanddata_2025.csv`: the flow in each cable for every half-hour, in megawatts, positive when it
  comes in.
- [Wikidata](https://query.wikidata.org/), CC0: the coordinates (`P625`) of the 21 things numbered in
  the script, as `i` and `c`, saved as `landings.json`.

Which places those are is from the articles on each cable in the English Wikipedia, and for the
Danish cable from [its owners](https://www.viking-link.com/cables/onshore-work) and
[its installers](https://afry.com/en/project/viking-link-world%27s-longest-electrical-connection).

Licence: the [NESO Open Data Licence](https://www.neso.energy/data-portal/ngeso-open-licence).
**Credit**, in these words: "Supported by National Energy SO Open Data". `make_cables.py` builds it
and needs nothing beyond this project.

| File | What it holds | Check |
| --- | --- | --- |
| `cables.npz` | Ten cables: `cable`, `country` (at the far end), `gb_end`, `gb_at`, `far_end`, `far_at` (longitude, latitude); `imports` and `exports`, gigawatt-hours in the year, and `month_imports` and `month_exports`, 10 by 12; `greatest_import` and `greatest_export` in megawatts; `share_importing`, the part of the year in which it brought electricity in. `fjord_at`, a point in the Hylsfjord, up which the cable to Norway goes to reach Kvilldal. | The government's [Digest of UK Energy Statistics, table 5.13](https://www.gov.uk/government/statistics/electricity-chapter-5-digest-of-united-kingdom-energy-statistics-dukes) has the same figures for 2025 by country, to the gigawatt-hour: France 22,620 in and 684 out, Ireland 345 in and 4,845 out, Norway 9,430 in and 469 out. It is reckoned from the same half-hours. |

In all 43,943 gigawatt-hours came in and 14,804 went out. The flows are at the British end and take
in both ways within the year, so a cable can have much of each. Moyle joins two parts of the
United Kingdom. A place is where the cable meets the sea, or the town or headland nearest to it,
except these: Auchencrosh and Ballycronan More are the stations at the ends of Moyle, a few
kilometres from the shore; ElecLink goes through the Channel Tunnel between its two stations; and
Kvilldal is the power station at the end of the fjord. The coast to draw them on is in
[`../history/coast.npz`](../history/README.md), which ends at 12 degrees east.

## Deaths by month, England and Wales, March 2020 to February 2022, after Nightingale

Source: the Office for National Statistics' [Monthly mortality analysis, December 2022](https://www.ons.gov.uk/peoplepopulationandcommunity/birthsdeathsandmarriages/deaths/datasets/monthlymortalityanalysisenglandandwales),
`monthlymortalityanalysisdec2022.xlsx`, sheets 16a and 16b, which give every day's deaths in
England and in Wales.

Licence: the Open Government Licence v3. **Credit**: "Source: Office for National Statistics
licensed under the Open Government Licence v3.0." `make_deaths.py` builds it.

| File | What it holds | Check |
| --- | --- | --- |
| `deaths-by-month.json` | 24 months: `month`, `year`, `days` (in the month), `covid` (deaths of which COVID-19 was the underlying cause), `other` (all others) and `usual` (the mean of the same month in 2015 to 2019). | The same workbook counts deaths by the day they were registered too, and for 2020 has 73,681 due to COVID-19 of 607,099; the office's [article on that year](https://www.ons.gov.uk/peoplepopulationandcommunity/birthsdeathsandmarriages/deaths/articles/deathsregisteredduetocovid19/2020) has 73,766 of 607,922. Over the 24 months the two ways of counting give 148,529 and 147,446 due to COVID-19. |

A death is put in the month in which the person died, not that in which it was registered. People
who lived elsewhere are left out. The usual figure is that of 2015 to 2019 in every month, as the
office gives it for 2020 and 2021; for 2022 the office itself changed to a mean that takes in
2021, whose January was far from usual, so for January and February 2022 the earlier mean is kept.
The figures are numbers and not rates. A wedge drawn with its area as the deaths in a day (the
month's deaths over `days`) keeps February from looking slight. Nightingale's wedges all start at
the middle and lie one over another; a reader must be told whether these do.

## Wealth by race, the United States, 1989 to 2026, after Du Bois

Source: the Board of Governors of the Federal Reserve System's
[Distributional Financial Accounts](https://www.federalreserve.gov/releases/z1/dataviz/dfa/index.html),
[`dfa.zip`](https://www.federalreserve.gov/releases/z1/dataviz/download/zips/dfa.zip), the table
`dfa-race-levels.csv`.

Licence: public domain, with a request to cite the Board. **Credit**: "Source: Board of Governors
of the Federal Reserve System, Distributional Financial Accounts." `make_wealth.py` builds it and
needs nothing beyond this project.

| File | What it holds | Check |
| --- | --- | --- |
| `wealth-by-race.json` | `quarter`, 149, from 1989 Q3 to 2026 Q3. For each of `net_worth`, `real_estate`, `shares` (corporate equities and mutual funds), `business`, `consumer_durables`, `mortgages` and `consumer_credit`: the part held by `White`, `Black`, `Hispanic` and `Other` households, per cent, and `total_billions`, the whole in billions of dollars of the day. | The Board's own table of shares, printed to one place, agrees with these in every quarter for the net worth and the consumer credit of Black households. This checks the table against its own source only. |

The names of the groups are the Board's own. This file does not say how many households are in each,
so a picture made from it alone can show how the whole is shared but not what a household has. The
Board's count of them is in another table of the same download, `dfa-race-levels-detail.csv`, under
`Household count`. The last quarters are revised from time to time.

## Black people in the population, the United States, 1989 to 2026

It goes with the wealth above. Source: the United States Census Bureau's
[population estimates](https://www.census.gov/programs-surveys/popest.html), of the people resident in the country, in one
folder. All are under `https://www2.census.gov/programs-surveys/popest/`, and were downloaded on 28 December 2026:

| Dates | Files |
| --- | --- |
| October 1989 | `datasets/1980-1990/national/asrh/e8990rqi.zip` |
| July 1990 to 1999 | `tables/1990-2000/intercensal/st-co/stch-icen1990.txt` to `stch-icen1999.txt`, by county |
| April 2000, and July 2000 to 2009 | `datasets/2000-2010/intercensal/national/us-est00int-alldata.csv` |
| July 2010 to 2019 | `datasets/2010-2020/intercensal/state/asrh/sc-est2020int-alldata6.csv`, by state |
| July 2020 to 2026, and October 2026 | `datasets/2020-2025/national/asrh/nc-est2025-alldata-r-file01.csv` to `-file14.csv` |

Licence: public domain, as the work of the United States government. **Credit**: "Population: U.S. Census
Bureau." `make_black_population.py` builds it and needs nothing beyond this project.

| File | What it holds | Check |
| --- | --- | --- |
| `black-population.json` | `date`, 40, as years and parts of a year. For each: `people`, everybody; `black`; and `black_not_hispanic`, those of them who are not Hispanic. | Two decades' files both have April and July 2010, and their shares agree within 0.01 of a point. |

- **Which of the two to use.** The survey behind the Board's accounts counts Hispanic families apart, and those who
  give more than one race with "other". `black_not_hispanic` is the group that matches its Black households.
- **2000 is a seam.** Until then everybody was counted under one race. From April 2000 `black` is those who gave that
  race alone, and the share falls by a quarter of a point that is not a change in the people.
- The dates after July 2025 are the Bureau's projections.

## The trains between Paris and Lyon on one day, after Marey

Marey printed in 1885 a graph of the trains from Paris to Lyon: the stations ruled across the
page, spaced as they are on the ground, the hours along it, and each train a sloping line, the
steeper the faster. These are thirteen stations on that line, on Tuesday 12 January 2027; they were
not checked against the stations he ruled.

Sources, in one folder:

- SNCF's [timetable for its TGV, Intercités and TER trains](https://transport.data.gouv.fr/datasets/horaires-sncf),
  `Export_OpenData_SNCF_GTFS_NewTripId.zip`, version of 26 December 2026.
- SNCF's [list of stations](https://ressources.data.sncf.com/explore/dataset/liste-des-gares/), asked
  for line 830000 a hundred at a time, and saved as `gares-1.json` and `gares-2.json`.

Licence: the [Open Database Licence](https://opendatacommons.org/licenses/odbl/1-0/) for both.
`paris-lyon-trains.json` is drawn from those databases and is under the same licence, whatever the
licence of the rest of this repository: `LICENSE-sncf-timetable` beside it says so, and stays with
it. **Credit**: "Contains timetable information from SNCF, made available under the Open Database
Licence (ODbL)." `make_trains.py` builds it and needs nothing beyond this project.

| File | What it holds | Check |
| --- | --- | --- |
| `paris-lyon-trains.json` | `day`; `station` (13, Paris to Lyon by Dijon) and `km`, its post on the old line; `trains`, 311, by the time of the first call: `number`, `service` and `calls`, each a station's index and the minutes from midnight at which the train arrives and leaves. After 1,440 it is the next day. | [An agent's timetable](https://www.omio.com/trains/paris/lyon) has one leave Paris at 15:00 and reach Lyon Part-Dieu in 1 hour 56 minutes, as train 6619 does here; it was read in a search result and may be for another day. Every train's times run forward, and its stations run one way along the line. |

The 311 are SNCF's trains, by number, that call at two or more of the thirteen, coaches left out.
Three pairs of numbers have the same times between Paris and Lyon and are taken to be one train
each, coupled together, so a graph has 308 lines. Of the 311, 82 are high-speed trains, 52 go the
whole way, and most are local. Trains of other companies are not in SNCF's timetable, and one that
runs through Lyon without calling is not here. The fast trains leave the old line soon after Paris
for one of their own, which is shorter by way of Le Creusot, so between two calls the straight
line is the graph's and not the ground's. Paris stands for the Gare de Lyon and Bercy, and Lyon
for Perrache and Part-Dieu, both at the post of Perrache.
