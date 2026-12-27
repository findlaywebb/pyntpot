<!-- Generated from examples/pictures/data-by-hand.toml. Edit that and not this, then run: PYTHONPATH=tests uv run python tests/golden/make_pictures.py -->

# Data by hand

Charts as they were drawn before there were machines to draw them: ruled in pen, tinted by brush and lettered by hand. The numbers are real, and each picture says where they come from.

## The march on Moscow

![A map on folded cream paper of the French army's march on Moscow in 1812, after Minard: a broad flesh-pink band goes east from the Niémen and thins, a black band comes home thinner still, and under it hangs a graph of the cold in pale blue](data-by-hand/march-on-moscow.webp)

*Painted by `examples/pictures/march_on_moscow.py`.*

A band is as wide as the men on it are many. The pink is a flat tint that `misfit` lets stray off its band, with `tint` and the side of a crayon rubbed over it along the way they marched, harder on some stretches than on others. The black is filled as with a brush that runs dry, and a pen goes round it. `ruled` makes the double rules overshoot, `redraw_line` shakes the rivers, and the title is `inscribe` in the copperplate face between pencil lines that were never quite rubbed out. The snow, the blue under the graph and the scale of 100.000 men are ours. Minard's scale of leagues is left out, because it does not agree with the distances on his own map.

**Data.** Charles Joseph Minard, *Carte figurative des pertes successives en hommes de l'Armée Française dans la campagne de Russie 1812-1813*, Paris, 1869, in the public domain. The numbers of men and the temperatures are as transcribed in the R package [HistData](https://cran.r-project.org/package=HistData) (GPL). The places, their spelling and the numbers written on the bands were read off a scan of the plate, because the file's longitudes and latitudes lay the road home over the road out. Past the Bérésina the plate gives one number for the two corps together, and so does this.

## The causes of mortality

![Two circular diagrams on pale folded paper, after Florence Nightingale: twelve wedges each, one a month, in grained blue, pink and grey-brown, the blue of January 1855 far the largest, with the months lettered round them in block capitals](data-by-hand/causes-of-mortality.webp)

*Painted by `examples/pictures/causes_of_mortality.py`.*

A wedge's area is the death rate of its month, so its radius goes as the square root. Each colour is printed from its own stones: a flat tint and two crayons, the second sparser and darker, all three laid by `tint` and `misfit` a little out of register, so that a line of bare paper shows where two months should meet. The blue has no outline and stops where the crayon stops. The block capitals are single strokes as wide as a flat nib, and the title is cut twice, a hair apart, for the weight of a fat face. The ghost beside the fold is the page's own ink, set off when the book was shut.

**Data.** Florence Nightingale, *Diagram of the Causes of Mortality in the Army in the East*, 1858, in the public domain. The rates are as transcribed in the R package [HistData](https://cran.r-project.org/package=HistData) (GPL). Her notes are given in her words, as they are on the plate.

## The price of wheat, and wages, 1565 to 1821

![An engraved chart on old folded paper. Fifty-two yellow bars, shaded with ruled lines, give the price of wheat from 1565 to 1821 and climb steeply after 1790. Below them a red line of wages rises slowly over a blue wash, and twelve tinted boxes along the top give the reigns.](data-by-hand/wheat-and-wages.webp)

*Painted by `examples/pictures/wheat_and_wages.py`.*

After William Playfair, 1821. Every tone in the bars is a line ruled with `ink_lines` and a `Pen` that comes to a point. No two bars are ruled alike, and the lines stop short of the wages in one and run over them in the next. The colour is `wash` on a `misfit` of each shape, on a dry sheet so that its edge dries crisp; two or three neighbouring bars at a time have a thinner yellow. The red is one pull of a small brush, laid a little above the engraved line. The copper has left its mark in the paper, and the sheet has been folded once and has set off on itself.

**Data.** The price of a quarter of wheat in shillings and the week's wages of a good mechanic, as transcribed in the HistData package from Playfair's plate of 1821. He gives no wages after 1810. The figures are facts from a work long out of copyright.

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

## A colour for every year

![A sheet of watercolour paper with sixteen rows of small painted dabs, twenty-five to a row, one for each year from 1659 to 2025. Cold years are blue, middling ones grey-green and ochre, warm ones red. The colours are mixed up together for three centuries, with most blue in the 1680s and 1690s, and the last two full rows turn red. Pencil notes ring 1740, the coldest, and 2025, the warmest. A key of ten dabs runs along the foot.](data-by-hand/colour-for-every-year.webp)

*Painted by `examples/pictures/colour_for_every_year.py`.*

A colourman's sample sheet. Every dab is one pull of a flat brush, mixed for its year from five pigments, and all of them go down in one `WetWash` on cold pressed paper, tilted a little: the colour gathers at the foot of each dab, the blues granulate, and two that touch run together. Some brushes were nearly dry, and some dabs had a drop of water or more paint let fall in them as they dried. The key is mixed and laid with the rest, so a year can be matched to it by eye. The guides and the notes are pencil.

**Data.** The Central England Temperature series (HadCET), from the Met Office Hadley Centre: the mean of each year's twelve months. Contains Met Office data under the Open Government Licence v3. 2026 is left out, because its December was not yet measured. Read back off the picture by its own key, half the years come within 0.06 degrees, nine in ten within 0.13, and the worst is 0.62 out; the key's two reddest dabs are nearly alike, so the hottest years cannot be told apart that way.
