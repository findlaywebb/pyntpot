<!-- Generated from examples/pictures/atlas.toml. Edit that and not this, then run: PYTHONPATH=tests uv run python tests/golden/make_pictures.py -->

# Atlas

<p class="on-github" data-search-exclude>Reading this on GitHub? The same page is on <a href="https://findlaywebb.github.io/pyntpot/pictures/atlas/">the documentation site</a>, with search and a menu.</p>

The Earth, its continents and its countries, painted with `pyntpot.atlas`: some for the look of the land alone, and some to show a figure for every country.

## The Earth from above the Sahara

![The whole Earth in watercolour on cream paper, seen from over the Sahara. Africa and Europe face us in ochre, brown and green, their coasts lost in places where wet green ran into a blue sea that darkens with its depth, and Greenland is bare paper. A thin rim of white paper runs round the globe. Behind its lit upper left side is a crescent of grey-blue night, soft and cloudy at its edge, and its lower right side falls into shadow. In pencil at the foot: From above the Sahara, 20° N 15° E](atlas/earth-above-sahara.webp)

*Painted by `examples/pictures/earth_above_sahara.py`.*

`MapPanel.globe` sets the globe under the brush, so that every cell of the paper knows its longitude and latitude, and the paint asks two surveys what is there. The land and the sea are one `WetWash`: ochre first, then forest and red earth dropped in while it is damp, then browns for the mountains, then the sea, with more blue where the water is deeper.

The coast is a brush that keeps clear of the land here and touches it there. At the mouths of the Niger, the Congo and the Amazon and along Norway a full brush was set down across it. The night and the shadow are one wet pass over the dry globe, round a line of masking fluid that swells, thins and breaks in three places.

**Data.** The depth of the sea and the height of the land from [ETOPO 2022](https://www.ncei.noaa.gov/products/etopo-global-relief-model), NOAA National Centers for Environmental Information, CC0. The colour of the ground from [Blue Marble: Next Generation](https://science.nasa.gov/earth/earth-observatory/blue-marble-next-generation/), July 2004, NASA Earth Observatory, whose images are generally not subject to copyright. The coasts are [Natural Earth](https://www.naturalearthdata.com/)'s, public domain.

## Iceland, wet in wet

![Iceland in loose watercolour on rough cream paper, with no outline. Moss green, ochre and rust run into one another, and two dark clouds of lava lie in the middle. The glaciers are bare paper with a pale blue shadow, the largest at the lower right with a ragged edge of ice tongues, and thin pale rivers run from them to the sea. One blue sweep of sea passes under the south coast, where brown and green sands bleed into it, and breaks into dry brush streaks at the right. The north coast stands crisp against the paper. In copperplate at the lower right: Ísland](atlas/iceland-wet.webp)

*Painted by `examples/pictures/iceland_wet.py`.*

`MapPanel.of` gives the outline of the island, and the paint is one `WetWash` on a rough sheet. The land goes down in moss and earth as a satellite saw them in August, with the lava charged in black while they are wet, and charged once more when it has sunk in. The sea is one sweep along the south before the land has dried.

The glaciers are the paper. Their lee edge is masked, so each tongue of Vatnajökull is where it is on the satellite's picture, and on the side of the light the paint only thins away. The rivers are lifted from the dry paint, wider as more land drains into them, and each southern one leaves a fan of silt in the sea.

**Data.** The height of the land from [ETOPO 2022](https://www.ncei.noaa.gov/products/etopo-global-relief-model), NOAA National Centers for Environmental Information, CC0. The ground and the ice from [Blue Marble: Next Generation](https://science.nasa.gov/earth/earth-observatory/blue-marble-next-generation/), August 2004, NASA Earth Observatory, whose images are generally not subject to copyright. The coast is [Natural Earth](https://www.naturalearthdata.com/)'s, public domain. The rivers are worked out from the height of the land and are not a survey: the lower Þjórsá and Hvítá were read by eye off the satellite's picture.

## Antarctica in white on blue paper

![Antarctica from above the South Pole, in white body colour on blue-grey paper, with the Peninsula reaching to the upper left. Long white strokes follow the ice down from its heights, thick and bright on the slopes that face the upper left and thin at their ends. The slopes that face away are nearly bare paper with a little blue in them. The floating ice shelves are flat and greyish. The Transantarctic Mountains are a broken line of black chalk through the middle, and the Peninsula has another. The sea is bare paper. In small white capitals at the lower left: ANTARCTICA](atlas/antarctica-ice.webp)

*Painted by `examples/pictures/antarctica_ice.py`.*

`MapPanel.about` lays the continent round the pole. Every white stroke is a `BrushStroke` that starts on the ice sheet and is led downhill by its real surface, so the brush goes the way the ice goes. How hard it presses and how much it holds is the light where it is. There are five goings over, from a wide brush with thin white to a small one with thick, and a sixth in thin blue on the far slopes, softened as on damp paper.

The mountains are `pastel`, pressed where the ground turns from the light. Inland the ice falls only a few metres in a kilometre, so for the light its slopes are made 240 times steeper than they are for its small swells and 520 times for its domes, and the mountains' 67 times. The heights themselves are true.

**Data.** The top of the ice and the ground under it from [ETOPO 2022](https://www.ncei.noaa.gov/products/etopo-global-relief-model), NOAA National Centers for Environmental Information, CC0. The ice shelves are [Natural Earth](https://www.naturalearthdata.com/)'s, public domain. No sea ice is shown.

## The godwits' year

![A naturalist's page: the whole Pacific as one pale blue wash with ragged edges on cream paper, the lands round it bare, over a pencilled net of degrees. Fine lines show the flights of eighteen bar-tailed godwits: brown from New Zealand to the Yellow Sea in March, red on to Alaska in May, dark blue straight down the ocean home in September, one of them by way of Sydney. A godwit with a long bill, dark at the tip, and a brick-red breast stands in the bottom right corner. The story is handwritten below the map, and says that each line is drawn the shortest way because the road between two stops was not recorded](atlas/godwits-year.webp)

*Painted by `examples/pictures/godwits_year.py`.*

The sea is one `WetWash`: a pale coat, more colour let into it in clouds, and water run back in three places as it dried. `MapPanel` with an `Azimuthal` projection says where the land is, and the brush goes round it. Its `lines` give each flight as the shortest way over the Earth, and `redraw_line` and a pointed pen draw them.

Every feather of the bird is a shape of its own, laid out in order so that those nearer the head lie over the rest: a touch of dark in each, the paper left for its edge, and a pen line only where the edge shows. Its form was studied from many photographs and copied from none. The days and kilometres lettered beside single birds are filled in from the table as the picture is painted.

**Data.** Battley PF, Lisovski S, Conklin JR. 2024. Data from: Study "Bar-tailed Godwit geolocator tracking New Zealand 2013-2014". Movebank Data Repository, [doi:10.5441/001/1.327](https://doi.org/10.5441/001/1.327), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/); joined here into flights. The stops are known to about 50 km in the Yellow Sea. The coasts are [Natural Earth](https://www.naturalearthdata.com/)'s, public domain.

## Fifty years of earthquakes

![The whole Earth on night-blue paper with no coast and no border, the Pacific in the middle, drawn by 23,557 dabs of paint, one for each earthquake. They crowd into a bright ring round the Pacific and run in thin beaded lines down the middle of the other oceans, with a looser scatter from the Mediterranean to China. Most are cream; orange and then blue ones lie behind the edge of the ring, where the earthquakes are deeper, most of all by Tonga and the Andes. Japan, the Andes and Iceland are named in pale pencil. Below are the title, a short account and a key to depth and magnitude](atlas/earthquakes.webp)

*Painted by `examples/pictures/earthquakes.py`.*

Every speck is an earthquake, so nothing is spattered for its looks. The small ones are 22,861 short touches in nine calls of `ink_lines`, each band of depth in three mixings of its colour, so that one dab shows against the next. They are laid a patch of the sheet at a time, and the paint thins as a brush does.

Those of magnitude 7 and over are drops of thin paint, a `wash` with little body and a strong rim. Where drops would touch they are laid in another coat, and each dries with an edge of its own. The deeper earthquakes are painted over the pale, and hide some of them where both lie together. The ground is one wash of near-black on the `night` paper, which stops short of its edges.

**Data.** The [catalogue](https://earthquake.usgs.gov/earthquakes/search/) of the U.S. Geological Survey, magnitude 5.5 and more, 1976 to 2025, public domain in the United States. Two rows that it lists as earthquakes are left out, because they are nuclear tests in Nevada: Hermosa on 2 April 1985 and Darwin on 25 June 1986. The Department of Energy's [list of its tests](https://www.osti.gov/servlets/purl/1351809) has both within a hundredth of a second of the catalogue's times and at the same places. Six test grounds of other countries were looked at too, and no test was found among the rows there, which is not a full search. More than a third of the depths are given as exactly 10 or 33 km, which is often a set figure and not a measured one.

## Carbon in electricity

![A printed map of the world, with Europe three times as large in a box below it. Each country is in one of six reds, from pale to dark, by the grams of carbon dioxide given off for a kilowatt-hour of electricity made there in 2024. France, at 40, is among the palest; India, at 703, is among the darkest; Brazil is at 102, the United States at 384 and China at 559. Ukraine is ruled with slanting lines and lettered: no figure since 2022. The sea is blue, with fine lines that follow every coast](atlas/carbon-in-electricity.webp)

*Painted by `examples/pictures/carbon_in_electricity.py`.*

After the lithographs of Francis Walker's Statistical Atlas of the United States, 1874. `atlas.Shaded` sorts the countries into steps, and the script prints each step itself: a flat tint, with rules over it one way for the middle steps and both ways for the dark ones, so that they differ in pattern as well as in tone. The tints are scraped away round the lettering, as from a stone.

Read back off the finished sheet, all 100 countries large enough to sample are nearest to their own step in the key.

**Data.** Ember, [Yearly Electricity Data](https://ember-energy.org/data/yearly-electricity-data/), 2026, CC BY 4.0. The figures are for the electricity a country makes and not for what it uses, and count the whole life of a power station. Ember estimates the latest year where a country has not reported it. Ukraine's figures end in 2022. Ember has one figure for Somalia and none for Somaliland, and two of its three sources there, IRENA and Global Energy Monitor, place power stations in Somaliland in Somalia, so the map counts the one in the other. Borders after [Natural Earth](https://www.naturalearthdata.com/), public domain.

## Where refugees live

![A map from the Americas to Malaysia, with bands of colour from the countries that people fled to those where they lived at the end of 2025, each as wide as the people are many. The widest are green, from Venezuela to Colombia, Peru and Chile, and yellow, from Ukraine to Germany and Poland. Others leave Syria in pink, Afghanistan in blue, Sudan in brown and South Sudan in lilac, and the rest are dark grey. Figures in thousands are lettered along them. Under the title: Nearly two in every three had fled one of six countries](atlas/where-refugees-live.webp)

*Painted by `examples/pictures/where_refugees_live.py`.*

After Charles Joseph Minard's map of the world's emigrants, 1862. The bands from one country leave it as one trunk and part on the way. `branching_bands_kit.py` lays them side by side, so that a trunk is as wide as all that go by it, and `refugee_ways.py` says by hand which places each goes past, since Minard chose his for the sake of the reader too. The land is `atlas.Land` made plainer, without its fjords and small islands.

Read back off the finished sheet near its end, each of the 50 bands is as wide as its number to within 22,000 people.

**Data.** UNHCR [Refugee Population Statistics Database](https://www.unhcr.org/refugee-statistics), CC BY 4.0: refugees, asylum seekers and others who need protection abroad, at the end of 2025. The bands are people living somewhere, and neither the journeys of one year nor the roads they took. The 50 groups of over 150,000 are drawn, 30 million of 45 million people. Not counted: those who fled within their own country, and Palestinian refugees in the care of UNRWA. Counted in the 45 million but not drawn: 1.4 million asylum seekers in the United States whose country is not given. Borders after [Natural Earth](https://www.naturalearthdata.com/), public domain.

## The people of the world

![174 circles, one for each country, near their places on a map that is not drawn, each as large as its people in 2025, with a darker circle in it as large as its people in 1950. They are green for the Americas, blue for Europe, yellow for Africa, red for Asia and violet for Oceania. India and China are by far the largest. In Europe the dark circles nearly fill the pale ones, and in Africa they are small. Beside them: Where one person lived in 1950, more than three live now, and in Africa nearly seven](atlas/people-in-circles.webp)

*Painted by `examples/pictures/people_in_circles.py`.*

After the circles of William Playfair's Statistical Breviary, 1801. `atlas.Discs` with `apart=True` moves the circles until none touches another, and keeps each as near its place as it can. A name stands in its circle where it fits, else beside it or on bare paper with a fine line to it. The other 62, most of them in the thick of the crowd, are left without one.

**Data.** United Nations, [World Population Prospects 2024](https://population.un.org/wpp/), CC BY 3.0 IGO. The people of 2025 are a forecast from 2023. The borders are today's for both years. A country of under half a million people has no circle.

## Lines of equal warmth

![An old-looking engraved chart in black on cream paper, much wider than it is high: a ruled net of longitude and latitude from western America to Japan, with the coasts only in faint dots. Five heavy lines and three fine ones run across it, figured from -10° to 25°. They dip over North America, climb steeply over the Atlantic to the north of Norway, and sink again across Asia. Small rings stand near the heavy lines, most of them a little to the south, each joined to its line by a thin upright stroke. Eight places are named, among them St John's and Bodø on the line of 5°, each with a figure for January over one for July. The title is LINES OF EQUAL WARMTH, the mean of thirty years, 1990 to 2019, after Alexander von Humboldt, 1817](atlas/lines-of-warmth.webp)

*Painted by `examples/pictures/lines_of_warmth.py`.*

Humboldt joined places of equal warmth for the first time in 1817, on a chart with a net, a few lines and no land. `Isolines` finds the lines here. The five that he had are cut as a graver cuts, full on a long run and fine into a turn, and lifted now and then; the figures are set in gaps by hand.

"After" is meant for the idea and the numbers. We did not find a scan of his plate: the rings are 29 points that he printed in his paper, and the look rests on what he wrote of the chart and on charts of the same kind from the 1850s.

Like him we bring the warmth down to the level of the sea, here by 5.5 degrees for every 1,000 metres, and the rate matters. With it, today's line is north of his point at 25 of the 29, by 2 degrees of latitude at the median. With no allowance for height it is north at 17, by half a degree. So the strokes show where the lines are now, and do not measure how much the Earth has warmed. The lines are smoothed, and a town stands where it is and not always quite on its line: Goose Bay has 0.8 degrees at the level of the sea, and Hakodate 9.4.

**Data.** Mean temperature two metres above the ground, 1990 to 2019, from the ERA5 reanalysis by way of [WeatherBench 2](https://weatherbench2.readthedocs.io/en/latest/data-guide.html), under the [Licence to Use Copernicus Products](https://storage.googleapis.com/weatherbench2/datasets/era5/LICENSE). Contains modified Copernicus Climate Change Service information 2026. Neither the European Commission nor ECMWF is responsible for any use that may be made of the information it contains. Humboldt's points from his paper on isothermal lines in [Annales de chimie et de physique](https://archive.org/details/s3id13207690), volume 5, 1817, public domain. The heights from [ETOPO 2022](https://www.ncei.noaa.gov/products/etopo-global-relief-model), NOAA National Centers for Environmental Information, CC0. The coasts are [Natural Earth](https://www.naturalearthdata.com/)'s, public domain.

## Africa in hachures

![An engraved map of Africa on cream paper with faint hand colour and no countries. The ranges are bands of fine dark strokes with white crests: the Atlas along the north-west, the Ahaggar, Aïr and Tibesti alone in the Sahara, the broken highlands of Ethiopia and the two arms of the rift round Lake Victoria, the Drakensberg and the long scarp of Madagascar. The Nile, the Niger, the Congo and the Zambezi thicken toward the sea. Low land is pale green and the rest pale buff, and a band of blue with fine lines runs round every shore. Europe and Arabia are bare outlines. In the empty Atlantic is the title: AFRICA, its mountains and its waters, after the hand atlases of Gotha](atlas/africa-in-hachures.webp)

*Painted by `examples/pictures/africa_in_hachures.py`.*

`hatch_rows` lays the strokes, each straight down the fall and heavier on the sides away from a light in the north-west. Over a continent slopes differ too much for one row to suit them all, so it is given a square root of the smoothed heights. Ground is left bare where it is level beside the country round it, and the strokes stop short of every letter.

The manner is from three sheets printed in Gotha that we looked at: Hermann Berghaus's mountain chains and rivers of Africa of 1850, and sheets of 1874 and 1875 by F. von Stülpnagel and August Petermann in Adolf Stieler's hand atlas. The green and the buff are our own choice, and so are the lines that follow the shores: Petermann's sea is shaded with short level strokes.

A river is drawn thicker the longer the way its water has come, and not by how much there is: the Congo carries far more than the Nile. The outlines have some rivers drawn toward the sea and some away from it, so which way each runs is worked out from the relief. A cell of the relief is 18 kilometres across, which flattens a lone peak: of 78 named summits over 1,000 metres, 14 have no strokes round them.

**Data.** The heights of the land from [ETOPO 2022](https://www.ncei.noaa.gov/products/etopo-global-relief-model), NOAA National Centers for Environmental Information, CC0. The coasts, lakes and rivers, and the heights of the five summits, are [Natural Earth](https://www.naturalearthdata.com/)'s, public domain.

## The Mediterranean, a sea chart

![An engraved chart in black on cream paper of the sea from Gibraltar to Syria, with most of the Black Sea. The land is bare paper with a heavy dark edge of short strokes, and the names of some fifty ports run inland from it. The water is covered with small figures, its depths in metres: under 50 in the north of the Adriatic, which is dotted, and 5090 at the Calypso Deep south-west of Greece. A compass rose stands south of the Ionian Sea, and thin lines, whole and broken by turns, run out from it and from two other points until they meet a coast. A box in the corner has a scale of kilometres. The title is in the empty Sahara: THE MEDITERRANEAN, with its depths in metres, after William Heather's chart of 1797. The sheet has been folded, and has a faint brown print of itself](atlas/mediterranean-chart.webp)

*Painted by `examples/pictures/mediterranean_chart.py`.*

The model is William Heather's New Chart of the Mediterranean Sea, London, 1797, in the [Library of Congress](https://www.loc.gov/item/2012593220/). From it come the short close strokes that make a coast heavy, the dots on shoal water, the names that begin a little way in from the shore, and the lines of the compass that stop at every word. His sheet has views of the coast and plans of harbours besides, which ours has not.

The depths were not sounded. They are read from a grid of the sea bed made in 2022, and the sheet says so. Each figure is the mean of a square two minutes of arc across, 3.7 kilometres from north to south, and stands on the place it was read at. Beside the grid's finest cells half of the figures are within 8 metres; the furthest off, on a steep slope south-west of Sardinia, is 290. For the same reason the deepest is 5090 here, and 5117 in the finest cell.

The map is Mercator's, on which a course on one bearing is a straight line, and the three points the lines run from lie on courses from one another. `stipple` lays the dots, closest along the line of 50 metres. The box with the scale covers the Bay of Biscay, which is no part of the Mediterranean; the Black Sea, which the frame takes in, has its depths too.

**Data.** The depths from [ETOPO 2022](https://www.ncei.noaa.gov/products/etopo-global-relief-model), NOAA National Centers for Environmental Information, CC0. The coasts and the places of the ports are [Natural Earth](https://www.naturalearthdata.com/)'s, public domain.
