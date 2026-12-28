"""What a picture was painted with: the functions of pyntpot that its script reaches, itself or through a kit.

`painted_with` follows a script from its `main`, by its syntax and without running it: through the names
it calls, the constants they use, the kits beside it in `examples/pictures/`, and the methods of the
classes it meets. A method counts when its name is used anywhere on the way, so two methods of one name
are both followed. Only names in `MARKS` are given, those that lay something you can see; paper, sizes
and settings are in every picture and tell nothing.

A name is `<module>.<name>`, `ink.wash`, and `reference_address` is where the site's reference describes
it.
"""

import ast
from collections import defaultdict
from dataclasses import dataclass, field
from functools import cache
from pathlib import Path

from support.pictures import PICTURES_DIR

#: The names of each public module that lay something you can see.
MARKS: dict[str, frozenset[str]] = {
    "ink": frozenset(
        [
            "Blooms",
            "WetWash",
            "arrow",
            "bokashi",
            "box_lines",
            "brace",
            "brush_mark",
            "casing",
            "charge",
            "cut_block",
            "dashes",
            "emboss",
            "engraved_border",
            "fluid_modulate",
            "glow",
            "grid_lines",
            "hand_colour",
            "hatch",
            "hatch_rows",
            "ink_lines",
            "lay_strokes",
            "misfit",
            "paint_by_recipe",
            "paint_drawing",
            "pastel",
            "pen_casing",
            "print_block",
            "read_svg",
            "redraw",
            "redraw_line",
            "reserve",
            "resist",
            "ruled",
            "salt",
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
            "wood_grain",
        ]
    ),
    "letters": frozenset(["LabelledLines", "inscribe", "leader", "scale_bar", "write_over"]),
    "charts": frozenset(
        [
            "Bars",
            "Between",
            "Coil",
            "Curve",
            "FlowBand",
            "Lines",
            "Shapes",
            "Spans",
            "Tallies",
            "Wedges",
        ]
    ),
    "atlas": frozenset(
        [
            "Cities",
            "Discs",
            "Dots",
            "Flows",
            "Graticule",
            "Hachures",
            "Isolines",
            "Lakes",
            "Land",
            "ReliefWash",
            "Rivers",
            "Sea",
            "Shaded",
            "Tints",
        ]
    ),
}


@dataclass(frozen=True)
class _Module:
    """A script or a kit: what it defines, and where each name it imports is from."""

    defined: dict[str, ast.AST]
    imported: dict[str, tuple[str, str]]


@dataclass
class _Walk:
    """What has been met on the way from a script's `main`."""

    folder: Path
    found: set[str] = field(default_factory=set)
    seen: set[tuple[str, str]] = field(default_factory=set)
    attributes: set[str] = field(default_factory=set)
    #: Methods met and not yet followed, by name, each with the module it is in.
    waiting: defaultdict[str, list[tuple[str, ast.AST]]] = field(
        default_factory=lambda: defaultdict(list)
    )


@cache
def _module(path: Path) -> _Module:
    """Read what a file defines and imports at its top level."""
    defined: dict[str, ast.AST] = {}
    imported: dict[str, tuple[str, str]] = {}
    for node in ast.parse(path.read_text(encoding="utf-8")).body:
        match node:
            case ast.FunctionDef(name=name) | ast.ClassDef(name=name):
                defined[name] = node
            case ast.ImportFrom(module=str(source), names=names):
                imported |= {each.asname or each.name: (source, each.name) for each in names}
            case ast.Assign(targets=targets):
                defined |= {each.id: node for each in targets if isinstance(each, ast.Name)}
            case ast.AnnAssign(target=ast.Name(id=name)):
                defined[name] = node
    return _Module(defined, imported)


def _follow_name(walk: _Walk, module: str, name: str) -> None:
    """Follow a name used in a module to what it is: pyntpot's, a kit's or the module's own."""
    if (module, name) in walk.seen:
        return
    walk.seen.add((module, name))
    held = _module(walk.folder / f"{module}.py")
    if name in held.defined:
        _follow(walk, module, held.defined[name])
    elif name in held.imported:
        source, original = held.imported[name]
        if source.startswith("pyntpot."):
            walk.found.add(f"{source.removeprefix('pyntpot.')}.{original}")
        elif (walk.folder / f"{source}.py").is_file():
            _follow_name(walk, source, original)


def _follow(walk: _Walk, module: str, node: ast.AST) -> None:
    """Follow every name in a piece of code. A class's methods wait until their names are used."""
    imported = _module(walk.folder / f"{module}.py").imported
    left = [node]
    while left:
        each = left.pop()
        match each:
            case ast.ClassDef(body=body):
                methods = [part for part in body if isinstance(part, ast.FunctionDef)]
                for method in methods:
                    walk.waiting[method.name].append((module, method))
                left += [part for part in ast.iter_child_nodes(each) if part not in methods]
                continue
            case ast.Attribute(value=ast.Name(id=owner), attr=name):
                walk.attributes.add(name)
                if imported.get(owner, ("", ""))[0] == "pyntpot":
                    walk.found.add(f"{imported[owner][1]}.{name}")
            case ast.Attribute(attr=name):
                walk.attributes.add(name)
            case ast.Name(id=name):
                _follow_name(walk, module, name)
        left += ast.iter_child_nodes(each)


def painted_with(script: str, folder: Path = PICTURES_DIR) -> tuple[str, ...]:
    """Return what a picture was painted with, in the order of the names.

    Args:
        script: The picture's script, without `.py`.
        folder: Where the script and the kits are.
    """
    walk = _Walk(folder)
    _follow_name(walk, script, "main")
    while ready := [name for name in walk.attributes if name in walk.waiting]:
        for name in ready:
            for module, method in walk.waiting.pop(name):
                _follow(walk, module, method)
    kept = {
        name
        for name in walk.found
        if name.partition(".")[2] in MARKS.get(name.partition(".")[0], ())
    }
    return tuple(sorted(kept, key=lambda name: (name.partition(".")[2].lower(), name)))


def reference_address(name: str) -> str:
    """Return the address of a name in the site's reference."""
    return f"reference/{name.partition('.')[0]}/#pyntpot.{name}"
