<!-- Generated from examples/pictures/data-by-hand.toml. Edit that and not this, then run: PYTHONPATH=tests uv run python tests/golden/make_pictures.py -->

# Data by hand

<p class="on-github" data-search-exclude>Reading this on GitHub? The same page is on <a href="https://findlaywebb.github.io/pyntpot/pictures/data-by-hand/">the documentation site</a>, with search and a menu.</p>

Charts as they were drawn before there were machines to draw them: ruled in pen, tinted by brush and lettered by hand. The numbers are real, and each picture says where they come from.

## The march on Moscow

![A map on folded cream paper of the French army's march on Moscow in 1812, after Minard: a broad flesh-pink band goes east from the Niémen and thins, a black band comes home thinner still, and under it hangs a graph of the cold in pale blue](data-by-hand/march-on-moscow.webp)

*Painted by `examples/pictures/march_on_moscow.py`.*

A band is as wide as the men on it are many. The pink is a flat tint that `misfit` lets stray off its band, with `tint` and the side of a crayon rubbed over it along the way they marched, harder on some stretches than on others. The black is filled as with a brush that runs dry, and a pen goes round it. `ruled` makes the double rules overshoot, `redraw_line` shakes the rivers, and the title is `inscribe` in the copperplate face between pencil lines that were never quite rubbed out. The snow, the blue under the graph and the scale of 100.000 men are ours. Minard's scale of leagues is left out, because it does not agree with the distances on his own map. His note is given whole but for one clause, "à raison d'un millimètre pour dix mille hommes", a millimetre for ten thousand men, which would not be true at this size: three points stand where it was.

**Data.** Charles Joseph Minard, *Carte figurative des pertes successives en hommes de l'Armée Française dans la campagne de Russie 1812-1813*, Paris, 1869, in the public domain. The numbers of men and the temperatures are as transcribed in the R package [HistData](https://cran.r-project.org/package=HistData) (GPL). The places, their spelling and the numbers written on the bands were read off a scan of the plate, because the file's longitudes and latitudes lay the road home over the road out. Past the Bérésina the plate gives one number for the two corps together, and so does this.

## The causes of mortality

![Two circular diagrams on pale folded paper, after Florence Nightingale: twelve wedges each, one a month, in grained blue, pink and grey-brown, the blue of January 1855 far the largest, with the months lettered round them in block capitals](data-by-hand/causes-of-mortality.webp)

*Painted by `examples/pictures/causes_of_mortality.py`.*

A wedge's area is the death rate of its month, so its radius goes as the square root. Each colour is printed from its own stones: a flat tint and two crayons, the second sparser and darker, all three laid by `tint` and `misfit` a little out of register, so that a line of bare paper shows where two months should meet. The blue has no outline and stops where the crayon stops. The block capitals are single strokes as wide as a flat nib, and the title is cut twice, a hair apart, for the weight of a fat face. The ghost beside the fold is the page's own ink, set off when the book was shut.

**Data.** Florence Nightingale, *Diagram of the Causes of Mortality in the Army in the East*, 1858, in the public domain. The rates are as transcribed in the R package [HistData](https://cran.r-project.org/package=HistData) (GPL). Her notes are given in her words, as they are on the plate.

## The deaths about Broad Street

![A map of Soho on folded cream paper, after John Snow: hairline kerbs, letterspaced street names, and short black bars stacked back from the houses, one for each death from cholera. A brick-pink wash with a dotted edge lies about the pump in Broad Street and is darkest there](data-by-hand/broad-street.webp)

*Painted by `examples/pictures/broad_street.py`.*

Snow's map has no colour. The wash is ours, and it is worked out and not drawn by eye: inside the dotted line the pump in Broad Street is nearer on foot than any other, and `wash` lays another coat at 300, 200 and 100 yards from it. A walk is reckoned along the middle of the streets, the shortest way, from places three yards apart; the ground between a street and a door counts two and a half times over, because nobody walks through a house. A death is reckoned from the middle of its bar, and 367 of the 578 are inside the line. Courts with a way through that the map does not show are not known to it. The kerbs are one thin line round all the paving, thicker and thinner as a pen goes, and the names are single strokes in block capitals.

**Data.** John Snow, *On the Mode of Communication of Cholera*, second edition, 1855, in the public domain. The places of the deaths, the pumps and the streets are as transcribed in the R package [HistData](https://cran.r-project.org/package=HistData) (GPL). The kerbs, the names and the parish line were read off the [Wellcome Collection's](https://wellcomecollection.org/) scan of the map, and names are spelt as he spells them: CARSLISLE STREET, SAVILLE ROW and SHERRARD STREET are his. Where the file and the map disagree the map is followed: the pump in Hanover Square, which the file lacks, the place of the Broad Street pump, and the five deaths in the workhouse. The smallest yards, which the file has no streets for, are left out.

## Occupations of Black and white workers in Georgia

![Two fans on a worn buff board, one opening up for Black workers and one down for white workers from a single point, after W. E. B. Du Bois: crimson for farming fills most of both, with gold, blue, cream and brown wedges, streaked by the brush, and a key of five discs at the sides](data-by-hand/occupations.webp)

*Painted by `examples/pictures/occupations.py`.*

A per cent is 1.12 degrees in both fans. `brush_marks` in the family's kit lays each colour from the point outwards, in broad strokes and in the marks of single hairs, so the streaks crowd together at the point; thin paint is paler because the board shows through. `misfit` lets it miss its outline by a pixel or two. The title is in capitals whose corners are cut off straight, filled solid between two pencil lines that are still there. The figure for the thinnest wedge stands outside the arc, where the plate squeezes it in, and the pencil note at the foot is ours.

**Data.** Plate 27 of the charts W. E. B. Du Bois and his students at Atlanta University drew for the Paris Exposition of 1900, in the public domain. The plate is at the [Library of Congress](https://www.loc.gov/), among the photographs and charts assembled for the Paris Exposition. The numbers are the tables of the [#DuBoisChallenge](https://github.com/rfordatascience/tidytuesday/tree/main/data/2021/2021-02-16) (CC0), checked against the plate. The wording about people is ours, in today's language; the figures, the forms and the colours are theirs.

## Household and kitchen furniture owned by Black Georgians

![Six bars in pink, blue, brown, gold, cream and crimson on a worn buff board, after W. E. B. Du Bois. They start side by side at the top and are wound round clockwise, the longest nearly twice about, with the years and the dollars lettered at their start](data-by-hand/household-furniture.webp)

*Painted by `examples/pictures/household_furniture.py`.*

Each bar is as long as its dollars, measured along its middle, and too long for the board, so it is wound up: half circles on two centres in turn, as a draughtsman makes a spiral with a pair of compasses. The two centre lines are in pencil and nobody rubbed them out. `line_distances` gives every pixel its place along the bar and across it, so the brush runs the way the bar runs. The empty foot of the sheet is the plate's, and the pencil note there is ours.

**Data.** Plate 25 of the charts W. E. B. Du Bois and his students at Atlanta University drew for the Paris Exposition of 1900, in the public domain. The plate is at the [Library of Congress](https://www.loc.gov/), among the photographs and charts assembled for the Paris Exposition. The numbers are the tables of the [#DuBoisChallenge](https://github.com/rfordatascience/tidytuesday/tree/main/data/2021/2021-02-16) (CC0), checked against the plate. The wording about people is ours, in today's language; the figures, the forms and the colours are theirs.

## Black Georgians in the city and the country, 1890

![One long ribbon on a worn buff board, after W. E. B. Du Bois: a green bar, a short blue and a longer gold strip bend back and forth, and then a crimson strip many times as long runs down and rolls up into a coil](data-by-hand/city-and-rural.webp)

*Painted by `examples/pictures/city_and_rural.py`.*

One scale for the whole ribbon, a hundred people to a full-size pixel, near enough. The crimson has to be rolled up to fit, and how close its turns lie is worked out so that it ends when its length is spent. Each strip is cut off level at a bend and sits flat on the next. The colour is brushed along the ribbon, with `ruled` pencil lines through the middle of the coil. The pencil note at the foot is ours.

**Data.** Plate 11 of the charts W. E. B. Du Bois and his students at Atlanta University drew for the Paris Exposition of 1900, in the public domain. The plate is at the [Library of Congress](https://www.loc.gov/), among the photographs and charts assembled for the Paris Exposition. The numbers are the tables of the [#DuBoisChallenge](https://github.com/rfordatascience/tidytuesday/tree/main/data/2021/2021-02-16) (CC0), checked against the plate. The wording about people is ours, in today's language; the figures, the forms and the colours are theirs.

## The part of all household wealth held by Black households, the United States, 1989 to 2026

![A tall gold field on a worn buff board, headed in heavy square capitals, with a thin black band along its foot that is as thin in 2026 as it was in 1989, and a level red line about three times as high that is the Black share of the population](data-by-hand/wealth-by-race.webp)

*Painted by `examples/pictures/wealth_by_race.py`.*

`pyntpot.charts` lays the two colours, in its `GOUACHE` manner, and rules the years; the capitals and the broken board are the helper's. The field is all the wealth there is at every date, so the height of the band is a share: 4.0 per cent at the left, 3.7 at the right, and between 3.3 and 4.7 at every date. The whole is written along the foot, and it grew ninefold. The red line is a narrow ribbon of the helper's, at the Black share of the population on the same scale: 11.8 per cent at the left and 12.3 at the right. The band would reach it if Black households held as large a part of the wealth as Black people are of the people.

**Data.** The [Distributional Financial Accounts](https://www.federalreserve.gov/releases/z1/dataviz/dfa/index.html) of the Board of Governors of the Federal Reserve System, from September 1989 to September 2026, in the public domain. The names of the groups are the Board's. The dollars are those of each date, with nothing taken off for the rise in prices. The red line is from the [population estimates](https://www.census.gov/programs-surveys/popest.html) of the U.S. Census Bureau, from October 1989 to October 2026, in the public domain; those after July 2025 are its projections. It counts people and not households, and those who are Black and not Hispanic, because the survey behind the Board's accounts counts Hispanic households apart. With Black Hispanic people it would run from 12.2 to 13.6. It dips at 2000, when the census first let people give more than one race and those who did were counted apart. By the Board's own count, Black households are between 11 and 15 per cent of all households. At the last date Black households held 1.5 per cent of the shares and mutual funds and 13 per cent of the consumer debt. The manner is that of the charts W. E. B. Du Bois and his students at Atlanta University drew for Paris in 1900; the plate is ours, and copies none of theirs.

## The price of wheat, and wages, 1565 to 1821

![An engraved chart on old folded paper. Fifty-two yellow bars, shaded with ruled lines, give the price of wheat from 1565 to 1821 and climb steeply after 1790. Below them a red line of wages rises slowly over a blue wash, and twelve tinted boxes along the top give the reigns.](data-by-hand/wheat-and-wages.webp)

*Painted by `examples/pictures/wheat_and_wages.py`.*

After William Playfair, 1821. Every tone in the bars is a line ruled with `ink_lines` and a `Pen` that comes to a point. No two bars are ruled alike, and the lines stop short of the wages in one and run over them in the next. The colour is `wash` on a `misfit` of each shape, on a dry sheet so that its edge dries crisp; two or three neighbouring bars at a time have a thinner yellow. The red is one pull of a small brush, laid a little above the engraved line. The copper has left its mark in the paper, and the sheet has been folded once and has set off on itself.

**Data.** The price of a quarter of wheat in shillings and the week's wages of a good mechanic, as transcribed from Playfair's plate of 1821 in the R package [HistData](https://cran.r-project.org/package=HistData) (GPL). He gives no wages after 1810. The figures are facts from a work long out of copyright.

## The storm of the Royal Charter, 26 October 1859

![An old sea chart of the British Isles, folded in eight and stained by salt water. Blue lines of equal pressure ring eastern England, with a grey wash that darkens towards the middle. Small arrows show the wind, a red line follows the storm from Brittany to the North Sea, and a red cross on Ynys Môn marks the wreck.](data-by-hand/royal-charter-storm.webp)

*Painted by `examples/pictures/royal_charter_storm.py`.*

After the first weather charts, FitzRoy's and Galton's. The storm's grey is six thin washes laid one over another, each to its own line of pressure, so that every edge shows. The green of the shallows wanders off the coast in the open and runs straight through a channel too narrow to paint round. Each arrow is `arrow` with its feathers added by hand, and no arrow or figure is set on a name. The water is the last thing done: where it lay the ink has run a little, and it dried to a brown line with the dirt it carried.

**Data.** The pressure and the wind are from the 20th Century Reanalysis, version 3, of NOAA, CIRES and the US Department of Energy: a modern estimate from the barometers read at the time, and too smooth to show how hard it blew. Data provided by the NOAA PSL, Boulder, Colorado, USA, from their website at https://psl.noaa.gov; a US government data set, free to use. The coast is Natural Earth's, in the public domain, and the towns and the wreck are placed by Wikidata (CC0). The words are Charles Dickens's, from The Shipwreck in The Uncommercial Traveller, first printed in All the Year Round in January 1860.

## The heights of mountains and the lengths of rivers

![A large engraved plate, tinted by hand. Forty-nine mountains stand in rows from a sea along the foot, from Everest in pale blue at the back to two rows of green British hills in front. Thirty-seven rivers hang like ribbons from a sea along the top, the shortest at the left and the Nile, the longest, at the right. Each has its name and its height or length.](data-by-hand/heights-and-lengths.webp)

*Painted by `examples/pictures/heights_and_lengths.py`.*

After the comparative plates that atlases carried from the 1820s to the 1850s. Each mountain is a small solid of crests and faces, lit from the left and seen level, so that a summit stands at its own height by the scale. Its colour is one flat `wash` and two of shadow, with the snow left as paper and the foot lost in mist; `hatch` then runs lines down the slopes the way water would go, and stops short of the names. The rivers are one pull of a brush each, tinted by continent, with their banks and streams drawn over it.

**Data.** The heights and lengths are Wikidata's (CC0), as they stood on 27 December 2026. The length of a river depends on who measures it, and on which stream is called its source: here the Nile has 6,650 km and the Amazon 6,400, the CIA World Factbook gives the Amazon 6,436, and some surveys make it the longer of the two. Each river is the named river alone, so the Mississippi is without the Missouri. The shapes of the mountains, their snow and the bends of the rivers are made up, and a length is measured straight down the plate.

## The heights of 934 children against their parents', after Francis Galton, 1886

![A ruled lithograph plate: small sloping figures count the children at each height across and their parents' height up, crowding to 50 in the middle and thinning to ones at the edges. A pale blue ellipse leans over the crowded part. A red line through its middle, where the children stand, is steeper than a dashed one that shows them as tall as their parents](data-by-hand/hereditary-stature.webp)

*Painted by `examples/pictures/hereditary_stature.py`.*

After two plates of one paper: the tallies and the ellipse are Plate X's, and the two lines are Plate IX's, "Rate of Regression in Hereditary Stature". Galton smoothed his counts before he drew through the equal ones; these are the counts as they fall, each to the nearest inch. The middle, the slope of the red line and the ellipse with half the children in it are worked out by the script from the heights. It is made with `pyntpot.charts` in its `LITHOGRAPH` manner, with the counts as `Setting`s, each moved a little to stand clear of the ellipse and the lines; where one cannot, the line stops for it.

**Data.** The heights are from Galton's notebook of families, transcribed by Beverley Shipley in 2001 and taken here from the R package [HistData](https://cran.r-project.org/package=HistData) (GPL): the 934 children whose height is given as a number, of 205 families. He measured in inches, which are kept beside the centimetres. As he did, a daughter's height and a mother's are multiplied by 1.08, and the parents' is the mean of the two. For each centimetre that parents stand from the middle height their children stand 0.71 of one. Taking other families from the same book at random it comes to between 0.61 and 0.82, so the two thirds that Galton gave agrees with it. Galton also founded eugenics, which this figure does not support.

## A colour for every year

![A sheet of watercolour paper with sixteen rows of small painted dabs, twenty-five to a row, one for each year from 1659 to 2025. Cold years are blue, middling ones grey-green and ochre, warm ones red. The colours are mixed up together for three centuries, with most blue in the 1680s and 1690s, and the last two full rows turn red. Pencil notes ring 1740, the coldest, and 2025, the warmest. A key of ten dabs runs along the foot.](data-by-hand/colour-for-every-year.webp)

*Painted by `examples/pictures/colour_for_every_year.py`.*

A colourman's sample sheet. Every dab is one pull of a flat brush, mixed for its year from five pigments, and all of them go down in one `WetWash` on cold pressed paper, tilted a little: the colour gathers at the foot of each dab, the blues granulate, and two that touch run together. Some brushes were nearly dry, and some dabs had a drop of water or more paint let fall in them as they dried. The key is mixed and laid with the rest, so a year can be matched to it by eye. The guides and the notes are pencil.

**Data.** The Central England Temperature series (HadCET), from the Met Office Hadley Centre: the mean of each year's twelve months. Contains Met Office data under the Open Government Licence v3. 2026 is left out, because its December was not yet measured. Read back off the picture by its own key, half the years come within 0.06 degrees, nine in ten within 0.13, and the worst is 0.62 out; the key's two reddest dabs are nearly alike, so the hottest years cannot be told apart that way.

## The price of a house and a year's wages

![An engraved bar chart, tinted by hand, of the price of a house in England for each year from 1968 to 2025, under a strip of boxes naming the prime ministers. Each bar is yellow up to four years' wages and red beyond them, with one year's wages in Great Britain in blue along the foot. The red makes two small hills, about 1973 and 1989, that go away again, and then one after 2000 that stays. Over the peaks is written what the house cost in years' wages: 5.6, 5.8, 8.2 and 8.8, and 7.6 for 2025.](data-by-hand/house-and-wages.webp)

*Painted by `examples/pictures/house_and_wages.py`.*

After the plate of 1821 in which William Playfair set the price of wheat over a workman's wages, with prime ministers in the place of his monarchs. It is made with `pyntpot.charts`: the script is a list of the bars, the line, the grid, the axes and the words, and the copper plate's manner does the rest. It shades each bar with ruled lines, lets the colours miss their outlines, stops the grid at whatever stands before it and presses the plate's mark into the paper. The turn from yellow to red at four years' wages is ours and not Playfair's; from 1968 to 1998 a house averaged a little over that. The ministers' tints are no party's, and the first box and the last are open at one side because those terms run on past the chart.

**Data.** Contains HM Land Registry data © Crown copyright and database right 2026. Sources: Office for National Statistics; Bank of England. Licensed under the Open Government Licence v3.0. The price is England's, the UK House Price Index's average; the wage is Great Britain's, fifty-two weeks of average earnings, part-time work among them. Both are in the money of 2025 by the consumer prices index, whose first years, before 1988, are the Office for National Statistics' own estimate and good to about 4 per cent; the number of years' wages does not depend on it. The prime ministers' dates are from Wikidata (CC0).

## The trains between Paris and Lyon

![A ruled graph on folded cream paper, after Marey: the hours of one day run along it from four in the morning to midnight, and thirteen stations stand down each side from Paris to Lyon. Three hundred fine sloping lines cross it, one a train. Steep red ones run from edge to edge in about two hours, and gentler black ones, many of them short, crowd together at morning and evening near Dijon and Lyon](data-by-hand/paris-lyon-trains.webp)

*Painted by `examples/pictures/paris_lyon_trains.py`.*

A train is one line of `Lines` in `pyntpot.charts`, across a `Panel` that measures minutes one way and the old line's kilometres the other. Its slope is its speed, and a level step is a stop. The pen lands a little heavily and lifts away, so the dark end of a line is where the train starts. The grid is ruled in two pens, a pale one for every ten minutes and a firmer one for the hours and the stations, and stops short of the lettering. The folds were put in last, and have rubbed the ink a little.

**Data.** SNCF's [timetable](https://transport.data.gouv.fr/datasets/horaires-sncf) for its TGV, Intercités and TER trains, version of 26 December 2026, and its [list of stations](https://ressources.data.sncf.com/explore/dataset/liste-des-gares/). Contains timetable information from SNCF, made available under the [Open Database Licence](https://opendatacommons.org/licenses/odbl/1-0/) (ODbL). The day is Tuesday 12 January 2027. The thirteen stations are our choice, not Marey's. A line is straight from one call to the next, though most of the high-speed trains leave the old line soon after Paris for a shorter one of their own. Lyon's two stations share a line, and so do Paris's. Two trains coupled together are one line. Trains that are not in SNCF's timetable are missing.

## Deaths by month, March 2020 to February 2022

![A round diagram on old cream paper, after Florence Nightingale: twenty-four wedges, a month each, once round from the top. A broad pale tint is the deaths from other causes, and a dark blue-grey rim outside it those from COVID-19, deepest in April 2020 and from November 2020 to February 2021. A broken line marks the usual number of deaths. A column of italic at the left says how to read it.](data-by-hand/deaths-by-month.webp)

*Painted by `examples/pictures/deaths_by_month.py`.*

Drawn with `pyntpot.charts`: `Wedges` on a `Dial`, in a `LITHOGRAPH` manner. Nightingale's causes all start at the centre and lie over one another. Here they stand end to end, the other causes from the centre and COVID-19 outside them, so that what is seen of each tint is its number and the outer edge is every death. Laid over one another, 975 deaths a day would hide more than half of 1,793 and seem to be a part of them. The cost is that the outer tint is a band and not a wedge, so a wedge of 500 stands beside it for the eye to measure with. From July to September 2020 and from April to June 2021 that band is only 3 to 8 pixels wide at full size, little more than the line along its edge, and too thin to measure: read off the picture in two ways, April 2021 came to 11 deaths a day and to 22, and the figure is 23. One turn of 24 months, where she has two circles of twelve, puts each month opposite the same month a year later. The broken line is bare paper where it crosses the dark tint.

**Data.** Source: Office for National Statistics licensed under the [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/). The figures are from its [Monthly mortality analysis, December 2022](https://www.ons.gov.uk/peoplepopulationandcommunity/birthsdeathsandmarriages/deaths/datasets/monthlymortalityanalysisenglandandwales): every death in England and in Wales by the day it happened, and those of which COVID-19 was the underlying cause. The usual number is the mean of the same month in 2015 to 2019. They are numbers and not rates, and say nothing of why the other causes rose or fell.

## Windermere, and the days on which its sewage overflows ran

![A tall lithographed plan of Windermere on old folded paper, the lakes in pale blue with fine lines round the inside of their shores. Beside six places stand piles of short black bars, one bar for each day of 2025 on which a sewage overflow ran. The thickest pile, 115 bars, is at Hawkshead. Down the right side the same bars stand against their days: only seven from March to May, and a solid black in November and December.](data-by-hand/windermere-overflows.webp)

*Painted by `examples/pictures/windermere_overflows.py`.*

After the plan that John Snow had lithographed of the cholera round Broad Street in 1854, on which each death is a bar at its own door. The piles are `Tallies` of `pyntpot.charts`, five to a row, and each bar is then blacked in with three pulls of a narrow pen, because one pull of a broad one has round ends. The lines in the water are drawn at eight distances from the shore, wider apart and paler as they go out, and they stop where the lake's name stands. The blue is hand colour on a nearly dry sheet; it follows each beck from an overflow down to the lake, and misses its line a little.

**Data.** The days are counted from the start and stop times that the water company returns to the Environment Agency (https://www.data.gov.uk/dataset/39ba1e24-69ca-4031-badf-e02649b74a7b) and the overflows' places are from the annual returns (https://environment.data.gov.uk/dataset/21e15f12-0df8-4bfc-b763-45226c16a8ac). A bar is a day on which an overflow ran, for a minute or for all of it, and not an amount; what runs out is rain and sewage together. The bars were counted back off the finished picture: 53, 36, 54, 115, 32 and 74, which is 364 both on the map and by the day. The waters and the places are from the Ordnance Survey's open data. Contains Environment Agency information © Environment Agency and database right 2026. Contains OS data © Crown copyright and database right 2026. Licensed under the Open Government Licence v3.0.

## Electricity by cable, 2025

![A map of the British Isles and the coasts across the sea from them, on folded cream paper, after Minard. Broad red bands bring electricity into Great Britain: three from France, and one each from Norway, Denmark, Belgium and the Netherlands. Narrow blue bands beside them take some back, and three blue bands go west to Ireland and Northern Ireland. Each band has its figure on it, and a table in the corner adds them up.](data-by-hand/electricity-by-cable.webp)

*Painted by `examples/pictures/electricity_by_cable.py`.*

After the flow maps that Charles-Joseph Minard drew in the 1860s, and his map of English coal sent abroad in 1864 above all. It is one chart of `pyntpot.charts` in its `LITHOGRAPH` manner: a `FlowBand` for each way of each cable, as wide as its number and laid side by side on one path, with a `Key` drawn by the same rule. The land gives way, as his did. The Strait of Dover is at twice the scale of the rest and eases back to its true shape around it, the two cables that land at Folkestone are set apart, and the note on the map says so. The coast is left out under a band and round a word, as an engraver leaves it, and so are the shallows, which are level lines, each as long as a hand had patience for. Read back off the full-size picture, the thirteen wide bands are within a pixel of their numbers, which is 3 per cent at the worst, and four of the narrow ones within half a pixel. The other three are too thin to read, and the note says what stands for them.

**Data.** The flow in each cable for every half-hour of 2025, added up, from the National Energy System Operator's [historic demand data](https://www.neso.energy/data-portal/historic-demand-data/historic_demand_data_2025), under the [NESO Open Data Licence](https://www.neso.energy/data-portal/ngeso-open-licence). Supported by National Energy SO Open Data. The flows are measured at the British end. The coast is Natural Earth's, in the public domain, and the ends of the cables are placed by Wikidata (CC0).

## A geological section, Yr Wyddfa to London

![A long engraved section through the ground, tinted by hand, from the summit of Yr Wyddfa on the left to St Paul's on the right. The land is a jagged line, high in Wales and low toward London, with place names slanting up from it and small churches for the towns. Under it the beds of rock are bands of colour, each darkest along its foot. In the west blue-grey and violet beds are folded into basins about a broad arch of the oldest rock; east of that brown, grey, yellow, red, blue and green beds slope down to the right, one on another, to the clay under London.](data-by-hand/geological-section.webp)

*Painted by `examples/pictures/geological_section.py`.*

After William Smith, who put a small section from Snowdon to London on his map of 1815 and published a long one in 1817. The slanting names, the chequered height staff, the line at the level of the sea and the little St Paul's are his, and so is the way of colouring a bed, strongest along its foot, so that you see which lies on which. Only the ground and the rock at its surface are measured. The map gives no slopes, so what lies below is drawn by a rule and not surveyed: a point is in the oldest bed that comes up within reach of it along a slope chosen for the drawing, and no bed lies on a younger one. The survey's 39 kinds of rock are drawn as twenty beds and the necks of once molten rock, and a bed under half a kilometre wide is left out. Thirteen edges between beds, picked by eye off the finished sheet, are within 0.7 kilometres of the survey's. The title, the axes, the engraver's lines and the lettering are drawn with `pyntpot.charts`; `section_beds.py` works out the beds and tints them, and `section_lines.py` rules the lines in them.

**Data.** Contains British Geological Survey materials © UKRI 2026, from the BGS Geology 625k bedrock layer, under the Open Government Licence v3.0. The heights are from NASA's Shuttle Radar Topography Mission (public domain), which has the summit of Yr Wyddfa about 27 metres low; the figure written there is the surveyed one. The towns' places are from Wikidata (CC0).
