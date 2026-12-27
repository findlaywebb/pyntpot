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

## The deaths about Broad Street

![A map of Soho on folded cream paper, after John Snow: hairline kerbs, letterspaced street names, and short black bars stacked back from the houses, one for each death from cholera. A brick-pink wash with a dotted edge lies about the pump in Broad Street and is darkest there](data-by-hand/broad-street.webp)

*Painted by `examples/pictures/broad_street.py`.*

Snow's map has no colour. The wash is ours, and it is worked out and not drawn by eye: inside the dotted line the pump in Broad Street is nearer on foot than any other, and `wash` lays another coat at 300, 200 and 100 yards from it. A walk is reckoned along the middle of the streets, the shortest way, from places three yards apart; the ground between a street and a door counts two and a half times over, because nobody walks through a house. A death is reckoned from the middle of its bar, and 367 of the 578 are inside the line. Courts with a way through that the map does not show are not known to it. The kerbs are one thin line round all the paving, thicker and thinner as a pen goes, and the names are single strokes in block capitals.

**Data.** John Snow, *On the Mode of Communication of Cholera*, second edition, 1855, in the public domain. The places of the deaths, the pumps and the streets are as transcribed in the R package [HistData](https://cran.r-project.org/package=HistData) (GPL). The kerbs, the names and the parish line were read off the [Wellcome Collection's](https://wellcomecollection.org/) scan of the map, and names are spelt as he spells them: CARSLISLE STREET, SAVILLE ROW and SHERRARD STREET are his. Where the file and the map disagree the map is followed: the pump in Hanover Square, which the file lacks, the place of the Broad Street pump, and the five deaths in the workhouse. The smallest yards, which the file has no streets for, are left out.

## The price of wheat, and wages, 1565 to 1821

![An engraved chart on old folded paper. Fifty-two yellow bars, shaded with ruled lines, give the price of wheat from 1565 to 1821 and climb steeply after 1790. Below them a red line of wages rises slowly over a blue wash, and twelve tinted boxes along the top give the reigns.](data-by-hand/wheat-and-wages.webp)

*Painted by `examples/pictures/wheat_and_wages.py`.*

After William Playfair, 1821. Every tone in the bars is a line ruled with `ink_lines` and a `Pen` that comes to a point. No two bars are ruled alike, and the lines stop short of the wages in one and run over them in the next. The colour is `wash` on a `misfit` of each shape, on a dry sheet so that its edge dries crisp; two or three neighbouring bars at a time have a thinner yellow. The red is one pull of a small brush, laid a little above the engraved line. The copper has left its mark in the paper, and the sheet has been folded once and has set off on itself.

**Data.** The price of a quarter of wheat in shillings and the week's wages of a good mechanic, as transcribed in the HistData package from Playfair's plate of 1821. He gives no wages after 1810. The figures are facts from a work long out of copyright.
