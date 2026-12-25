"""Route maps: fetching, painting, lettering and composing.

Exports the map types `Track`, `Basemap`, `Style`, `Plates`, `Lettering`,
`Annotations` and its `JournalNote`, the stages `fetch`, `paint`, `letter` and `compose`, `FetchError`, the
fetch cache `Cache` and its `FetchMargins`, the shipped providers `OverpassFeatures` and `OpenTopoData` and the
errors they raise, `ProviderError` and `ProviderBudgetExceededError`, and two cache
readers for a caller that chooses or draws for itself: `candidate_export`, what a track
passes, and `vector_layers`, which builds `VectorLayers`, the basemap's layers as SVG
path data. The other candidate modules and the command line are reached through their
own modules, not exported here.

The seven map style groups sit beside `Style`, one per field of it: `CardStyle`,
`RibbonStyle`, `CoverStyle`, `RouteStyle`, `BasemapStyle`, `LetteringStyle` and
`RouteInkStyle`. `PlacementStyle`, held by `LetteringStyle.placement`, is what a name is charged
for where it sits. `CoverPigment` is one entry of `CoverStyle.pigments`: a colour with its own
transparency. `EffectStack` is the casing, glow and shadow of one line class, which a theme
sets in its `line_effects` table and which sit in `BasemapStyle.line_effects` and
`RouteInkStyle.effects`. A theme that cannot be loaded raises `ThemeError`, which holds every
`ThemeProblem` found, each located by file, key and line. `Palette` is a named set of colour
aliases, packaged or read from a YAML or GIMP `.gpl` file, which a theme chooses with `palette:`. `Features` and `Elevation` are
the protocols a caller's own provider satisfies, and `ElevationGrid` is what an elevation provider returns.
`FeaturePayload` is what a features provider returns: `FeatureNode`, `FeatureWay` and
`FeatureRelation` elements, a relation's rings each a `FeatureMember`. `Landmark`,
`SpanRequest`, `MAX_NOTES` and `MAX_NOTE_CHARS` sit beside `Annotations`, the parts and
limits of a caller's request. The records `fetch`, `paint` and `letter` hand back are
exported so a caller can read them: `Card`, `Credit`, `Manifest`, `DarkGrid`,
`BoundingBox`, `Layers`, `River`, `Road`, `Bridge`, `ElevationPatch`, `Line`, `Projection`,
`Label`, `Span`, `VectorArea`, `VectorLine`, `HillshadeBand` and `HillshadeImage`.

`placement_report` says why each name went where it did, as a `PlacementReport` of one
`NameReport` a name, each seat a `SeatReport` with its cost by term, and the card's
`PlacementMetrics`; `draw_placement` draws a report over a card.
`compare_placements` gives a `NameMove` for each name two reports seat differently, and
`draw_comparison` crops both cards round them.
"""

from pyntpot.maps.annotations import (
    MAX_NOTE_CHARS,
    MAX_NOTES,
    Annotations,
    JournalNote,
    Landmark,
    SpanRequest,
)
from pyntpot.maps.basemap import Basemap, Bridge, ElevationPatch, Layers, Line, River, Road
from pyntpot.maps.cache import Cache, FetchError, FetchMargins
from pyntpot.maps.candidates.export import candidate_export
from pyntpot.maps.card import Card
from pyntpot.maps.cover_pigment import CoverPigment
from pyntpot.maps.credit import Credit
from pyntpot.maps.lettering.explain import draw_placement, placement_report
from pyntpot.maps.lettering.label import Label, Span
from pyntpot.maps.lettering.pipeline import Lettering, letter
from pyntpot.maps.lettering.placement_compare import (
    NameMove,
    compare_placements,
    draw_comparison,
)
from pyntpot.maps.lettering.placement_report import (
    NameReport,
    PlacementMetrics,
    PlacementReport,
    SeatReport,
)
from pyntpot.maps.lettering_style import LetteringStyle
from pyntpot.maps.line_effects import EffectStack
from pyntpot.maps.pipeline import compose, fetch, paint
from pyntpot.maps.plates import DarkGrid, Manifest, Plates
from pyntpot.maps.projection import Projection
from pyntpot.maps.providers.base import (
    Elevation,
    ElevationGrid,
    Features,
    ProviderBudgetExceededError,
    ProviderError,
)
from pyntpot.maps.providers.opentopodata import OpenTopoData
from pyntpot.maps.providers.overpass import OverpassFeatures
from pyntpot.maps.providers.payload import (
    FeatureMember,
    FeatureNode,
    FeaturePayload,
    FeatureRelation,
    FeatureWay,
)
from pyntpot.maps.style import Style
from pyntpot.maps.style_groups import (
    BasemapStyle,
    CardStyle,
    CoverStyle,
    RibbonStyle,
    RouteInkStyle,
    RouteStyle,
)
from pyntpot.maps.style_placement import PlacementStyle
from pyntpot.maps.theme_errors import ThemeError, ThemeProblem
from pyntpot.maps.theme_palette import Palette
from pyntpot.maps.track import BoundingBox, Track
from pyntpot.maps.vector_layer_build import (
    HillshadeBand,
    HillshadeImage,
    VectorArea,
    VectorLayers,
    VectorLine,
    vector_layers,
)

__all__: list[str] = [
    "MAX_NOTES",
    "MAX_NOTE_CHARS",
    "Annotations",
    "Basemap",
    "BasemapStyle",
    "BoundingBox",
    "Bridge",
    "Cache",
    "Card",
    "CardStyle",
    "CoverPigment",
    "CoverStyle",
    "Credit",
    "DarkGrid",
    "EffectStack",
    "Elevation",
    "ElevationGrid",
    "ElevationPatch",
    "FeatureMember",
    "FeatureNode",
    "FeaturePayload",
    "FeatureRelation",
    "FeatureWay",
    "Features",
    "FetchError",
    "FetchMargins",
    "HillshadeBand",
    "HillshadeImage",
    "JournalNote",
    "Label",
    "Landmark",
    "Layers",
    "Lettering",
    "LetteringStyle",
    "Line",
    "Manifest",
    "NameMove",
    "NameReport",
    "OpenTopoData",
    "OverpassFeatures",
    "Palette",
    "PlacementMetrics",
    "PlacementReport",
    "PlacementStyle",
    "Plates",
    "Projection",
    "ProviderBudgetExceededError",
    "ProviderError",
    "RibbonStyle",
    "River",
    "Road",
    "RouteInkStyle",
    "RouteStyle",
    "SeatReport",
    "Span",
    "SpanRequest",
    "Style",
    "ThemeError",
    "ThemeProblem",
    "Track",
    "VectorArea",
    "VectorLayers",
    "VectorLine",
    "candidate_export",
    "compare_placements",
    "compose",
    "draw_comparison",
    "draw_placement",
    "fetch",
    "letter",
    "paint",
    "placement_report",
    "vector_layers",
]
