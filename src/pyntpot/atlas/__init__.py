"""Countries, continents and the whole Earth, laid flat and painted by hand, for their own sake or to show numbers.

A `MapPanel` is a box of the sheet with an `Area` laid flat in it: a country, a continent, a globe or the world. The parts
that stand on it are parts of a `pyntpot.charts.Chart`, which paints them in a manner beside its own: a `Note` stands
at a longitude and latitude, and `Lines`, `Shapes` and `FlowBand` on `MapPanel.page`.

`countries` finds a country or a continent by name or code, and `parts_of` what a country has pieces of, such as Wales;
`Disputed` says which country counts the ground that two claim. They give `Regions`, each a `Region`, as `Regions.read` does
from a GeoJSON file, and what they are made of is `SharedLines`.

A map is laid flat by `EqualEarth`, `Azimuthal` or `Conic`, which keep areas and are chosen for the place, or by
`Mercator` or `Globe` where they are asked for. A `GlobeProjection` of the caller's own says where it cuts the Earth: down a
`Seam` or round a `Cap`.

What is drawn: `Land`, `Sea` and a `Graticule`; and from a table, countries `Shaded` in steps, with their `StepsKey`; amounts
as `Discs`, or as `Dots`; and what goes from place to place as `Flows`. An `AmountKey` is the key to those three, and `hatched`
rules the sample for "no figures" in a key of the caller's own.

A `Surface` is a number for every place, from an array that the caller has: `Isolines` are the lines along which it is the same, as of warmth or
height, and `Dots` take one for how thick they are.

The package carries the outlines of Natural Earth, in the public domain, and opens no connection. It is not
`pyntpot.maps`, which paints a map of one route from streets and heights.

Invariants: longitude comes before latitude, both in degrees; a map that `MapPanel` chooses a projection for keeps areas.
"""

from pyntpot.atlas.amount_key import AmountKey
from pyntpot.atlas.carried import Disputed, countries, parts_of
from pyntpot.atlas.discs_part import Discs
from pyntpot.atlas.dots_part import Dots
from pyntpot.atlas.edges import Cap, Seam
from pyntpot.atlas.flows_part import Flows
from pyntpot.atlas.graticule_part import Graticule
from pyntpot.atlas.hatching import hatched
from pyntpot.atlas.isolines_part import Isolines
from pyntpot.atlas.land_part import Land
from pyntpot.atlas.map_panel import Area, MapPanel
from pyntpot.atlas.projections import (
    Azimuthal,
    Conic,
    EqualEarth,
    Globe,
    GlobeProjection,
    Mercator,
)
from pyntpot.atlas.regions import Region, Regions
from pyntpot.atlas.sea_part import Sea
from pyntpot.atlas.shaded_part import Shaded
from pyntpot.atlas.shared_lines import SharedLines
from pyntpot.atlas.steps_key import StepsKey
from pyntpot.atlas.surface import Surface

__all__: list[str] = [
    "AmountKey",
    "Area",
    "Azimuthal",
    "Cap",
    "Conic",
    "Discs",
    "Disputed",
    "Dots",
    "EqualEarth",
    "Flows",
    "Globe",
    "GlobeProjection",
    "Graticule",
    "Isolines",
    "Land",
    "MapPanel",
    "Mercator",
    "Region",
    "Regions",
    "Sea",
    "Seam",
    "Shaded",
    "SharedLines",
    "StepsKey",
    "Surface",
    "countries",
    "hatched",
    "parts_of",
]
