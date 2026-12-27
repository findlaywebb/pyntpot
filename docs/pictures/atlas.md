<!-- Generated from examples/pictures/atlas.toml. Edit that and not this, then run: PYTHONPATH=tests uv run python tests/golden/make_pictures.py -->

# Atlas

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
