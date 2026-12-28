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

Under each criterion that is ticked are the tests that hold it, in `tests/unit/atlas/` unless a path is given. One left open says what is true instead.

Geography
- [x] A carried set under 500 KB, from Natural Earth (public domain): countries and their parts, coasts, borders, lakes, rivers, cities and names. Found by name, ISO code of two or
      three letters, continent or region of the world, whatever the case and the accents. A name that finds nothing is refused with the nearest there is.
      `test_carried.py`: `test_the_set_is_small`, `test_a_country_is_found_by_the_names_in_use`, `test_accents_are_forgiven_where_a_letter_is_the_same_without_them`,
      `test_a_continent_is_its_countries`, `test_a_region_of_the_world_is_its_countries`, `test_the_parts_of_a_country_are_regions`,
      `test_a_name_that_finds_nothing_is_refused_with_the_nearest`; `test_waters.py`: `test_a_river_ends_at_its_mouth`, `test_every_lake_is_there_once`;
      `test_cities.py`: `test_a_city_is_found_where_an_atlas_has_it`; `test_names.py`: `test_the_sahara_is_lettered_over_the_sahara`
- [x] A line that two regions share is one line. A disputed border is known as one, and is drawn broken, or whole when that is asked for.
      `test_regions.py`: `test_two_that_meet_have_one_border`; `test_land_parts.py`: `test_a_border_is_drawn_once`,
      `test_a_disputed_border_is_broken_and_no_other_is`, `test_disputed_lines_drawn_whole_are_borders_or_nothing`
- [x] Which country counts the ground that two claim is one setting of a map, and every part on it follows. By default Crimea is in Ukraine.
      `test_map_panel.py`: `test_every_part_of_a_map_counts_disputed_ground_as_the_map_does`; `test_carried.py`: `test_disputed_ground_counts_where_the_reference_says`,
      `test_a_mapping_moves_places_over_the_default`; `test_shaded.py`: `test_a_country_counts_what_the_map_says_it_does`;
      `test_cities.py`: `test_a_city_goes_with_its_ground`
- [x] Any GeoJSON of areas is read into the same `Regions`, whichever way its rings run, and split at 180 degrees or not.
      `test_regions.py`: `test_which_way_a_file_runs_does_not_matter`, `test_an_area_cut_at_180_degrees_is_whole`,
      `test_an_area_that_a_file_runs_on_past_180_degrees_is_the_same`
- [x] A country is found by the names in use for it (Eswatini, Türkiye, Cape Verde, DR Congo, Ivory Coast, Burma), and a caller's own language is a mapping by code. One call moves a part to another country.
      `test_carried.py`: `test_a_country_is_found_by_the_names_in_use`; `test_regions.py`: `test_a_name_of_the_callers_own_is_lettered_and_the_old_one_still_finds_it`,
      `test_moving_a_part_takes_it_from_one_and_gives_it_to_the_other`
- [x] A map of a country leaves out what is far from it, says what, and can be told not to.
      `test_map_panel.py`: `test_a_map_of_a_country_has_what_lies_near`, `test_leaving_out_much_of_a_country_is_said`
- [x] The docs say whose borders they are, what is shown as disputed, and how to use another set. The package opens no connection and gains no dependency.
      Read, and not tested: `docs/reference/atlas.md`, "Whose borders", and the how-to's "Whose ground".
      The import contract in `pyproject.toml` keeps `httpx` out of `atlas`, and the package's dependencies are as they were.

Projections
- [x] Each agrees with published values, undoes itself, and keeps the areas or the angles that it says it keeps.
      `test_projections.py`: `test_the_conic_agrees_with_its_published_example` and the same for the azimuthal, the globe and Mercator,
      `test_the_equal_earth_is_as_wide_and_as_tall_as_published`, `test_a_place_is_read_back_off_the_plane`, `test_an_area_is_kept`, `test_mercator_keeps_an_angle`
- [x] Right at the edges: Chukotka and Fiji across 180 degrees with any middle, Antarctica round the pole, a country half round the far side of a globe, a border over the rim, Lesotho's hole,
      a sea that is the whole Earth less its land. No line is ever inked along a cut.
      `test_kinds_of_map.py`: `test_a_country_is_whole_wherever_the_earth_is_cut`; `test_cutting.py`: `test_it_goes_down_to_the_edge_and_along_it`,
      `test_half_a_shape_is_closed_along_the_limb`, `test_a_line_that_comes_back_is_two`, `test_the_earth_less_its_land_is_a_sea`, `test_its_coast_is_the_coast_alone`;
      `test_regions.py`: `test_an_enclave_dissolves`; `test_land_parts.py`: `test_nothing_is_drawn_along_a_cut`; `tests/property/test_atlas_cutting.py`
- [x] A line between two far places follows the great circle and bends as the map does. A side of a region runs straight in degrees, as GeoJSON says.
      `test_map_panel.py`: `test_a_straight_way_bends_and_is_cut_at_the_edge`; `test_flows.py`: `test_a_flight_follows_the_shortest_way`;
      `test_regions.py`: `test_a_side_runs_straight_in_degrees`
- [x] `MapPanel.of` chooses an equal-area projection that suits the place, and says which.
      `test_kinds_of_map.py`: `test_the_projection_suits_the_place`; `test_map_panel.py`: `test_a_map_chosen_for_you_keeps_areas`

Honesty
- [x] Shading and dots measure how unequal the map's areas are over the drawn regions that have a number, largest over smallest, and are refused past 1.1, with the projection that would do.
      A keyword accepts it for shading, and none does for dots.
      `test_shaded.py`: `test_unequal_is_over_a_tenth_among_what_has_a_number`, `test_a_map_of_unequal_areas_is_refused`;
      `test_dots.py`: `test_a_map_of_unequal_areas_is_refused_with_no_way_round`
- [ ] Refused by its row, with what would do: a name or code that matches nothing, a region given twice under two names, a number that is not one, a region or a place that is not on the map,
      a country too small for its dots, two places on opposite sides of the Earth.
      Open for one of them: a country too small for its dots has those that there is room for, and a warning says which country and how many it lacks. It is refused by
      its row when over one in twenty of all the dots have no room, with the amount or the size that would do. `test_dots.py`:
      `test_a_place_too_small_for_its_dots_has_what_it_has_room_for`, `test_what_a_crowded_row_says_would_do_does`. The others are as they say:
      `test_a_table_is_refused_by_its_row` in `test_shaded.py`, `test_a_row_is_refused` in `test_dots.py`, `test_discs.py` and `test_flows.py`,
      `test_opposite_places_are_refused` in `test_flows.py`, `test_a_place_that_is_not_there_is_refused_by_its_row` in `test_map_panel.py`.
- [x] A region with no number is hatched and the key says so.
      `test_shaded.py`: `test_what_has_no_number_is_hatched`, `test_it_has_every_step_and_the_gap`

Beauty
- [x] Relief as a wash, as hachures in rows, and as layer tints; a sea with water-lines or depth tints; colour in a band inside a coast or a border; rivers that thicken;
      names along a range or a sea; a graticule; a border of degrees.
      `test_relief.py`: `test_the_side_turned_from_the_light_is_dark`, `test_a_place_is_in_the_tint_of_its_height`, `test_the_depths_are_of_the_sea`;
      `test_hachures.py`: `test_strokes_run_down_the_fall_of_the_land`; `test_shores.py`: `test_each_line_is_as_far_out_as_it_is_told_to_be`,
      `test_the_colour_is_whole_at_the_shore_and_gone_past_the_band`, `test_countries_of_two_colours_have_a_band_each_at_their_border`;
      `test_waters.py`: `test_a_river_thickens_to_its_mouth`; `test_names.py`: `test_the_andes_are_lettered_on_the_andes`, `test_the_name_of_a_sea_keeps_off_the_land`;
      `test_land_parts.py`: `test_a_parallel_keeps_its_latitude`; `test_degree_frame.py`: `test_they_are_dark_by_turns`
- [ ] Each part works on a globe, a world map and a country, in every manner, and at every `scale`.
      Open for two parts on a globe: `DegreeFrame` is refused there, where a map has no sides to mark, and so are `Dots` over
      countries that it draws at unequal sizes, where `Shaded` wants its keyword. The rest stand on all three in all three manners, and are the same at a half, one and twice the size. `test_kinds_of_map.py`:
      `test_every_part_has_something_on_every_map`, `test_every_part_is_painted_in_every_manner`, `test_a_map_is_the_same_at_every_size`,
      `test_what_a_globe_has_no_place_for_is_refused`

And
- [ ] No golden, docs image or pinned hash moves. A how-to goes from a list of numbers to a finished map in five steps or fewer.
      Open: no docs image, golden or hash from before the atlas has moved (`tests/golden/test_docs_images.py`, `test_output_hashes.py`, `test_parity.py`), but two of the atlas's own
      pictures, the godwits' year and the carbon in electricity, wait for a new pin on the newest pens and lake shores. The how-to has three steps, and
      `tests/examples/test_how_to_numbers_on_a_map.py` paints each (`test_each_step_has_the_parts_of_those_before_it`); no test counts them.

## Out of scope

- Any download, a projection for surveying (a datum, a zone), and routes.
- Borders of the past, and an opinion on those of the present.
- Reading a raster file, and heights or temperatures in the package. The how-to says where to get them and how to load them.
- Moving names that meet. A caller moves them, as in `charts`.
- A contiguous cartogram (Gastner and Newman). It distorts shapes to an area that is only nearly right; discs are exact. It goes to `docs/features/` if painters ask.
