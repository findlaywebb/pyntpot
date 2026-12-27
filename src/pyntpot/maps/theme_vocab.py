"""What a theme may name: each dict field's keys, the brush-id fields and the colour patterns.

Key names: `VOCABULARIES`, the keys a theme may give each dict-valued field, by key path,
computed from the group defaults so a new class or pigment needs no edit here;
`BRUSH_ID_FIELDS`, the key paths whose values are brush ids; `FACE_FIELD`, the face's; `LOADER_FIELDS`, the group fields
only the top-level `line_effects` and `casing_unions` tables set, each with the key that sets it;
`COVER_ORDER_FIELD`, the key path of the list that names every cover class once;
`COLOUR_PATTERN` and `ALIAS_PATTERN`, the shapes of a hex colour and of a colour alias. A `*` in a key path stands
for every entry of a dict field. Which fields hold colours is read from the model: they are
typed `Colour`.

Checks nothing itself: the checker reads these. Imports the style groups, never the style
model or the `pyntpot.maps` package, which import the loader.

Invariants: each vocabulary is the set of keys its readers look up, and a `brush_overrides`
entry's keys are the keys the sheet brush reads; no key path appears twice in
`BRUSH_ID_FIELDS`.
"""

from pyntpot.ink.brush import BRUSH_OVERRIDE_KEYS
from pyntpot.ink.brush_sheet import BRUSH_COLOURS
from pyntpot.ink.brush_style import BrushStyle
from pyntpot.ink.pigment_table import ROLE_PIGMENTS
from pyntpot.maps.style_groups import CoverStyle

_COVER = CoverStyle()
_BRUSH = BrushStyle()

#: The pigment keys: a cover class's pigment and its separating partner are keyed alike.
_PIGMENTS = frozenset(p.name for p in ROLE_PIGMENTS)

#: The `brush_overrides` entries a caller names itself: the route's pen and the label nib.
_CALLER_OVERRIDES = frozenset({"route", "label"})

#: The keys a theme may give each dict-valued field, by key path; `*` is every entry.
VOCABULARIES: dict[tuple[str, ...], frozenset[str]] = {
    ("wash", "separation_pigments"): _PIGMENTS,
    ("cover", "pigments"): _PIGMENTS,
    ("cover", "cover_cfg"): frozenset(_COVER.cover_cfg),
    ("brush", "river_curve"): frozenset(_BRUSH.river_curve),
    ("brush", "brushes"): frozenset(_BRUSH.brushes),
    ("brush", "brush_width_px"): frozenset(_BRUSH.brush_width_px),
    ("brush", "brush_overrides"): frozenset(_BRUSH.brushes)
    | {cls.lower() for cls in BRUSH_COLOURS}
    | _CALLER_OVERRIDES,
    ("brush", "brush_overrides", "*"): BRUSH_OVERRIDE_KEYS,
}

#: The key paths whose values are brush ids, which must name a cell on the brush sheet.
BRUSH_ID_FIELDS: tuple[tuple[str, ...], ...] = (
    ("brush", "brushes", "*"),
    ("route", "route_pen_brush"),
    ("nib", "label_brush"),
    ("nib", "label_leader_brush"),
    ("basemap", "water_line_brush"),
)

#: The key path of the face, a name the package carries or the path of a font file.
FACE_FIELD: tuple[str, str] = ("face", "label_face")

#: The key path of the painting order, a list that names every cover class exactly once.
COVER_ORDER_FIELD: tuple[str, str] = ("cover", "cover_order")

#: The group fields a theme sets only through a top-level table (`line_effects` or
#: `casing_unions`), by key path, each with the key that sets it: naming one inside its group is a located error, and the
#: schema and the field-table pins leave them out. They have no vocabulary, because the checker
#: of `line_effects` and `casing_unions` reads the line classes.
LOADER_FIELDS: dict[tuple[str, str], str] = {
    ("basemap", "line_effects"): "line_effects.<class>",
    ("route_ink", "effects"): "line_effects.route",
    ("basemap", "casing_unions"): "casing_unions",
}

#: The regular expression a colour string must match in full: `#` and six hexadecimal digits.
COLOUR_PATTERN = "^#[0-9a-fA-F]{6}$"

#: The regular expression an alias must match in full: lower-case words joined by single `_`,
#: so every alias is its own normal form under the `.gpl` rule.
ALIAS_PATTERN = "^[a-z][a-z0-9]*(_[a-z0-9]+)*$"
