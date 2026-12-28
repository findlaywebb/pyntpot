# 0118 — An atlas

Status: accepted

Follows spec 041. Amends 0010, 0026, 0068 and 0117.

## Context

Five pictures of the gallery needed a map and each made its own: two projections, three coasts from three files, a frame to cut them at. `charts.Panel.of_map` is right over a county and
wrong over a continent, and `pyntpot.maps` paints one route. Somebody with a table of countries had nowhere to put it.

## Decision

- **A package beside `maps`, `pyntpot.atlas`, over `charts`.** The layering is `maps | atlas -> charts -> letters -> ink`. A map's parts are parts of a `Chart`, so titles, notes, keys, credits and manners are the ones
  there are. `maps` still does not import `charts`, which a contract of its own says now that the layers no longer do. No dependency is added, and nothing is fetched.
- **A map panel is not a panel.** On a map a line bends, and may leave by one edge and come back by the other, so what a panel, a dial and a map have in common is only where two values fall and which values are at
  a point. `charts.PanelLike` is those two questions, and `Note` and `Tallies` ask no more. Parts that draw lines and areas stand on `MapPanel.page`, which is an ordinary `Panel` in pixels, and `MapPanel.lines` and `.shapes`
  give them what to draw. An adapter for every part, or a panel that bends the lines of any part put on it, would have been a second way to draw each.
- **What a projection of the caller's own needs is public**: `Seam` and `Cap`, the two ways to cut the Earth. So is `SharedLines`, for regions made from a topology that is in no GeoJSON file.
- **A projection chosen for you keeps areas.** `MapPanel.of` and `.between` choose a cone, a plane or an oval by the place's shape. `Globe` and `Mercator` are asked for by name.
- **`GlobeProjection`, because `pyntpot.maps.Projection` is another thing**: one track's degrees as metres. A public name is one thing in the whole package.
- **Lines are held once and shapes are made of them.** Every line knows the part on its left and on its right. The outline of any countries is the lines with them on one side only, so lines within dissolve, Lesotho is not cut out
  of an Africa filled with one colour, two neighbours cannot part, and each line is inked once.
- **The sphere is cut in one way.** A meridian and a circle answer the same questions, and one algorithm closes an area along either. What runs along a cut is never in a line, so it is never inked.
- **`MapPanel.of` leaves out what is far off**: from the largest piece on, it takes each that lies within 200 kilometres of one taken. It says what it left (`left_out`), logs it when that is a tenth of the place or more, and
  can be told not to (`whole=True`). A map of France that had Guiana and Réunion on it would be a map of the Atlantic. Of several countries, or a continent, the largest piece of each
  is taken as well, and what lies near it: a map of Oceania with no New Zealand on it would not be one.
- **A continent is countries in a table and ground on a map.** France's number is French Guiana's, so a table's rows are whole countries; a `Land` of South America with a hole where Guiana is would be wrong to look at, so what is painted has all that lies there.
  Islands where nobody lives, strewn over an ocean, have no say in how much a continent's map shows.
- **`Land` with no colour takes none, and `Sea` with none is blue.** Every other part takes the next pot. Land lies over the countries that another part shades, and would wash out the numbers; a sea in the next pot is crimson. A key takes the pots of its part, which it names in `pots_of`, wherever the two stand in the chart.
- **What a map asked of `charts` is there for any chart.** `Coloured.even` lays a colour that stands for a number at one depth in every manner. `Coloured.strength` may be a `Tone`, an array over a box, so a colour that varies from place to place
  still keeps to its shapes; a layer of its own for tones would have had to be told the shapes again. `Inked.widths` lets a line swell and taper.
- **A surface is an array of the caller's.** `Surface` is numbers in cells of longitude and latitude, of heights, warmth or people, and the package carries none and reads no raster file: a grid worth having is larger than the
  whole package. The land's heights are smoothed without the sea's, so a coast by a deep sea stays up.

## Whose borders

Natural Earth draws who holds the ground. A map has to count each piece of it somewhere, and most tables count a few of them elsewhere, so it is a setting: `disputed`, on `countries` and on every way to make a map
panel. The panel holds it, so that no two parts of one map differ. The reference has every place in one table.

- **`"restored"`, the default**, counts six parts elsewhere, for one of two reasons.
    - The United Nations declared the change null or invalid. Crimea is in Ukraine: General Assembly resolution 68/262 (2014) says that the referendum there, "having no validity, cannot form the basis for any alteration of the
      status" of Crimea. The Golan Heights are in Syria: Security Council resolution 497 (1981) calls Israel's decision to impose its laws there "null and void and without international legal effect". East Jerusalem is in Palestine:
      resolution 478 (1980) says that the measures which alter the status of Jerusalem "are null and void". Northern Cyprus is in Cyprus, and the zone between the two sides with it: resolution 541 (1983) calls the
      declaration of its secession "legally invalid".
    - Western Sahara is whole, and a country of its own, because the United Nations lists it among the territories that do not govern themselves. It has made no such declaration there as in the others.
- **`"held"`** counts every part where Natural Earth does.
- **A mapping** puts any part in any country over the default.

It is a default and not a ruling. The resolutions say what is void. None says how a map should colour a place, and 478 names no country for East Jerusalem: that step is ours.

The rule was first put as ground that one state has taken from another by force since 1945. That takes in Aksai Chin and the western Paracels as well, about which the United Nations has made no such declaration, so the places are named one by
one and the reason for each is.

A disputed line is drawn broken whichever way its ground is counted. With `Land(broken=False)` it is drawn as any other, and one that lies inside a country as counted is left out. Scraps that the set has as countries and no table
does are with the country that they belong to or are leased from: Baikonur, Clipperton, the Coral Sea Islands, the bases on Cyprus, Guantánamo.

## The carried set

`natural-earth.npz`, 498 KB, of the survey at 1 to 10 million. The 1 to 50 million set comes to 262 KB and is as good for the world and a continent; on a sheet of one country, 2,400 pixels wide, its coasts of Greece and Iceland
are plainly made of straight pieces. A country is right to about a thousandth of its length, so one is as good as another at the size of its own sheet.

All that is in it is Natural Earth's and in the public domain: the outlines, the lakes and rivers, the names, and every city with its position and its people. Which way a river runs is ours, worked out with the heights of ETOPO 2022, which are CC0
and are not carried. The scripts and what they mend by hand are in `examples/pictures/data/world`; run on the sources, they give the set array for array.

## Coordinates in tests

`tests/architecture/test_coordinates.py` holds a pair of two-decimal degrees near Britain to a fixture's box, so that no private place gets in. An atlas is tested all over the Earth, with places to a whole degree or a tenth, which that
test does not take for a place, and which cannot name a house.

## Consequences

- No golden, pinned hash or docs image moves.
- A new contract, `maps and charts do not know each other`; none is loosened.
- The package is half a megabyte larger.
