"""How an SVG element is painted: its presentation properties, read, refused or ignored.

Key names: `Look`, the inherited properties at one element, with the `Paint` and the `Dashing` they
come to; `own_properties`, what one element sets, from its attributes, the rules of a style sheet and
its `style`; `declarations`, a list of CSS declarations; `colour_of`, one CSS colour;
`refuse_effects`, which rejects a property that would change the picture and is not read.

It reads `fill`, `stroke`, `stroke-width`, `fill-rule`, `color`, `display`, `visibility`, the three
opacities, dashes, line caps and a gradient's stops. It refuses markers, clips, masks, filters and
blend modes, and geometry or a transform given in a style. Every other property is ignored:
line joins and `paint-order` among them, because a brush makes its own corners.

Invariants: a value that cannot be read raises `ValueError`; none falls back to a default.
"""

import re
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
    "stroke-dashoffset": "0",
    "stroke-linecap": "butt",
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
#: What a style may not set: geometry, which is read from attributes, and the reset of everything.
_NOT_IN_STYLE = frozenset(
    {"all", "cx", "cy", "d", "height", "r", "rx", "ry", "transform", "width", "x", "y"}
)
_READ = {*_INHERITED, *_EFFECTS, "display", "opacity", "stop-color", "stop-opacity"}
#: A paint that stands elsewhere in the file, and what to paint if it does not.
_REFERENCE = re.compile(r"""url\(\s*(["']?)#([^"')\s]+)\1\s*\)\s*(.*)""", re.IGNORECASE | re.DOTALL)
#: A colour as a function of its channels, `rgb` or `hsl`.
_FUNCTION = re.compile(r"(rgb|hsl)a?\(([^()]*)\)")
_CHANNELS = 3
_OPAQUE = 255


def own_properties(
    attributes: Mapping[str, str], ruled: Mapping[str, str] | None = None
) -> dict[str, str]:
    """The properties one element sets, its `style` over a style sheet's rules over its attributes.

    Args:
        attributes: The element's attributes, by name.
        ruled: What the file's style sheets set on it.

    Returns:
        Each property this reader reads or refuses that the element sets, lower-case save for a
        reference, whose id has a case; `inherit` on an inherited property is left out, which is
        what it means.

    Raises:
        ValueError: When `style` is not a plain list of declarations, or sets geometry.
    """
    out = {name: value for name, value in attributes.items() if name in _READ}
    out |= ruled or {}
    style = attributes.get("style", "")
    if "/*" in style:
        raise ValueError("a style with a comment or an escape is not read")
    out |= declarations(style)
    plain = {name: _lowered(value.strip()) for name, value in out.items()}
    return {
        name: value
        for name, value in plain.items()
        if not (value == "inherit" and name in _INHERITED)
    }


def _lowered(value: str) -> str:
    """A value in lower case, unless it names another element."""
    lower = value.lower()
    return value if lower.startswith("url(") else lower


def declarations(style: str) -> dict[str, str]:
    """The declarations of a style that are read or refused, by property.

    Args:
        style: CSS declarations, parted by semicolons, without comments.

    Returns:
        The value of each, as it is written.

    Raises:
        ValueError: When it is not a plain list of declarations, or sets geometry.
    """
    if "\\" in style:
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
            if "!" in value:
                raise ValueError(f"!important is not read: {declaration.strip()!r}")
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


def opacity_of(name: str, value: str) -> float:
    """One opacity.

    Args:
        name: The property it is.
        value: A number or a percentage.

    Returns:
        The opacity, 0 to 1: what is past either end is brought to it, as CSS does.

    Raises:
        ValueError: When it is neither.
    """
    percent = value.endswith("%")
    found = numbers(value.removesuffix("%"))
    if len(found) != 1:
        raise ValueError(f"{name} is not a number: {value!r}")
    return min(max(found[0] / (100 if percent else 1), 0.0), 1.0)


def colour_of(name: str, value: str) -> tuple[Colour, float]:
    """One CSS colour, and how opaque it is.

    Args:
        name: The property it is.
        value: The colour, lower-case.

    Returns:
        The colour as the engine has it, and its opacity from 0 to 1.

    Raises:
        ValueError: When it is not one this reads.
    """
    if value == "transparent":
        return Colour("#000000"), 0.0
    plain, opacity = value, 1.0
    if (called := _FUNCTION.fullmatch(value)) is not None:
        # Pillow reads a fourth channel as a byte, where CSS has a share.
        *channels, alpha = re.split(r"\s*[\s,/]\s*", called[2].strip())
        if len(channels) == _CHANNELS:
            plain, opacity = f"{called[1]}({','.join(channels)})", opacity_of(name, alpha)
        elif "," not in value:
            plain = f"{called[1]}({','.join([*channels, alpha])})"
    try:
        red, green, blue, *byte = (min(one, _OPAQUE) for one in ImageColor.getrgb(plain))
    except ValueError as exc:
        raise ValueError(f"{name} is not a colour this reads: {value!r}") from exc
    return Colour(f"#{red:02x}{green:02x}{blue:02x}"), byte[0] / _OPAQUE if byte else opacity


@dataclass(frozen=True)
class Paint:
    """What a fill or a stroke is painted in.

    Attributes:
        colour: Its colour, or None when it is an element's of the file, or nothing.
        opacity: How opaque it is, all that applies multiplied together. 0 is no paint.
        reference: The `id` of the element that says, when one does.
    """

    colour: Colour | None = None
    opacity: float = 0.0
    reference: str = ""


@dataclass(frozen=True)
class Dashing:
    """How a stroke is broken, in the element's own units.

    Attributes:
        pattern: A dash, a gap, a dash and so on; empty for a whole line.
        start: How far into the pattern the line starts.
        cap: `"butt"`, `"round"` or `"square"`.
    """

    pattern: tuple[float, ...]
    start: float
    cap: str

    @property
    def shows_dots(self) -> bool:
        """Whether a line of no length is seen: by its cap, and whole, as a dash starts on a length."""
        return self.cap != "butt" and not self.pattern


@dataclass(frozen=True)
class Look:
    """The inherited properties at one element, and the paint they come to.

    Attributes:
        values: Each inherited property's value.
        opacity: The element's own opacity times that of everything it stands in.
    """

    values: Mapping[str, str] = field(default_factory=lambda: _INHERITED)
    opacity: float = 1.0

    def under(self, own: Mapping[str, str]) -> "Look":
        """The look of a child that sets `own`."""
        values = {name: own.get(name, value) for name, value in self.values.items()}
        return Look(values, self.opacity * opacity_of("opacity", own.get("opacity", "1")))

    @property
    def visible(self) -> bool:
        """Whether the element itself is painted; its children may still be."""
        return self._one_of("visibility", "visible", "hidden", "collapse") == "visible"

    @property
    def evenodd(self) -> bool:
        """Whether the fill rule is `evenodd`."""
        return self._one_of("fill-rule", "nonzero", "evenodd") == "evenodd"

    def fill(self) -> Paint:
        """What the element is filled with."""
        return self._paint("fill")

    def stroke(self) -> tuple[Paint, float]:
        """What the element is stroked with, and how wide: 0 when it is not."""
        width = length(self.values["stroke-width"])
        if width < 0:
            raise ValueError(f"stroke-width is negative: {width:g}")
        paint = self._paint("stroke") if width else Paint()
        if paint.reference:
            raise ValueError(f"a gradient on a stroke is not supported: {self.values['stroke']!r}")
        return paint, width if paint.opacity else 0.0

    def dashing(self) -> Dashing:
        """How the stroke is broken."""
        cap = self._one_of("stroke-linecap", "butt", "round", "square")
        value = self.values["stroke-dasharray"]
        pattern = () if value == "none" else tuple(map(length, re.split(r"[\s,]+", value)))
        if any(one < 0 for one in pattern):
            raise ValueError(f"stroke-dasharray holds a negative length: {value!r}")
        start = length(self.values["stroke-dashoffset"])
        return Dashing(pattern, start, cap) if any(pattern) else Dashing((), 0.0, cap)

    def _one_of(self, name: str, *choices: str) -> str:
        """The value of a property that has only these."""
        value = self.values[name]
        if value not in choices:
            raise ValueError(f"{name} is not a value SVG has: {value!r}")
        return value

    def _paint(self, name: str) -> Paint:
        """What `fill` or `stroke` comes to."""
        value = self.values[name]
        if value == "currentcolor":
            value = self.values["color"]
        if value == "none":
            return Paint()
        opacity = self.opacity * opacity_of(f"{name}-opacity", self.values[f"{name}-opacity"])
        if value.lower().startswith("url("):
            found = _REFERENCE.fullmatch(value)
            if found is None:
                raise ValueError(f"{name} is not a colour or a gradient in the file: {value!r}")
            return Paint(None, opacity, found[2])
        colour, alpha = colour_of(name, value)
        return Paint(colour, opacity * alpha)
