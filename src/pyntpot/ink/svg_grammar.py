"""The small grammars inside an SVG file's attributes, read strictly.

Key functions: `numbers`, a list of numbers; `length`, one length; `transform`, a
`transform` attribute as an affine; `path_data`, a path's `d` checked and written out
plainly for fontTools' `parse_path`, which itself skips characters it does not know.

It reads text and returns values; it knows no element, style or drawing.

Invariants: anything outside a grammar raises `ValueError` naming what was found, and
nothing is skipped; every number returned is finite; each reader takes time in proportion to
its text.
"""

import itertools
import math
import re
from collections.abc import Callable

from fontTools.misc.transform import Identity, Transform

_WS = " \t\n\r\f"
_NUMBER = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?")
_FLAG = re.compile(r"[01]")
_SEPARATOR = re.compile(rf"[{_WS}]*,?[{_WS}]*")
_COMMAND = re.compile(r"([MmZzLlHhVvCcSsQqTtAa])")
_FUNCTION = re.compile(rf"([A-Za-z]+)[{_WS}]*\(([^()]*)\)")
#: How many numbers each path command takes at a time.
_ARITY = {"M": 2, "L": 2, "H": 1, "V": 1, "C": 6, "S": 4, "Q": 4, "T": 2, "A": 7}
_ARC = (_NUMBER, _NUMBER, _NUMBER, _FLAG, _FLAG, _NUMBER, _NUMBER)
#: How much of a bad value an error quotes.
_QUOTED = 24


def _finite(text: str) -> float:
    """A matched number as a float, refused when it is too big to hold."""
    value = float(text)
    if not math.isfinite(value):
        raise ValueError(f"{text[:_QUOTED]!r} is too large a number")
    return value


def _scan(text: str, kinds: tuple[re.Pattern[str], ...]) -> list[float]:
    """Every value in `text`, matched against `kinds` in turn, over and over."""
    text = text.strip(_WS)
    out: list[float] = []
    at = 0
    for kind in itertools.cycle(kinds):
        if at == len(text):
            return out
        found = kind.match(text, at)
        if found is None:
            wanted = "a 0 or 1 flag" if kind is _FLAG else "a number"
            raise ValueError(f"{text[at : at + _QUOTED]!r} is not {wanted}")
        out.append(_finite(found.group()))
        at = _after_separator(text, found.end())
        if at == len(text) and text.endswith(","):
            raise ValueError(f"{text[-_QUOTED:]!r} ends in a comma")
    return out


def _after_separator(text: str, at: int) -> int:
    """Where the next value begins, past white space and at most one comma."""
    gap = _SEPARATOR.match(text, at)
    return gap.end() if gap else at


def numbers(text: str) -> list[float]:
    """The numbers in a list, parted by white space, a comma or nothing.

    Args:
        text: The attribute's text.

    Returns:
        The numbers in order; empty when the text is blank.

    Raises:
        ValueError: When anything in the text is not a finite number, or a comma ends it.
    """
    return _scan(text, (_NUMBER,))


def length(text: str) -> float:
    """One length in the drawing's own units: a number, with or without `px`.

    Args:
        text: The attribute's text.

    Returns:
        The length.

    Raises:
        ValueError: When the text is not a finite number, or has any other unit.
    """
    bare = text.strip(_WS).removesuffix("px")
    if _NUMBER.fullmatch(bare) is None:
        raise ValueError(f"{text[:_QUOTED]!r} is not a length in plain numbers or px")
    return _finite(bare)


def _rotate(angle: float, x: float = 0.0, y: float = 0.0) -> Transform:
    """A turn in degrees about a point."""
    return Transform(*Identity.translate(x, y).rotate(math.radians(angle)).translate(-x, -y))


#: Each transform function: how many numbers it takes, and the affine they make.
_TRANSFORMS: dict[str, tuple[tuple[int, ...], Callable[..., Transform]]] = {
    "matrix": ((6,), Transform),
    "translate": ((1, 2), Identity.translate),
    "scale": ((1, 2), Identity.scale),
    "rotate": ((1, 3), _rotate),
    "skewX": ((1,), lambda angle: Identity.skew(math.radians(angle))),
    "skewY": ((1,), lambda angle: Identity.skew(0, math.radians(angle))),
}


def transform(text: str) -> Transform:
    """A `transform` attribute as one affine, its last function applied first.

    Args:
        text: The attribute's text: `matrix`, `translate`, `scale`, `rotate`, `skewX` and
            `skewY`, in any number.

    Returns:
        The affine; the identity when the text is blank or `none`.

    Raises:
        ValueError: When a function is unknown or has the wrong count of numbers.
    """
    text = text.strip(_WS)
    if text == "none":
        return Identity
    out = Identity
    at = 0
    while at < len(text):
        found = _FUNCTION.match(text, at)
        name = found.group(1) if found else ""
        if found is None or name not in _TRANSFORMS:
            raise ValueError(f"{text[at : at + _QUOTED]!r} is not a transform")
        counts, make = _TRANSFORMS[name]
        values = numbers(found.group(2))
        if len(values) not in counts:
            raise ValueError(f"transform {name} does not take {len(values)} numbers")
        out = Transform(*out.transform(make(*values)))
        at = _after_separator(text, found.end())
    return out


def path_data(text: str) -> str:
    """A path's `d`, checked against the path grammar and written out plainly.

    Args:
        text: The attribute's text.

    Returns:
        The same commands, each number a plain decimal and everything parted by one space;
        empty when the text is blank.

    Raises:
        ValueError: When the data does not begin with a moveto, holds anything that is not a
            command or a number, or gives a command the wrong count of numbers.
    """
    before, *rest = _COMMAND.split(text)
    if before.strip(_WS):
        raise ValueError(f"path data begins {before.strip(_WS)[:_QUOTED]!r}, not with M")
    if rest and rest[0] not in "Mm":
        raise ValueError(f"path data begins with {rest[0]}, not with M")
    out: list[str] = []
    for command, tail in itertools.batched(rest, 2, strict=True):
        out.append(command)
        out.extend(_arguments(command, tail))
    return " ".join(out)


def _arguments(command: str, text: str) -> list[str]:
    """One path command's numbers, checked and written out plainly."""
    arity = _ARITY.get(command.upper(), 0)
    try:
        values = _scan(text, _ARC) if command in "Aa" else numbers(text)
    except ValueError as exc:
        raise ValueError(f"path command {command}: {exc}") from exc
    if arity == 0 and not values:
        return []
    if arity == 0 or not values or len(values) % arity:
        raise ValueError(f"path command {command} takes {arity} numbers, not {len(values)}")
    if arity == len(_ARC):
        return [str(int(v)) if i % arity in {3, 4} else repr(v) for i, v in enumerate(values)]
    return [repr(v) for v in values]
