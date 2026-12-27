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
- [Wikidata](https://query.wikidata.org/), CC0: everyone who has held the office of prime minister
  (`P39`, `Q14211`), with the days they took it and left it, as `p`, `pLabel`, `s` and `e`, saved
  as `prime-ministers.json`.

Licence: the Open Government Licence v3 for the first four. **Credit**: "Contains HM Land Registry
data © Crown copyright and database right 2026. Sources: Office for National Statistics; Bank of
England. Licensed under the Open Government Licence v3.0." `make_house_and_wages.py` builds it.

| File | What it holds | Check |
| --- | --- | --- |
| `house-and-wages.json` | `year` (58, 1968 to 2025); `price`, the average price of a house in England, in pounds; `wage_week` and `wage_year` (52 weeks), average earnings in Great Britain, in pounds; `years_of_wages`, the one over the other. `median`: `year` (29, 1997 to 2025), `price`, `pay` and `ratio`, the median house and the median full-time year's pay in England. `prime_ministers`: `name`, `start`, `end`, 14 terms. | The Office for National Statistics' own ratio, from other surveys, is 7.63 for 2025 and 7.84 for 2024: here 7.63 and 7.83. In 1997 it is 3.54 against 3.93. The years each prime minister served agree with [the government's list](https://www.gov.uk/government/history/past-prime-ministers). |

The price is mixed and weighted so that a year's houses are like the last year's, and is not the
mean of what was paid; 1968 has only April to December. The wage is a mean over all employees,
part-time among them. From 2000 it is the monthly survey's; before that it is the Bank's long
series, brought down by 1.5 per cent so that the two agree in 2000. The two series are for Great
Britain, and the price for England.
