# atlas

::: pyntpot.atlas
    options:
      show_root_heading: false
      members: false

## Where a place falls

::: pyntpot.atlas.MapPanel

::: pyntpot.atlas.Area

## Countries

A country is asked for by its name, its code or its continent. A table's rows are whole countries, so France's number is
French Guiana's too, unless the table has a row for that. What is painted is ground, so a `Land`, a `Sea` or a mask of South
America has French Guiana in it, as Africa's has Réunion and Mayotte, and Europe's has none of them. A map of a continent
takes no account of islands where nobody lives, such as the outlying ones of the United States, when it chooses how much to
show.

::: pyntpot.atlas.countries

::: pyntpot.atlas.parts_of

::: pyntpot.atlas.Disputed

::: pyntpot.atlas.Regions

::: pyntpot.atlas.Region

::: pyntpot.atlas.SharedLines

## Whose borders

The outlines are Natural Earth's, in the public domain, and Natural Earth draws who holds the ground. By default a few of
its parts count elsewhere, for one of two reasons: the United Nations declared the change null or invalid, or it lists the
place as a territory that does not govern itself.

| Place | Counted in | The United Nations' own words |
| --- | --- | --- |
| Crimea | Ukraine | [General Assembly resolution 68/262](https://en.wikisource.org/wiki/United_Nations_General_Assembly_Resolution_68/262): the referendum, "having no validity" |
| Golan Heights | Syria | [Security Council resolution 497](https://avalon.law.yale.edu/20th_century/un497.asp): Israel's decision is "null and void and without international legal effect" |
| East Jerusalem | Palestine | [Security Council resolution 478](https://en.wikisource.org/wiki/United_Nations_Security_Council_Resolution_478): measures that alter the city's status "are null and void" |
| Northern Cyprus, and the buffer zone | Cyprus | [Security Council resolution 541](https://en.wikisource.org/wiki/United_Nations_Security_Council_Resolution_541): the declaration is "legally invalid" |
| Western Sahara, whole | itself | one of the [Non-Self-Governing Territories](https://www.un.org/dppa/decolonization/en/nsgt) |

The resolutions say what is void, and not how a map should colour a place: that step is this package's, and so is the zone on
Cyprus. It is a default and not a ruling. `disputed="held"` counts every part where it is held, and a mapping puts any part in
any country:

```python
world = atlas.MapPanel.world(box, disputed="held")
world = atlas.MapPanel.world(box, disputed={"Crimea": "Russia", "Somaliland": "Somalia"})
```

The panel keeps the setting, so the land, the shading and the borders on one map agree. A line that Natural Earth marks as
disputed is drawn broken, in whichever country the ground counts; `Land(on, broken=False)` draws it as any other. A line
between two parts of one country is not drawn unless it is marked, so for Abkhazia's ask for the parts:
`Land(on, of=atlas.parts_of("Georgia"))`.

| Place | By default | `"held"` | Its part | Its line |
| --- | --- | --- | --- | --- |
| Crimea | Ukraine | Russia | `Crimea` | broken |
| Golan Heights | Syria | Israel | `Golan Heights` | broken |
| Northern Cyprus | Cyprus | a country, `CYN` | `Northern Cyprus` | broken |
| The buffer zone on Cyprus | Cyprus | by itself, `CNM` | `Cyprus No Mans Area` | broken |
| Donetsk, Luhansk, Kherson, Zaporizhzhia | Ukraine | Ukraine | not a part | none is drawn |
| West Bank and Gaza | Palestine, `PSE` | Palestine | `West Bank`, `Gaza` | broken |
| East Jerusalem | Palestine | Israel | `East Jerusalem` | broken |
| Western Sahara | a country, `ESH` | the part it holds in Morocco | `Western Sahara, held by Morocco` | broken with Morocco and between its parts, whole with Algeria and Mauritania |
| Taiwan | a country, `TWN` | the same | `Taiwan` | sea all round |
| Kosovo | a country, `XKX` | the same | `Kosovo` | whole |
| Somaliland | a country, `SOL` | the same | `Somaliland` | broken |
| Jammu and Kashmir | India | India | `Jammu and Kashmir` | broken |
| Azad Kashmir, Gilgit-Baltistan | Pakistan | Pakistan | `Azad Kashmir`, `Gilgit-Baltistan` | broken |
| Aksai Chin, the Shaksgam Valley | China | China | `Aksai Chin`, `Shaksgam Valley` | broken |
| Siachen Glacier | no country | the same | `Siachen Glacier` | broken |
| Arunachal Pradesh | India | India | `Arunachal Pradesh` | broken |
| Abkhazia, South Ossetia | Georgia | Georgia | `Abkhazia`, `South Ossetia` | none is drawn |
| Transnistria | Moldova | Moldova | `Transnistria` | none is drawn |
| Southern Kuril Islands | Russia | Russia | `Southern Kuril Islands` | sea all round |
| Hala'ib Triangle | Egypt | Egypt | `Hala'ib Triangle` | broken |
| Abyei | Sudan | Sudan | `Abyei` | broken |
| Essequibo | Guyana | Guyana | `Essequibo` | broken |
| Falkland Islands | a country, `FLK` | the same | `Falkland Islands` | sea all round |
| Gibraltar | a country, `GIB` | the same | `Gibraltar` | whole |
| Paracel Islands | China | China | `Paracel Islands` | sea all round |
| Spratly Islands, Scarborough Reef | no country | the same | `Spratly Islands`, `Scarborough Reef` | sea all round |

A country here is an area with a code and a row in most tables, and not a judgement of what is a state. For borders of
another year or another authority, read a file with `Regions.read`.

## Rivers and lakes by name

Every line of a river runs down its stream, whichever way it was surveyed, and says how many kilometres of river are above each
of its points. The set has the larger waters only, so there is no Tweed and no Windermere. A name that several rivers have is
refused with what to ask for, such as `"Colorado, Argentina"`; on a map that shows one of them, that one is meant.

A lake is a region, so whatever takes a country takes one:

```python
chad = atlas.lakes("Lake Chad")
sheet_of_it = atlas.MapPanel.of(box, chad)
```

::: pyntpot.atlas.rivers

::: pyntpot.atlas.RiverCourse

::: pyntpot.atlas.lakes

## Cities by name

The set has 1,195: the larger ones of every country, each capital, and more of the towns of Britain and Ireland. Each is on
the ground it stands on, so Sevastopol goes where `disputed` puts Crimea. A name that two have is refused with what to ask for,
such as `"Hyderabad, Pakistan"`; on a map that shows one of them, that one is meant. Its numbers of people say which city is
the larger, and are too old to paint data from. Every name, position and number of people is Natural Earth's, in the public
domain; what is mended by hand is listed with the scripts that make the set, in
[`examples/pictures/data/world`](https://github.com/findlaywebb/pyntpot/tree/main/examples/pictures/data/world).

::: pyntpot.atlas.cities

::: pyntpot.atlas.City

## Globe projections

::: pyntpot.atlas.EqualEarth

::: pyntpot.atlas.Azimuthal

::: pyntpot.atlas.Conic

::: pyntpot.atlas.Mercator

::: pyntpot.atlas.Globe

::: pyntpot.atlas.GlobeProjection

::: pyntpot.atlas.Seam

::: pyntpot.atlas.Cap

## Parts

::: pyntpot.atlas.Land

::: pyntpot.atlas.Sea

::: pyntpot.atlas.Rivers

::: pyntpot.atlas.Lakes

::: pyntpot.atlas.Cities

::: pyntpot.atlas.Names

::: pyntpot.atlas.Graticule

::: pyntpot.atlas.DegreeFrame

## Amounts

Every row of a table is on the map or is accounted for: a name that finds nothing, a country that is there twice, a row off
the map and an amount that is missing are each refused with the row's number, or shown as missing.

A colour is read as so much for each part of the ground it covers, so a map is shaded by a share, a rate or a density. A total
is a disc or dots, and what goes from one place to another is a band. For the first and for dots, the map keeps areas: a globe
and Mercator's map are refused, and `Shaded(accept_unequal_areas=True)` takes them.

A place too small for its dots, such as Hong Kong, has those that it has room for: `Dots.crowded` names it and the log says how
many it lacks. When over one in twenty of all the dots have no room, the table is refused.

A key has the colours of the part that it is a key to, whichever comes first in the chart: it names that part in its attribute
`pots_of`, as a key of your own can.

::: pyntpot.atlas.Shaded

::: pyntpot.atlas.StepsKey

::: pyntpot.atlas.Discs

::: pyntpot.atlas.Dots

::: pyntpot.atlas.Flows

::: pyntpot.atlas.AmountKey

::: pyntpot.atlas.hatched

## Surfaces

A surface is a number for every place, from an array that you have: the package carries none and reads no raster file. What is
drawn of one is smoothed to about a cell of it, or to what the page can show, and is bare where it has no number. Heights are in
any unit, over 0 on land and under 0 in the sea; the land's are smoothed without the sea's.

Lay colour first: `Tints` or a `Land` with a colour, then a `ReliefWash` over it, and a `Land` with none for the coast.

::: pyntpot.atlas.Surface

::: pyntpot.atlas.sampled

::: pyntpot.atlas.Isolines

::: pyntpot.atlas.Hachures

::: pyntpot.atlas.ReliefWash

::: pyntpot.atlas.Tints
