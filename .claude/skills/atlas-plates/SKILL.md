---
name: atlas-plates
description: Use when painting a country, a continent, an ocean, a globe or the whole Earth by hand, for its own beauty or to show a figure for each country. Triggers include "a map of Africa", "paint Iceland", "the Earth from space in watercolour", "a map with hachures", "old atlas map", "after Humboldt's isotherms", "an engraved sea chart", "shade each country by", "choropleth that looks printed", "bubble map", "flow map of migration", "earthquakes on a world map", "whose borders do we draw", "pyntpot.atlas". Not for the map of one walk or ride, which pyntpot.maps paints, and not for a map of a town or a lake, which period-data-graphics has.
---

# atlas-plates

Load `paint-a-picture` first. If the map shows numbers, load `period-data-graphics` too: how a claim is checked and a source credited is there.

## The one principle

**A map makes a claim about every place on it, and a reader checks the one they know.** The craft makes it look drawn. What makes it right is to know the answer for a few places beforehand, and to read them back off the finished picture. The faults below were on maps that looked well.

## Which part does it

`pyntpot.atlas` gives parts that go in a `pyntpot.charts.Chart` with the rest. Look here before you write a thing by hand: `docs/reference/atlas.md` has every part.

```python
from pyntpot import atlas, charts
```

| You want | Use |
| --- | --- |
| A place laid flat | `atlas.MapPanel`: `of` a country, `between` two meridians, `about` a point, a `globe`, the `world`. What it picks for you keeps areas; a `globe`, and `atlas.Mercator` where you ask for it, do not |
| Coasts, borders, a colour for the land | `atlas.Land`. `lakes=False` for coasts alone, `coast_dash_px=(1, 5)` for one in dots |
| Where land is, as a mask for wet paint | `MapPanel.mask(which, sheet)`, and `pyntpot.atlas.sampled` for a survey under every pixel |
| Rivers that widen to the sea, and lakes | `atlas.Rivers` and `atlas.Lakes`; `pyntpot.atlas.rivers` and `pyntpot.atlas.lakes` find one by name |
| Water-lines off the shores | `lined` on `atlas.Sea` and on `atlas.Lakes` |
| Colour in a band along the inside of a coast or a border | `edged_px` on `atlas.Land` |
| Mountains in strokes | `atlas.Hachures` |
| Mountains in wash | `atlas.ReliefWash`, after the part that colours the land |
| Heights or depths in colours, with a key | `atlas.Tints` and `atlas.StepsKey` |
| Lines of equal warmth, height, rain | `atlas.Isolines`. `figures_at` keeps its figures off your words |
| A share, a rate or a density for each country | `atlas.Shaded` and `atlas.StepsKey` |
| A total for each country | `atlas.Discs`, or `atlas.Dots`, one for so many |
| What goes from one place to another | `atlas.Flows` |
| Cities, each a dot with its name | `atlas.Cities`: up to a `rank`, `within=` a country, or by name. A town that the set has not is an `atlas.City` of your own |
| Names along the middle of a sea, a range or a desert; names of countries, level | `atlas.Names(on, ("seas", "mountains", "deserts"))` or `atlas.Names(on, "countries")`. `called={"FRA": "68"}` puts a figure in a country |
| A frame marked in degrees | `atlas.DegreeFrame`, and then `rim=None` on the `atlas.Graticule`. Not for a globe or the world |
| Another answer to whose ground it is | `disputed=` on the `MapPanel` |
| A mark at a place, a remark, a route | A `pyntpot.charts.Note` at a longitude and latitude; `MapPanel.at` and `MapPanel.lines` for ink of your own |

## Which kind of map

| The map is of | It looks like | Read |
| --- | --- | --- |
| Land and sea themselves | An engraving: hachures, a heavy coast, letters | [reference/engraved-maps.md](reference/engraved-maps.md) |
| The same | Wet paint, blue paper, a globe | [reference/wet-land.md](reference/wet-land.md) |
| A figure for each country | A stone's tints, bands, circles | [reference/data-maps.md](reference/data-maps.md) |
| Many places, or ways between them | Dabs and lines | [reference/points-and-flights.md](reference/points-and-flights.md) |

## In what order

1. Say the one idea. Find the period map, or say in the entry that you did not see it, and what "after" then rests on.
2. **Write down three to six places whose answer you know**: a summit, a river's mouth, a town's temperature, the largest country in the table.
3. Choose the panel, and turn it so that its cut falls where there is least. A colour or dots need a map that keeps areas.
4. Lay the parts: colour, then ink, then words. A wash over ink turns it brown.
5. Place the names in a fast proof of coast and words. Then look at 1:1.
6. Read the known places back off the finished file. Compare paint with the key's own samples and not with the colour in your script: it dries another colour.
7. **After any merge, open the new picture beside the approved one before you pin it.**

## Whose ground, and whom it leaves out

- **Follow the figures' own division of countries.** If the table has one row for Somalia and none for Somaliland, say so to the map: `disputed={"Somaliland": "Somalia"}`. Ruling it "no figure" is wrong. The defaults, and why, are on `docs/reference/atlas.md`.
- **Say on the sheet what is not counted**, if a reader would be misled without it: who is left out, what a band is not, the year the figures end. The rest goes in the entry.
- **Show a disputed place as the setting has it, and write no note about it**, on the sheet or in the entry: a map shows Crimea in Ukraine and does not say so. The reference page explains the setting.
- Names are those in common English use today, by one rule for the whole sheet.
- A country with no figure is hatched, and is in the key.

## Checks that caught real faults

- **Do the sum again without your own correction.** Lines of equal warmth lay 2.0 degrees north of Humboldt's points with our rate for height, and 0.5 without it: the finding was the rate, so the sheet does not print it.
- **Compare two things whose order you know.** The Ubangi was drawn heavier than the Congo it runs into: the river lines run either way, and we had taken them all to run downstream. `atlas.Rivers` turns them; lines of your own it cannot.
- **Measure from each name to its own mark and to the nearest other.** South Sudan's name stood beside another country's bands.
- **Read the extremes of a list before you paint it.** Two of the "earthquakes" were nuclear tests, at a depth of exactly 0.
- **Read every country's tone back against the key.** One step of colour was not one tone from west to east, and seven countries in a hundred read as the step above.
- **Look after a merge, though the tests are green.** Lakes appeared on a finished map: a pin is made from what is painted, and cannot say that it is wrong.

## Worked examples

`scripts/madagascar.py OUT`: tints, hachures, a coast, a key, names and a frame from the parts alone, 700 pixels wide in about 18 seconds, with four known places read back against the key, all four right. Weak points: its relief is too coarse for an island, so the scarp is a wall with square ends; and the towns' names are too small to read at that size. In the gallery, engraved:
- `examples/pictures/lines_of_warmth.py`: five lines after Humboldt, and his own points beside them.
- `examples/pictures/africa_in_hachures.py`: a continent with no countries, ranges, and rivers that widen.
- `examples/pictures/mediterranean_chart.py`: a sea chart, with depths that say they were not sounded.

In paint: `examples/pictures/earth_above_sahara.py`, a globe; and `iceland_wet.py` and `antarctica_ice.py`. Of figures: `carbon_in_electricity.py`, `where_refugees_live.py` and `people_in_circles.py`. Of places and ways: `earthquakes.py` and `godwits_year.py`. All are in `examples/pictures/`.

## Gotchas

- **"Mozambique Channel" ran straight through the key.** `atlas.Names` and `atlas.Cities` keep off the parts in `clear_of` and no others: give them the key, the title and each other.
- **A name moved to clear paper named another place.** Istanbul's, put where there was room, stood at the end of the Gulf of Izmit. A crowded name in its place is better than a clear one out of it.
- **An island in the ocean stood on the R of AFRICA and read as an accent.** Look at what lies under the title.
- **`key.drawn(manner)` said the samples were 30 pixels from where they were painted.** A chart sets its type by the sheet's width unless the manner has a `type_px`: give it one if you take a part to pieces.
- **A summit read off the grid was 1,560 metres and the mountain is 2,876.** A cell is a mean. Take a summit's height from a list of peaks.
- **A link in an entry, written from memory, was to another map.** Open each one.
