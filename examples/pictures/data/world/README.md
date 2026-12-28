# Data for maps of the world

The package carries the set itself, as `src/pyntpot/atlas/natural-earth.npz`, and it is not kept here twice. The scripts
beside this page make it from public sources in two steps: `make_outlines.py` writes `outlines.npz`, and `make_carried.py`
makes the set of that. They fetch nothing: download the sources into one folder, then run each as its first lines say. The
sources were downloaded on 27 December 2026, and on that day the two scripts gave the set that is carried, array for array.

## Countries, lakes, rivers, cities and names

Source: [Natural Earth](https://www.naturalearthdata.com/downloads/) at 1:10,000,000. Its countries and their parts are of
version 5.1.1, the populated places of 5.1.2, the borders and the seas of 5.1.0, and the rivers, lakes and regions of 5.0.0.
`outlines-small.npz` is the same from its 1:50,000,000 maps.

Licence: public domain. No credit is required; "Made with Natural Earth" is a courtesy.
`make_outlines.py` builds both, with `arcs.py`, `outline_words.py` and `disputed_places.py`; `make_carried.py` builds the
carried set, with `river_ways.py`.

| File | What it holds | Check |
| --- | --- | --- |
| `outlines.npz` | 258 countries and territories in 376 parts; 365 lakes, 1,062 lengths of river, 1,140 cities and 640 names of ranges, seas and islands. Each border is kept once, as an arc, and a country is a list of arcs, so neighbours always meet and a pen can draw each line once. `read_outlines.py` reads it, and says what the arrays are. | The area of a country differs from the source by 0.08 per cent at the median. Overlaps between neighbours come to 6 square kilometres in the world. |

Lines are moved by at most 1/950 of the length of the country they bound, and by 80 metres to 3.5
kilometres. The smallest islands are left out, so a group of them loses area: the Nicobars 13 per
cent, the Andamans 7. The upper Þjórsá in Iceland is called by another name in the source, and is
mended here.

### Cities and towns

There are 1,195 in the carried set. Every one is a row of Natural Earth's populated places: its name, its position, its
number of people and its rank are the source's, in the public domain, and none comes from anywhere else.

- 1,140 are those of rank 4 or better and every capital.
- 55 more are towns of Britain, Ireland and the Isle of Man, to rank 7 and past it where over 250,000 people live. Three go
  by the name that people use: Newcastle upon Tyne, Stoke-on-Trent and Hull. Perth in Scotland is left out, so that "Perth"
  is the one in Australia.

Mended by hand, each for a fault of the source:

- It has two called Niamey. The one at 7 degrees east is Maradi, as its row's own other names say.
- It marks Johannesburg, Abidjan, Yangon and Dar es Salaam as capitals beside, or in place of, Pretoria, Yamoussoukro,
  Naypyidaw and Dodoma, which are the capitals here.

`city_part` is the part of the map that a city stands on, so it goes with its ground when a part is counted in another
country. For three border towns, Leticia, Laredo and International Falls, the source's own country settles it, because a
border that has been simplified runs on the wrong side of them.

### Rivers

A line of the source may run either way, and a tributary ends on the middle of the river it joins. `river_ways.py` cuts each
river where another joins it and turns it to run down its stream, toward the mouth: a low end on the coast, or where there is
none the lowest end that there is. That gives 1,202 lengths. `river_above` is how many kilometres of river are above each, which
is what sets how wide it is drawn. Each has its English name, beside its own in `river_local`.

- 24 rivers that the source stops at the bank of a wide one, or at the shore of a lake, are carried on to the line in
  midstream by a straight stretch of 6 to 51 kilometres.
- Where a river parts, the arm that keeps its name is given four fifths of what is above it.
- The height of the ground is from NOAA's [ETOPO 2022](https://doi.org/10.25921/fd45-gt74), the surface at 60 seconds,
  [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/). It says which way a river runs and is not in the set.
- Three lengths still climb by over 60 metres: the Angara out of Lake Baikal, the Madison, and the Zambezi at a gorge. There
  it is the relief that is at fault.

### Whose borders

Natural Earth draws who holds the ground. The files keep that as `part_held`, and beside it
`part_country`, the country a part is counted in by default. The two differ for six parts, for one of
two reasons.

- The United Nations declared the change null or invalid: Crimea is counted in Ukraine ("having no
  validity", of the referendum, [General Assembly resolution 68/262](https://en.wikisource.org/wiki/United_Nations_General_Assembly_Resolution_68/262)); the Golan Heights in Syria ("null and void and
  without international legal effect", [Security Council resolution 497](https://avalon.law.yale.edu/20th_century/un497.asp)); East Jerusalem in Palestine ("null
  and void", of every measure altering the status of the city, [resolution 478](https://en.wikisource.org/wiki/United_Nations_Security_Council_Resolution_478), which counts
  Jerusalem among the territories occupied since June 1967); and Northern Cyprus, with the buffer zone, in Cyprus
  ("legally invalid", [resolution 541](https://en.wikisource.org/wiki/United_Nations_Security_Council_Resolution_541)).
- Western Sahara is whole and a country of its own, because it is among the 17 territories that the
  United Nations [lists as not governing themselves](https://documents.un.org/doc/undoc/gen/n25/186/95/pdf/n2518695.pdf) (A/80/23, paragraph 45 and chapter VIII). The part that Morocco
  holds is counted in Morocco only in `part_held`.

The resolutions say what is void, and not where a map should colour a place: that step is ours. The
lines of these parts are marked as disputed, but for Western Sahara's with Algeria and Mauritania, which Natural Earth calls
international boundaries. Neither array is a judgement on any claim. A picture shows the places so and needn't say it. `disputed_places.py` lists every such place and is where to
change one. `outlines-small.npz` has no part for East Jerusalem or the buffer zone: its source
draws the Old City in the West Bank, so that it is counted in Palestine by both arrays.

## Figures for every country

`make_figures.py` builds all three. A country is its three letters, as in `outlines.npz`.

| File | What it holds | Check |
| --- | --- | --- |
| `electricity.npz` | 209 countries (`iso3`, `name`) by 26 years, 2000 to 2025. `made`, in terawatt-hours, by nine ways (`way`); `total`; `net_imports`; `grams`, of carbon dioxide and its like for each kilowatt-hour made; `latest`, the last year known. Nothing is written as NaN. | The government's [Digest of UK Energy Statistics](https://assets.publishing.service.gov.uk/media/688a28656478525675739051/DUKES_2025_Chapter_5.pdf) has 293.6 terawatt-hours for 2025, 93.2 of them from gas, 86.4 from wind and 35.9 from the atom; here 293.7, 92.0, 86.4 and 36.4. |
| `refugees.npz` | 2,046 pairs of countries with a hundred people or more in 2025, `from_iso3` and `to_iso3`: `people` by pair, `year` and `kind` (refugees, asylum seekers, others in need of protection); `world`, everyone, by year and kind | At the end of 2025, 1,173,000 refugees from Ukraine in Germany and 972,000 in Poland; Eurostat's count of [Ukrainians under temporary protection](https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/migr_asytpsm?format=JSON&lang=EN&geo=DE&geo=PL&citizen=UA&sex=T&age=TOTAL&sinceTimePeriod=2025-12) that December is 1,215,000 and 966,000. |
| `people-by-country.npz` | `people` in 237 countries (`iso3`, `name`) in the middle of each year from 1950 to 2025 | 8,232 million in 2025. The World Bank has the same to the last person for most. It has a fifth fewer for Moldova, 15 per cent fewer for Albania and 12 for Togo. |

### Electricity

Source: Ember's [Yearly Electricity Data](https://ember-energy.org/data/yearly-electricity-data/), the release of December
2026, `release_generation_yearly_global.csv`. Licence: CC BY 4.0. **Credit**: "Data: Ember, Yearly Electricity Data, 2026,
CC BY 4.0".

95 countries have a figure for 2025 and 194 for 2024. Ukraine ends at 2022, and 14 small places at 2023. It is what is made
in a country and not what is used: `net_imports` is the difference. `grams` counts the whole life of a power station, so that
wind and sun are not nought. Ember
[estimates](https://files.ember-energy.org/public-downloads/ember_electricity_data_methodology.pdf) the latest year from
months where a country has not reported it. Guadeloupe, Martinique, Réunion and French Guiana are apart from France.

### Refugees

Source: UNHCR's [Refugee Population Statistics Database](https://www.unhcr.org/refugee-statistics), end of 2024 and of 2025,
by origin and asylum, its answers saved as `p1.json` and `p2.json`. Licence: CC BY 4.0. **Credit**: "UNHCR Refugee Population
Statistics Database, CC BY 4.0".

These are people living somewhere, counted once, and not people moving in a year. The table leaves out the Palestinian
refugees in the care of UNRWA, those who fled within their own country, and 1.4 million asylum seekers in the United States
whose country is not given; those last are in `world`.

### People

Source: the United Nations' [World Population Prospects 2024](https://population.un.org/wpp/downloads),
`WPP2024_TotalPopulationBySex.csv.gz`, its estimates to 2023 and its medium forecast for 2024 and 2025. Licence: CC BY 3.0
IGO. **Credit**: "United Nations, World Population Prospects 2024, CC BY 3.0 IGO".
