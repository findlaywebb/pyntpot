"""A recipe kept in a file, so that a drawing's paint can be changed with no program.

Key function: `read_recipe`, from a TOML file to a `Recipe`.

The file says what the Python does, by the same names. At the top are `Recipe`'s own settings, and
under them is a table for each selector, in the order they apply:

    warp_px = 4

    [part."*"]
    width = 0.8
    loose_line = { sway_px = 1.6, tremor_px = 0.35 }

    [part.".petal"]
    pigment = { quinacridone_rose = [0.9, 0.2], raw_sienna = 0.3 }

A pair is a list of two. What only a program can hold is not to be had in a file: a function for a fill, a
stroke or a selector, a `Pen` or a `Brush` of its own, an array of angles.

It paints nothing and writes nothing.

Invariants: a recipe from a file and the same one from Python paint the same bytes; a key that means
nothing is refused with the file, the part and the nearest name, and is never passed over.
"""

import dataclasses
import tomllib
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Any

from pyntpot.ink.handling import Grade, Handling, Recipe
from pyntpot.ink.line_redrawing import Looseness
from pyntpot.ink.naming import did_you_mean
from pyntpot.ink.shape_moving import Variation

_Read = Callable[[object], object]
"""What a value in the file is turned to, or a `ValueError`."""
_PAIR = 2


def read_recipe(path: Path) -> Recipe:
    """Read a recipe from a TOML file.

    A file that cannot be opened raises the operating system's own error.

    Args:
        path: The file.

    Returns:
        The recipe.

    Raises:
        ValueError: When it is not TOML, or has a key or a value a recipe does not have. The message
            names the file, the part and what is wrong.
    """
    try:
        with path.open("rb") as file:
            said = tomllib.load(file)
    except RecursionError as exc:
        raise ValueError(f"{path}: it is nested too deeply to read") from exc
    except ValueError as exc:
        raise ValueError(f"{path}: not a TOML file: {exc}") from exc
    try:
        fields = _fields(said, _RECIPE)
        return Recipe(parts=fields.pop("part", {}), **fields)
    except ValueError as exc:
        raise ValueError(f"{path}: {exc}") from exc


def _parts(said: object) -> dict[str, Handling]:
    """The table of parts, a table for each selector."""
    out = {}
    for selector, one in _table(said).items():
        try:
            out[selector] = Handling(**_fields(_table(one), _HANDLING))
        except ValueError as exc:
            raise ValueError(f'part "{selector}": {exc}') from exc
    return out


def _fields(said: Mapping[str, object], known: Mapping[str, _Read]) -> dict[str, Any]:
    """Each key's value as the field of that name takes it."""
    out = {}
    for name, value in said.items():
        if name not in known:
            raise ValueError(f"there is no {name!r}{did_you_mean(name, known)}")
        try:
            out[name] = known[name](value)
        except ValueError as exc:
            raise ValueError(f"{name}: {exc}") from exc
    return out


def _table(said: object) -> dict[str, object]:
    """A table."""
    if isinstance(said, dict):
        return {str(name): value for name, value in said.items()}
    raise ValueError(f"it is a table, got {said!r}")


def _number(said: object) -> float:
    """A number."""
    if isinstance(said, int | float) and not isinstance(said, bool):
        return said
    raise ValueError(f"it is a number, got {said!r}")


def _truth(said: object) -> bool:
    """A yes or a no."""
    if isinstance(said, bool):
        return said
    raise ValueError(f"it is true or false, got {said!r}")


def _word(said: object) -> str:
    """A name."""
    if isinstance(said, str):
        return said
    raise ValueError(f"it is a name in quotation marks, got {said!r}")


def _pair(said: object) -> tuple[float, float]:
    """Two numbers."""
    if isinstance(said, list) and len(said) == _PAIR:
        return _number(said[0]), _number(said[1])
    raise ValueError(f"it is two numbers in brackets, got {said!r}")


def _grade(said: object) -> Grade:
    """One strength, or two to run between."""
    return _pair(said) if isinstance(said, list) else _number(said)


def _pigments(said: object) -> str | dict[str, Grade]:
    """A pigment, or several with a strength each."""
    if isinstance(said, dict):
        return {name: _grade(strength) for name, strength in _table(said).items()}
    return _word(said)


def _record(kind: type[Looseness | Variation]) -> _Read:
    """A table of numbers, by the names of a record's fields."""
    known = {field.name: _number for field in dataclasses.fields(kind)}
    return lambda said: kind(**_fields(_table(said), known))


_HANDLING: dict[str, _Read] = {
    "pigment": _pigments,
    "body": _grade,
    "spacing_px": _pair,
    "leave_out": _truth,
    "loose_line": _record(Looseness),
    "loose_colour": _record(Looseness),
    "vary": _record(Variation),
    **dict.fromkeys(("fill", "follow", "ink", "brush", "stroke"), _word),
    **dict.fromkeys(
        (
            "body_varies",
            "pool",
            "grain",
            "damp",
            "wait",
            "gap_px",
            "line_gap_px",
            "toward_deg",
            "length_px",
            "angle_deg",
            "width",
            "open_width",
            "outline_px",
        ),
        _number,
    ),
}
_RECIPE: dict[str, _Read] = {
    "part": _parts,
    "warp_px": _number,
    "warp_cell_px": _number,
    "share_edges": _truth,
}
