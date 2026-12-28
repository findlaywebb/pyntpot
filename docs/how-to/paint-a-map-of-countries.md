# Paint a map of countries

Paint countries, a continent or the whole Earth, as a map to look at or as a map of figures. The outlines, borders, rivers,
lakes, cities and names are in `pyntpot.atlas`, so nothing is fetched. For a map of one walk or ride, start with the
[first map](../tutorials/first-map.md) instead.

![A map of Britain and Ireland in the manner of an old atlas, on cream paper. Scotland is edged in ochre, England and Northern Ireland in green, Wales in blue and Ireland in red, each colour fading inward from the coast. Fine lines run round every shore and grow paler out to sea. Some forty towns are named, the seas in a spaced italic, and a frame of black and white bars has the degrees outside it.](../images/how-to/map-of-countries.webp)

*Painted by `examples/map_of_countries.py`, seed 1: Britain and Ireland.*

This is all of it:

<!-- from examples/map_of_countries.py -->
```python
    isles = atlas.MapPanel.between((90, 70, 1110, 1450), lngs=(-10.8, 2.2), lats=(49.8, 60.95))
    nations = isles.countries.parted("Scotland", "Wales", "Northern Ireland")
    seas = atlas.Names(isles, "seas")
    parts = [
        atlas.Land(isles, ("#c4584e", "#d8a03a", "#6d9455", "#5a83ad"), of=nations, edged_px=16),
        atlas.Sea(isles, "", lined=6),
        seas,
        atlas.Cities(isles, rank=7, clear_of=[seas]),
        atlas.DegreeFrame(isles, every=2),
    ]
    save_image(charts.paint_chart(charts.Chart((1200, 1520), parts), seed=1), path, seed=1)
```

A `MapPanel` is a box of the page, in pixels, with a part of the Earth in it. Every other part takes the panel first. Several
colours go round the countries with no two neighbours alike, and `edged_px` keeps a colour to a band along the border;
without it the colour fills the land. `parted` takes the nations out of the United Kingdom, which is one country otherwise.

```bash
uv run python examples/map_of_countries.py out/
```

It writes `out/isles.png` in about ten seconds.

## From a list of numbers to a map

The table is two columns, `Country` and `Grams`: how much carbon dioxide goes with a kilowatt-hour of each country's
electricity. `TABLE` is a dictionary of it.

1. Choose the map and shade it. `MapPanel.of(box, "Africa")` fits a continent or a country, `MapPanel.world(box)` is the whole
    Earth, and `between` is for a part you choose. `Shaded` then takes the names and the numbers. `steps` is where one colour
    ends and the next begins, and `among` is what the table is about: a country of it with no number is hatched, and the rest
    is left bare.

    <!-- from examples/how_to_numbers_on_a_map.py -->
    ```python
    europe = atlas.MapPanel.between((40, 130, 1160, 1230), lngs=(-10.5, 40), lats=(35.5, 70.5))
    grams = atlas.Shaded(
        europe,
        list(TABLE),
        list(TABLE.values()),
        steps=(50, 100, 200, 400),
        colours=("#efe6c8", "#e6ca86", "#d8a05e", "#c17652", "#a3594f"),
        among=("Europe", "Turkey", "Cyprus"),
    )
    SHADED = [grams, atlas.Land(europe), atlas.Graticule(europe, 10)]
    ```

    A country goes by its name, by an old or a longer name, or by its code of two or three letters. `Land` with no colour draws
    the coasts, the borders and, unless you say `lakes=False`, the shores of the larger lakes.

    ![A map of Europe with each country washed in one of five colours, from cream in France, Norway and Sweden to dark red in Poland, Serbia, Turkey and Russia. Ukraine is hatched, and North Africa is bare. Meridians and parallels cross the sea and the land.](../images/how-to/numbers-on-a-map-shaded.webp)

    *Painted by `examples/how_to_numbers_on_a_map.py` with `--step 1`, seed 1855.*

2. Write the figures, if the map has room. `Names` letters each country in its roomiest place, and `called` is what to letter
    instead of the name:

    <!-- from examples/how_to_numbers_on_a_map.py -->
    ```python
    figures = {country: f"{each:.0f}" for country, each in TABLE.items()}
    FIGURES = [atlas.Names(europe, list(TABLE), called=figures)]
    ```

    ![The same map with a figure in each country: 40 in France, 340 in Germany, 608 in Poland. That of Cyprus stands in the sea beside it. The meridians stop round each.](../images/how-to/numbers-on-a-map-figures.webp)

    *Painted by `examples/how_to_numbers_on_a_map.py` with `--step 2`, seed 1855.*

3. Add a key, a title and a credit. The key takes its colours and steps from what is shaded, so the two always agree. The rest
    belongs to the `Chart`, which puts the parts on a page:

    <!-- from examples/how_to_numbers_on_a_map.py -->
    ```python
    KEY = [atlas.StepsKey(grams, "Grams to a kilowatt-hour", (62, 380))]
    ```

    <!-- from examples/how_to_numbers_on_a_map.py -->
    ```python
        return charts.Chart(
            size=(1200, 1340),
            parts=[part for parts in STEPS[:step] for part in parts],
            title=TITLE if done else "",
            credit=CREDIT if done else "",
            manner=MANNERS[manner],
        )
    ```

    ![The finished map, headed The Carbon in Europe's Electricity in spaced capitals. A key in the Atlantic has a box of each colour, from under 50 grams to 400 and over, and a hatched one for no figures. The credit is under the map.](../images/how-to/numbers-on-a-map-finished.webp)

    *Painted by `examples/how_to_numbers_on_a_map.py`, seed 1855. The figures are Ember's, for 2024.*

```bash
uv run python examples/how_to_numbers_on_a_map.py out/
```

It writes `out/map.png`, 1200 by 1340 pixels. `--manner lithograph` prints the same map from stone, with a grain in each colour.

## Which part suits which numbers

| Your numbers | The part |
| --- | --- |
| A share, a rate or a density of each country | `Shaded`. A total here makes large countries look like large numbers |
| A total of each country, or of each city | `Discs`, each as large as its number. `apart=True` moves them until none overlaps |
| A count whose spread matters, such as people | `Dots`, one for so many. `where` makes them thicker where the people are |
| So much from one place to another | `Flows`, or `charts.Lines` with `MapPanel.lines` for a route |
| A number everywhere, such as warmth or height | `Isolines` for lines with their figures, `Tints` for a colour between each two |

Put as many as you like on one map. Colour goes under ink, and ink under words. What no part does, draw in a `charts.Drawn`,
placed with the panel's `at`.

## Hills

The package has no heights. NOAA's [ETOPO 2022](https://www.ncei.noaa.gov/products/etopo-global-relief-model) has them for the
whole Earth, the sea floor too, in the public domain (CC0). Choose the grid of 60 seconds with the ice surface, as netCDF: 480 MB. With
`h5py` installed it is read in two lines:

```python
with h5py.File("ETOPO_2022_v1_60s_N90W180_surface.nc") as book:
    relief = atlas.Surface(book["z"][::4, ::4], book["lon"][::4], book["lat"][::4])
```

Every fourth point is enough for a continent. For one country read every point of its own rows and columns, such as
`book["z"][8300:9100, 10100:10960]`, with the same rows of `lat` and columns of `lon`. Then lay the parts in this order:

```python
hills = [
    atlas.Tints(isles, relief, (100, 200, 400, 800)),
    atlas.ReliefWash(isles, relief),
    atlas.Land(isles),
]
```

`Hachures(isles, relief)` in place of the wash shades the hills with strokes, as an engraver did. `Tints` and `ReliefWash` take
`sea=True`, for the floor of the sea.

## Whose ground

The [reference](../reference/atlas.md#whose-borders) has a table of the places that two countries claim, and which one has each
of them here. `disputed` on the panel moves any of them, for every part on that map.

A map of figures follows the division its figures were counted by. Most tables have one row for Somalia with Somaliland in it,
and the outlines have Somaliland by itself, so it would be hatched. Count it where the table does:

```python
africa = atlas.MapPanel.of(box, "Africa", disputed={"Somaliland": "Somalia"})
```

## How large a country can be

The outlines suit a country of up to about 1,500 pixels from end to end. At 2,000 its small islands have corners, and at 4,000
all of its coast is straight pieces. A continent or the world can be as large as you like, since each country on it is small.

For a larger country, read a finer file. Natural Earth's
[countries as GeoJSON](https://github.com/nvkelso/natural-earth-vector/tree/master/geojson) are good to about 4,000 pixels:

```python
finer = atlas.Regions.read(Path("ne_10m_admin_0_countries.geojson"), name="NAME_EN", code="ADM0_A3")
britain = atlas.MapPanel.of(box, finer["GBR"])
parts = [atlas.Land(britain, "#d8a03a", of=finer), atlas.Sea(britain, round=finer)]
```

A file has its maker's borders, and `disputed` doesn't change them. This one counts Crimea in Russia. The one that ends in
`_countries_gbr` counts it in Ukraine, and Kosovo in Serbia. Look before you use one.

`Regions.read` takes any areas in that format, such as counties or states. Give them to `Shaded` as `among`, and your table's
names are looked up in the file.

## When it goes wrong

- A `ValueError` names a row and what is wrong there. For a name it doesn't know, it suggests the nearest: `row 0: no region is called 'Frnace'; is it 'France'?`
- A row is not on this map: your table is of the world and your map is not. Give `may_leave_out=True`.
- The map is refused because it draws areas unequally: a shaded country is read by its area. Leave `projection` out, and one that keeps areas is chosen.
- A country is hatched and you have a number for it: its row is missing or is `NaN`, or the table counts it in another country. See [whose ground](#whose-ground).
- The log says that five names have no room: here they are Slovenia, Montenegro, Kosovo, Luxembourg and Malta, and their colours still show. Make the page larger, or the type smaller: with `dataclasses.replace(manner, type_px=14)` only the last two have none.
- The log says that a map of France leaves out French Guiana: pieces far from the rest are left out so that the country is large. `whole=True` fits everything.
- The log says that the figures of a `DegreeFrame` run off the sheet: begin the map's box where it says.
- A city's name lies on that of a sea: give `Cities` the names to keep off, as `clear_of`.
