"""How an SVG element is painted: its presentation properties, read, refused or ignored.

Key names: `Look`, the inherited properties at one element, with the paint they resolve to;
`own_properties`, what one element sets, from its attributes and its `style`;
`refuse_effects`, which rejects a property that would change the picture and is not read.

It reads `fill`, `stroke`, `stroke-width`, `fill-rule`, `color`, `display` and `visibility`.
It refuses any opacity below 1, dashes, markers, clips, masks, filters and blend modes, and
geometry or a transform given in `style`. Every other property is ignored: line caps, joins
and `paint-order` among them, because a brush makes its own ends.

Invariants: a value that cannot be read raises `ValueError`; none falls back to a default.
"""

from collections.abc import Mapping
from dataclasses import dataclass, field

from PIL import ImageColor

from pyntpot.ink.colour import Colour
from pyntpot.ink.svg_grammar import length, numbers

#: The properties an element passes to its children, with what each starts as.
_INHERITED: dict[str, str] = {
    "fill": "black",
    "stroke": "none",
    "stroke-width": "1",
    "fill-rule": "nonzero",
    "color": "black",
    "visibility": "visible",
    "fill-opacity": "1",
    "stroke-opacity": "1",
    "stroke-dasharray": "none",
}
#: The properties that change the picture and are not read, with the value that changes nothing.
_EFFECTS: dict[str, str] = {
    "clip-path": "none",
    "filter": "none",
    "marker": "none",
    "marker-start": "none",
    "marker-mid": "none",
    "marker-end": "none",
    "mask": "none",
    "mask-image": "none",
    "mix-blend-mode": "normal",
    "offset-path": "none",
    "rotate": "none",
    "scale": "none",
    "transform-origin": "0 0",
    "translate": "none",
    "vector-effect": "none",
}
#: What `style` may not set: geometry, which is read from attributes, and the reset of everything.
_NOT_IN_STYLE = frozenset(
    {"all", "cx", "cy", "d", "height", "r", "rx", "ry", "transform", "width", "x", "y"}
)
_READ = {*_INHERITED, *_EFFECTS, "display", "opacity"}


def own_properties(attributes: Mapping[str, str]) -> dict[str, str]:
    """The properties one element sets, lower-case, its `style` over its attributes.

    Args:
        attributes: The element's attributes, by name.

    Returns:
        Each property this reader reads or refuses that the element sets; `inherit` on an
        inherited property is left out, which is what it means.

    Raises:
        ValueError: When `style` is not a plain list of declarations, or sets geometry.
    """
    out = {name: value for name, value in attributes.items() if name in _READ}
    out |= _declarations(attributes.get("style", ""))
    lowered = {name: value.strip().lower() for name, value in out.items()}
    return {
        name: value
        for name, value in lowered.items()
        if not (value == "inherit" and name in _INHERITED)
    }


def _declarations(style: str) -> dict[str, str]:
    """The declarations of a `style` attribute that are read or refused, by property."""
    if "/*" in style or "\\" in style:
        raise ValueError("a style with a comment or an escape is not read")
    out: dict[str, str] = {}
    for declaration in style.split(";"):
        if not declaration.strip():
            continue
        name, colon, value = declaration.partition(":")
        name = name.strip().lower()
        if not colon:
            raise ValueError(f"{declaration.strip()!r} is not a style declaration")
        if name in _NOT_IN_STYLE:
            raise ValueError(f"{name} is not read from a style; give it as an attribute")
        if name in _READ:
            out[name] = value
    return out


def refuse_effects(own: Mapping[str, str]) -> None:
    """Refuse the properties that would change the picture and are not read.

    Args:
        own: What the element sets, from `own_properties`.

    Raises:
        ValueError: When one of them is set to anything but the value that changes nothing.
    """
    for name, harmless in _EFFECTS.items():
        if own.get(name, harmless) != harmless:
            raise ValueError(f"{name} is not supported: {own[name]!r}")
    _refuse_translucent("opacity", own.get("opacity", "1"))


def _refuse_translucent(name: str, value: str) -> None:
    """Refuse an opacity below 1."""
    percent = value.endswith("%")
    found = numbers(value.removesuffix("%"))
    if len(found) != 1:
        raise ValueError(f"{name} is not a number: {value!r}")
    if found[0] < (100 if percent else 1):
        raise ValueError(f"{name} below 1 is not supported: {value!r}")


@dataclass(frozen=True)
class Look:
    """The inherited properties at one element, and the paint they come to.

    Attributes:
        values: Each inherited property's value, lower-case.
    """

    values: Mapping[str, str] = field(default_factory=lambda: _INHERITED)

    def under(self, own: Mapping[str, str]) -> "Look":
        """The look of a child that sets `own`."""
        return Look({name: own.get(name, value) for name, value in self.values.items()})

    @property
    def visible(self) -> bool:
        """Whether the element itself is painted; its children may still be."""
        value = self.values["visibility"]
        if value not in {"visible", "hidden", "collapse"}:
            raise ValueError(f"visibility is not a value SVG has: {value!r}")
        return value == "visible"

    @property
    def evenodd(self) -> bool:
        """Whether the fill rule is `evenodd`."""
        value = self.values["fill-rule"]
        if value not in {"nonzero", "evenodd"}:
            raise ValueError(f"fill-rule is not a value SVG has: {value!r}")
        return value == "evenodd"

    def fill(self) -> Colour | None:
        """The fill colour, or None when the element is not filled."""
        return self._paint("fill")

    def stroke(self) -> tuple[Colour | None, float]:
        """The stroke's colour and its width, or None and 0 when there is none."""
        width = length(self.values["stroke-width"])
        if width < 0:
            raise ValueError(f"stroke-width is negative: {width:g}")
        colour = self._paint("stroke") if width else None
        if colour is None:
            return None, 0.0
        if self.values["stroke-dasharray"] != "none":
            raise ValueError("stroke-dasharray is not supported: a brush lays a whole line")
        return colour, width

    def _paint(self, name: str) -> Colour | None:
        """The colour `fill` or `stroke` comes to, or None for no paint."""
        value = self.values[name]
        if value == "currentcolor":
            value = self.values["color"]
        if value in {"none", "transparent"}:
            return None
        colour = _colour(name, value)
        _refuse_translucent(f"{name}-opacity", self.values[f"{name}-opacity"])
        return colour


def _colour(name: str, value: str) -> Colour:
    """One CSS colour as the engine's own, refused when it is not solid."""
    if value.startswith("url("):
        raise ValueError(f"{name} is not one colour (a gradient or a pattern): {value!r}")
    try:
        channels = ImageColor.getrgb(value)
    except ValueError as exc:
        raise ValueError(f"{name} is not a colour this reads: {value!r}") from exc
    if len(channels) > 3 and channels[3] != 255:  # noqa: PLR2004 - alpha is the fourth byte
        raise ValueError(f"{name} is not an opaque colour: {value!r}")
    red, green, blue = (min(channel, 255) for channel in channels[:3])
    return Colour(f"#{red:02x}{green:02x}{blue:02x}")
