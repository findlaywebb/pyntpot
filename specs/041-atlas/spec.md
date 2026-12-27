# 041: An atlas: countries, continents and the whole Earth, painted by hand

Follows specs 034 (data by hand) and 038 (charts). ADR 0118.

## Problem

Five gallery pictures needed a map and each made its own. `electricity_by_cable.py`, `royal_charter_storm.py`, `march_on_moscow.py`, `broad_street.py` and
`windermere_overflows.py` carry between them two projections, three coasts from three files, water-lines, a border of degrees, a compass, contour tracing,
lines cut off at a frame and names spread along a lake. `pyntpot.charts` puts numbers on a map with `Panel.of_map`, which is right over a county and wrong over a continent:
it has no antimeridian, no pole, no far side, and the caller must find a coast. `pyntpot.maps` is a route map a few tens of kilometres across.

Somebody who wants Africa with its rivers, or a table of countries shaded, should write what is on the map and nothing about how the Earth is laid flat.

## What a user writes

Ten pictures, as their scripts should begin. A **map panel** goes wherever a chart's panel does, so the chart, its manners, notes, keys and bands are those of `pyntpot.charts`.

```python
from pyntpot import atlas, charts
```

1. **A globe in watercolour**, seen from over the Sahara.

    ```python
    globe = atlas.MapPanel.globe((200, 300, 2200, 2300), over=(15, 20))
    parts = [
        atlas.Sea(globe, "cerulean"),
        atlas.Land(globe, "yellow_ochre"),
        atlas.Graticule(globe, every=15),
    ]
    ```

2. **Africa, its relief and its rivers**, after Adolf Stieler's hand atlas.

    ```python
    africa = atlas.MapPanel.of((150, 300, 2250, 2700), "Africa")
    parts = [
        atlas.Hachures(africa, heights),
        atlas.Rivers(africa, within="Africa", widest_px=6),
        atlas.Lakes(africa, lined=4),
        atlas.Land(africa, of="Africa", edged_px=16),
        atlas.Names(africa, ("mountains", "desert", "sea")),
        atlas.DegreeFrame(africa, every=10),
    ]
    ```

3. **Iceland wet in wet.** The map gives a mask, and `pyntpot.ink.WetWash` takes it from there.

    ```python
    iceland = atlas.MapPanel.of((150, 250, 2250, 1750), "ISL")
    land = iceland.mask("ISL", sheet)
    ```

4. **Antarctica in white on blue paper.**

    ```python
    south = atlas.MapPanel.about((200, 200, 2200, 2200), (0, -90), reach_deg=32)
    parts = [
        atlas.Land(south, "chinese_white"),
        atlas.ReliefWash(south, heights),
        atlas.Graticule(south, every=(30, 10)),
    ]
    ```

5. **The Mediterranean as an engraved chart.**

    ```python
    sea = atlas.MapPanel.between(
        (200, 400, 3200, 1700), lngs=(-6, 37), lats=(30, 46), projection=atlas.Mercator()
    )
    parts = [
        atlas.Land(sea, "#e6d7b8"),
        atlas.Sea(sea, lined=8),
        atlas.DegreeFrame(sea, every=5),
        atlas.Cities(sea, rank=3),
    ]
    ```

6. **Countries shaded by a modern number**, printed from stone.

    ```python
    world = atlas.MapPanel.world((150, 350, 3050, 1800))
    shaded = atlas.Shaded(world, TABLE["Country"], TABLE["People to a km2"], steps=(10, 50, 100, 250))
    parts = [
        shaded,
        atlas.Land(world),
        atlas.StepsKey(shaded, "People to a square kilometre", at=(260, 1420)),
    ]
    ```

7. **How each country makes its electricity**, wedges after Charles Joseph Minard's map of 1858.

    ```python
    europe = atlas.MapPanel.between((150, 250, 2850, 2700), lngs=(-11, 41), lats=(35, 71))
    discs = atlas.Discs(
        europe,
        TABLE["Country"],
        [TABLE["Coal"], TABLE["Wind"], TABLE["Nuclear"]],
        most=600,
        radius_px=150,
    )
    parts = [atlas.Land(europe), discs, charts.Key(discs, 100, "100 terawatt-hours", at=(260, 420))]
    ```

8. **The world's people by dots**, one for so many.

    ```python
    dots = atlas.Dots(world, TABLE["Country"], TABLE["People"], each=5_000_000)
    ```

9. **Flows on great circles.**

    ```python
    flows = atlas.Flows(world, TABLE["From"], TABLE["To"], TABLE["People"], px_each=2e-5)
    parts = [atlas.Land(world), flows, charts.Key(flows, 1_000_000, "a million people", at=(260, 1500))]
    ```

10. **Lines of equal warmth**, after Alexander von Humboldt's isotherms of 1817.

    ```python
    warmth = atlas.Surface(YEAR_MEAN, lngs=(-180, 180), lats=(90, -90))
    parts = [atlas.Land(world), atlas.Isolines(world, warmth, levels=range(-10, 31, 5))]
    ```

11. **A cartogram**: every country a disc as large as its number, moved no further than it takes for none to lie on another.

    ```python
    discs = atlas.Discs(world, TABLE["Country"], TABLE["People"], most=1.4e9, radius_px=260, apart=True)
    ```

12. **A region of the caller's own**, chosen in the same way as a country.

    ```python
    counties = atlas.Regions.read(Path("counties.geojson"), name="CTYUA23NM", code="CTYUA23CD")
    kent = atlas.MapPanel.of(box, counties["Kent"])
    parts = [atlas.Shaded(kent, NAMES, SHARES, steps=(10, 20, 30), among=counties)]
    ```

## Words

- **atlas**: the package. `pyntpot.maps` is route maps, and its `map` is the picture of one track.
- **map panel**: a panel whose values are longitude and latitude, `MapPanel`. Longitude is always first, as in GeoJSON and in `charts`.
- **globe projection**: what lays the round Earth flat: `EqualEarth`, `Azimuthal`, `Conic`, `Mercator`, `Globe`. Their protocol is `GlobeProjection` and not `Projection`,
  which in `pyntpot.maps` puts one track's degrees into metres.
- **region**: an area with a name and a code: a country, a part of one such as Wales, a county from a file. Several are `Regions`.
- **surface**: a number at every place, on an even grid of degrees: heights, depths, warmth. A `field` stays an array over the paper.
- **rim**: the edge of the map itself: a box, a globe's circle or a world map's oval. A **coast** is where land meets water, a **border** where two regions meet.

## Acceptance criteria

Geography
- [ ] A carried set under 500 KB, from Natural Earth (public domain): countries and their parts, coasts, borders, lakes, rivers, cities and names. Found by name, ISO code of two or
      three letters, continent or region of the world, whatever the case and the accents. A name that finds nothing is refused with the nearest there is.
- [ ] A line that two regions share is one line. A disputed border is known as one, and is drawn broken, or whole when that is asked for.
- [ ] Which country counts the ground that two claim is one setting of a map, and every part on it follows. By default Crimea is in Ukraine.
- [ ] Any GeoJSON of areas is read into the same `Regions`, whichever way its rings run, and split at 180 degrees or not.
- [ ] A country is found by the names in use for it (Eswatini, Türkiye, Cape Verde, DR Congo, Ivory Coast, Burma), and a caller's own language is a mapping by code. One call moves a part to another country.
- [ ] A map of a country leaves out what is far from it, says what, and can be told not to.
- [ ] The docs say whose borders they are, what is shown as disputed, and how to use another set. The package opens no connection and gains no dependency.

Projections
- [ ] Each agrees with published values, undoes itself, and keeps the areas or the angles that it says it keeps.
- [ ] Right at the edges: Chukotka and Fiji across 180 degrees with any middle, Antarctica round the pole, a country half round the far side of a globe, a border over the rim, Lesotho's hole,
      a sea that is the whole Earth less its land. No line is ever inked along a cut.
- [ ] A line between two far places follows the great circle and bends as the map does. A side of a region runs straight in degrees, as GeoJSON says.
- [ ] `MapPanel.of` chooses an equal-area projection that suits the place, and says which.

Honesty
- [ ] Shading and dots measure how unequal the map's areas are over the drawn regions that have a number, largest over smallest, and are refused past 1.1, with the projection that would do.
      A keyword accepts it for shading, and none does for dots.
- [ ] Refused by its row, with what would do: a name or code that matches nothing, a region given twice under two names, a number that is not one, a region or a place that is not on the map,
      a country too small for its dots, two places on opposite sides of the Earth.
- [ ] A region with no number is hatched and the key says so.

Beauty
- [ ] Relief as a wash, as hachures in rows, and as layer tints; a sea with water-lines or depth tints; colour in a band inside a coast or a border; rivers that thicken;
      names along a range or a sea; a graticule; a border of degrees.
- [ ] Each part works on a globe, a world map and a country, in every manner, and at every `scale`.

And
- [ ] No golden, docs image or pinned hash moves. A how-to goes from a list of numbers to a finished map in five steps or fewer.

## Out of scope

- Any download, a projection for surveying (a datum, a zone), and routes.
- Borders of the past, and an opinion on those of the present.
- Reading a raster file, and heights or temperatures in the package. The how-to says where to get them and how to load them.
- Moving names that meet. A caller moves them, as in `charts`.
- A contiguous cartogram (Gastner and Newman). It distorts shapes to an area that is only nearly right; discs are exact. It goes to `docs/features/` if painters ask.
