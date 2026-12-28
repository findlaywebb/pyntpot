"""The top-level package and each layer package export exactly their public names."""

import importlib

import pytest

import pyntpot

from support.atlas_names import ATLAS_PUBLIC

PUBLIC: tuple[str, ...] = (
    "Track",
    "Basemap",
    "Style",
    "Plates",
    "Lettering",
    "Annotations",
    "fetch",
    "paint",
    "letter",
    "compose",
    "Sheet",
    "Brush",
    "Canvas",
    "stamp",
    "wash",
    "composite",
    "Hand",
    "__version__",
)

INK_PUBLIC: tuple[str, ...] = (
    "BEHAVIOURS",
    "INK_TONES",
    "Impression",
    "bokashi",
    "cut_block",
    "emboss",
    "print_block",
    "wood_grain",
    "PAINTERS_PIGMENTS",
    "PAINTERS_TRANSPARENCY",
    "PAPERS",
    "PIGMENTS",
    "PIGMENT_REGISTRY",
    "TRANSPARENCY",
    "Along",
    "Behaviour",
    "Blooms",
    "Box",
    "Brush",
    "BrushMark",
    "BrushStroke",
    "BrushStyle",
    "Canvas",
    "Casing",
    "Colour",
    "Dip",
    "Flow",
    "Glow",
    "Grade",
    "Gradient",
    "Group",
    "Handling",
    "HatchedRows",
    "LayFill",
    "LayStroke",
    "Light",
    "LineChange",
    "LineDistances",
    "Looseness",
    "PaperStyle",
    "Pen",
    "PenCasing",
    "Pigment",
    "PigmentLayer",
    "PigmentRegistry",
    "Point",
    "Recipe",
    "Reserve",
    "Selector",
    "Shadow",
    "Shape",
    "Sheet",
    "TintKind",
    "Tuft",
    "Variation",
    "WashOptions",
    "WashStyle",
    "WetWash",
    "arrow",
    "blurred",
    "box_lines",
    "brace",
    "brush_from_id",
    "brush_ids",
    "brush_mark",
    "casing",
    "charge",
    "composite",
    "dashes",
    "drawing_layers",
    "edge_distance",
    "engraved_border",
    "fill_paths",
    "filled",
    "fluid_modulate",
    "glow",
    "grid_lines",
    "hand_colour",
    "hatch",
    "hatch_rows",
    "ink_aux",
    "ink_density",
    "ink_lines",
    "lay_strokes",
    "line_distances",
    "misfit",
    "paint_by_recipe",
    "paint_drawing",
    "paper_plate",
    "pastel",
    "pen_casing",
    "pigment",
    "pigment_densities",
    "placed",
    "ramp",
    "read_recipe",
    "read_svg",
    "redraw",
    "redraw_line",
    "reserve",
    "resist",
    "resized",
    "rgb",
    "rise_angle",
    "ruled",
    "salt",
    "save_image",
    "select",
    "separated",
    "shadow",
    "spatter",
    "stamp",
    "stamp_along",
    "stipple",
    "tint",
    "vary",
    "warp",
    "wash",
    "wash_cells",
    "write_svg",
)

LETTERS_PUBLIC: tuple[str, ...] = (
    "CRAYONED",
    "ENGRAVED",
    "PENCILLED",
    "PENNED",
    "Align",
    "FaceStyle",
    "Hand",
    "HandStyle",
    "InkingStyle",
    "LabelStyle",
    "LabelledLines",
    "Mark",
    "NibGroups",
    "NibStyle",
    "NibSurface",
    "Setting",
    "TickStyle",
    "Turned",
    "axis",
    "face_names",
    "inscribe",
    "label_grid",
    "leader",
    "letter_over",
    "lettering_density",
    "measure_setting",
    "mixed_line",
    "nib_plate",
    "nib_rgba",
    "paint_brush_sheet",
    "paint_pigment_sheet",
    "paint_word",
    "paragraph",
    "scale_bar",
    "write_over",
)

MAPS_PUBLIC: tuple[str, ...] = (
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
    "FetchError",
    "FetchMargins",
    "FeatureMember",
    "FeatureNode",
    "FeaturePayload",
    "FeatureRelation",
    "FeatureWay",
    "Features",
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
    "draw_comparison",
    "compose",
    "fetch",
    "draw_placement",
    "letter",
    "paint",
    "placement_report",
    "vector_layers",
)

CHARTS_PUBLIC: tuple[str, ...] = (
    "COPPER_ENGRAVING",
    "GOUACHE",
    "LITHOGRAPH",
    "Axis",
    "Bars",
    "Between",
    "Categories",
    "Chart",
    "ChartLayers",
    "ChartPart",
    "Coil",
    "Coloured",
    "Colouring",
    "Curve",
    "Dates",
    "Dial",
    "Drawn",
    "Faces",
    "FlowBand",
    "Frame",
    "Grid",
    "Inked",
    "Key",
    "Linear",
    "Log",
    "Manner",
    "Lines",
    "Shapes",
    "Measure",
    "Note",
    "Panel",
    "PanelLike",
    "Paragraph",
    "PenName",
    "Pens",
    "ScaleBar",
    "Spans",
    "Striped",
    "Tallies",
    "Title",
    "Tone",
    "Wedges",
    "chart_layers",
    "paint_chart",
)

LAYERS: dict[str, tuple[str, ...]] = {
    "pyntpot.ink": INK_PUBLIC,
    "pyntpot.letters": LETTERS_PUBLIC,
    "pyntpot.charts": CHARTS_PUBLIC,
    "pyntpot.atlas": ATLAS_PUBLIC,
    "pyntpot.maps": MAPS_PUBLIC,
}


def test_all_is_exactly_the_public_names() -> None:
    """`pyntpot.__all__` holds the pinned public names and no others."""
    assert set(pyntpot.__all__) == set(PUBLIC)
    assert len(pyntpot.__all__) == len(PUBLIC)


@pytest.mark.parametrize("name", PUBLIC, ids=PUBLIC)
def test_every_public_name_resolves(name: str) -> None:
    """Each public name is an attribute of the top-level package."""
    assert getattr(pyntpot, name) is not None


def test_version_is_a_dotted_release() -> None:
    """`__version__` is the installed distribution's dotted version string."""
    assert pyntpot.__version__.split(".")[0].isdigit()


def test_sheet_constructs_from_the_top_level() -> None:
    """`pyntpot.Sheet(w=64, h=64, gran_px=8.0)` constructs a sheet."""
    assert pyntpot.Sheet(w=64, h=64, gran_px=8.0) is not None


@pytest.mark.parametrize("module", LAYERS, ids=["ink", "letters", "charts", "atlas", "maps"])
def test_each_layer_all_is_exactly_its_public_names(module: str) -> None:
    """Each layer package's `__all__` holds its pinned public names and no others."""
    package = importlib.import_module(module)
    assert set(package.__all__) == set(LAYERS[module])
    assert len(package.__all__) == len(LAYERS[module])


@pytest.mark.parametrize("module", LAYERS, ids=["ink", "letters", "charts", "atlas", "maps"])
def test_every_layer_public_name_resolves(module: str) -> None:
    """Each pinned layer name is an attribute of its package."""
    package = importlib.import_module(module)
    for name in LAYERS[module]:
        assert getattr(package, name) is not None, name


def test_the_provider_errors_are_the_providers_own() -> None:
    """`pyntpot.maps` exports the errors the providers raise, the budget refusal a `ProviderError`."""
    maps = importlib.import_module("pyntpot.maps")
    base = importlib.import_module("pyntpot.maps.providers.base")
    assert maps.ProviderError is base.ProviderError
    assert maps.ProviderBudgetExceededError is base.ProviderBudgetExceededError
    assert issubclass(maps.ProviderBudgetExceededError, maps.ProviderError)
