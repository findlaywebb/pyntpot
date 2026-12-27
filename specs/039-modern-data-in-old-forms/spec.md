# 039: Modern data in old forms

This feature was asked for in the middle of the work on the gallery and was built straight from the request, so it had no spec and no
plan. This file was written afterwards, by someone who painted none of the plates, and the plates were then checked against it. The
request, in the user's words: "I like the historical data viz, let's also take those styles but find modern novel data too."

It follows specs 034 (data by hand), whose manner these plates take, and 038 (charts), whose package they are drawn with.

## Problem

The gallery's charts after Playfair, Minard, Nightingale, Snow and Du Bois draw their own old numbers again. That shows what the pens and
the tints are for, and not what the forms are for. A good form should carry figures that its maker never saw. When it does, a reader
takes the plate for news, and will ask of it what they ask of any chart: is it true, whose figures are they, and what do they leave out?

## The plates

| Script | Plate | After |
| --- | --- | --- |
| `house_and_wages.py` | The price of a house in England and a year's wages, 1968 to 2025 | Playfair, 1821 |
| `paris_lyon_trains.py` | Every train between Paris and Lyon on 12 January 2027 | Marey, 1885 |
| `deaths_by_month.py` | Deaths in England and Wales by month, March 2020 to February 2022 | Nightingale, 1858 |
| `windermere_overflows.py` | The days of 2025 on which sewage overflows ran into Windermere and its becks | Snow, 1854 |
| `electricity_by_cable.py` | Electricity in and out of Great Britain by cable, 2025 | Minard, 1864 |
| `wealth_by_race.py` | The part of all household wealth held by Black households, the United States, 1989 to 2026 | Du Bois, 1900 |
| `other_suns.py` | The fourteen stars known to have six planets or more, and the Sun | printed schemes of the eighteenth century |
| `hereditary_stature.py` | The heights of 934 children against their parents' | Galton, 1886 |

The eighth is Galton's own old data, checked again and not only copied. The family of the other suns is `astronomy` and its letter in spec 033 is A13; the
rest are in `data-by-hand`.

## Acceptance criteria

- [x] The figures of the first seven are of our own time, and come from the body that keeps them.
- [x] Every number drawn or written is the source's, or is worked out from it in a way that the plate or its entry gives.
- [x] Marks are read back off the finished plate and agree with the file, and the errors are in the table below, the worst included.
- [ ] Where a mark is too thin to be measured, the plate gives its figure or says so.
      Met by seven. `deaths_by_month` has six rims of COVID-19 under 10 pixels wide, July to September 2020 and April to June 2021, and the worst
      of them reads 11 deaths a day where the file has 23. Neither the plate nor the entry says that they are too thin.
- [ ] The credit that the source asks for is printed on the plate in its own words, and the entry names the licence or says that there is none.
      Met by six. `other_suns` prints the archive's name and leaves the sentence that the archive asks for to its entry.
      `hereditary_stature` prints Galton's paper and not where the numbers come from, and its entry names the package HistData without its
      licence, the GPL, which the entries of the older plates after Minard, Nightingale and Snow do give.
- [ ] What the plate says in words is true of the figures.
      Met by six. The title of `house_and_wages` says "a Year's Wages in England", and the wage is Great Britain's, as its entry says.
      `electricity_by_cable` says that with the Netherlands "the year was all but a draw", and 2,910 gigawatt-hours came in where 2,469
      went out, which is 15% fewer.
- [x] What the figures cannot say is said, on the plate or in its entry: that deaths are numbers and not rates, that a day of overflow is not an
      amount, that a share of wealth does not say how many share it, that families of planets are found where they are easiest to see.
- [ ] The plate says of what date its figures are.
      Met by seven. `other_suns` counts 1,084 stars and fourteen families in an archive that keeps growing, and neither the plate nor its
      entry says on what day they were counted.
- [x] One idea a plate. A reader can say in a sentence what it shows, and nothing is on it that belongs to another chart.
- [x] The plate or its entry names the old work that it is after, and says where it departs from it.
- [x] It is drawn with `pyntpot.charts`. What the package lacks is the script's own.
- [x] People are named in today's language.
- [x] Galton's rule is found again from the families' heights and not taken from his paper. The slope is 0.71, between 0.61 and
      0.82 when other families are drawn from the same book, and his two thirds is inside that.
- [x] Each is in the gallery within the budgets of ADR 0115, with its alt text and how it was painted, and has its pin.

## Values read back

| Plate | What was read | Agreement |
| --- | --- | --- |
| House and wages | six prices and three years' wages | within 500 pounds |
| Paris to Lyon | 171 places where a train's line crosses a level alone, on the committed file | half within 0.4 of a minute, nine in ten within 1.1, the worst 2.0 |
| Deaths by month | all deaths and all other causes, 24 months | within 1% in 22; the other two could not be read |
| Deaths by month | COVID-19, the 18 months whose rim is 10 pixels or more | within 7 deaths a day; the worst share is 6.3%, 83 for 78, in February 2022 |
| Deaths by month | COVID-19, the six months whose rim is less | the worst is 11 for 23, in April 2021 |
| Windermere | every bar, on the map and by the day | 53, 36, 54, 115, 32 and 74: 364, exactly |
| Electricity by cable | thirteen wide bands and four narrow ones | the wide within 3%, the narrow within half a pixel; three more are too thin, and the plate says so |
| Wealth by race | the band at all 149 dates | within 0.11 of a point |
| Other suns | five distances and four widths | the distances within 0.6%, the widths within 1.6%; they are in the table of spec 033 |
| Heights | the slope of the children's line | 0.712 for 0.713 |

The trains were read in the audit of December 2026, because no reading of them had been kept. The others are their painters' readings, from
the messages of the commits that brought each plate.

## Out of scope

- A chart that keeps itself up to date. Each plate is of its date.
- Changes to `pyntpot.charts`, which are spec 038's.
- Homes by ethnic group, whose figures were gathered for a plate after Du Bois. It was not painted, because the user asked for no more new
  pictures, and the data file has been taken out.
