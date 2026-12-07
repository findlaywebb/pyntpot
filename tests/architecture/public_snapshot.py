"""The public surface as text: one line a public signature, and the file that pins them.

Run as `PYTHONPATH=tests uv run python -m architecture.public_snapshot` to rewrite
`SNAPSHOT_FILE` from `src`. `snapshot` reads a loaded package and returns the lines,
sorted: for each name a layer package exports, a function with its parameters, defaults
and return annotation; a class with its bases and decorators, then each public member
(fields with annotation and default, methods, properties as attributes marked
`@property`, the dunder methods it defines,
members inherited from another `pyntpot` class included); a module attribute with its
annotation, or its value when it is a type alias; and for the root package, the layer
name each of its names is.

A line is keyed by the exported name (`pyntpot.ink.Sheet.blank`), never by the module
that defines it, so moving a definition between private modules changes nothing. Every
annotation and default is written as the source spells it, read statically with griffe
(no import), so the text does not depend on the Python version that reads it.

It does not judge the surface: `test_public_signatures.py` holds it to the rule that
every reached name is public, and `tests/unit/test_public_api.py` pins the exported
names. It reads no docstring, so a changed `Raises:` entry does not show here.
"""

import logging
import re
from collections.abc import Iterator
from pathlib import Path

import griffe

from ._public_surface import LAYERS, ROOT, load
from support import REPO_ROOT

_log = logging.getLogger(__name__)

#: The command that rewrites the snapshot from `src`.
REGENERATE = "PYTHONPATH=tests uv run python -m architecture.public_snapshot"

#: The committed snapshot of the public surface.
SNAPSHOT_FILE: Path = REPO_ROOT / "tests" / "architecture" / "public_surface.txt"

#: A dunder method that is a construction hook, not something a caller reaches.
_HOOKS = frozenset({"__post_init__", "__init_subclass__"})

#: The labels griffe gives a property, which is read as an attribute: shown after its line.
_LABELS = frozenset({"property", "writable", "deletable", "cached"})

_NAME = re.compile(r"[\w.]+")

_PREFIX = {
    griffe.ParameterKind.var_positional: "*",
    griffe.ParameterKind.var_keyword: "**",
}


def _parameters(function: griffe.Function) -> str:
    """Return a function's parameter list as the source spells it, with `/` and `*` markers."""
    parts: list[str] = []
    previous = None
    positional_only = griffe.ParameterKind.positional_only
    for parameter in function.parameters:
        kind = parameter.kind
        if previous is positional_only and kind is not positional_only:
            parts.append("/")
        if kind is griffe.ParameterKind.keyword_only and previous not in (
            griffe.ParameterKind.keyword_only,
            griffe.ParameterKind.var_positional,
        ):
            parts.append("*")
        text = _PREFIX.get(kind, "") + parameter.name
        if parameter.annotation is not None:
            text += f": {parameter.annotation}"
        if parameter.default is not None and kind not in _PREFIX:
            text += f" = {parameter.default}"
        parts.append(text)
        previous = kind
    if previous is griffe.ParameterKind.positional_only:
        parts.append("/")
    return ", ".join(parts)


def _decorators(obj: griffe.Function | griffe.Class) -> str:
    """Return an object's decorators as the source spells them, each after ` @`."""
    return "".join(f" @{decorator.value}" for decorator in obj.decorators)


def _function(name: str, function: griffe.Function) -> str:
    returns = f" -> {function.returns}" if function.returns is not None else ""
    return f"{name}({_parameters(function)}){returns}{_decorators(function)}"


def _attribute(name: str, attribute: griffe.Attribute, *, with_value: bool) -> str:
    """Return an attribute's line: its annotation, and its value when that is surface."""
    text = name
    if attribute.annotation is not None:
        text += f": {attribute.annotation}"
    if with_value and attribute.value is not None:
        text += f" = {attribute.value}"
    return text + "".join(f" @{label}" for label in sorted(_LABELS & attribute.labels))


def _is_member(name: str, member: griffe.Object) -> bool:
    """Say whether a class member is one a caller reaches: public, or a dunder method."""
    if not name.startswith("_"):
        return True
    dunder = name.startswith("__") and name.endswith("__")
    return dunder and isinstance(member, griffe.Function) and name not in _HOOKS


def _class(name: str, cls: griffe.Class) -> Iterator[str]:
    bases = ", ".join(str(base) for base in cls.bases)
    yield f"{name}: class({bases}){_decorators(cls)}"
    for member_name, found in sorted(cls.all_members.items()):
        member = found.final_target if isinstance(found, griffe.Alias) else found
        if _is_member(member_name, member):
            yield from _object(f"{name}.{member_name}", member, in_class=True)


def _is_type_alias(attribute: griffe.Attribute) -> bool:
    """Say whether a module attribute is a type alias: annotated as one, or a bare type expression."""
    if attribute.annotation is not None:
        return str(attribute.annotation).rsplit(".", 1)[-1] == "TypeAlias"
    return isinstance(attribute.value, griffe.ExprSubscript | griffe.ExprBinOp | griffe.ExprName)


def _object(name: str, obj: griffe.Object, *, in_class: bool = False) -> Iterator[str]:
    """Yield the lines of one exported object, or of one class member, under `name`."""
    match obj:
        case griffe.Function():
            yield _function(name, obj)
        case griffe.Class():
            yield from _class(name, obj)
        case griffe.TypeAlias():
            yield f"{name} = {obj.value}"
        case griffe.Attribute():
            yield _attribute(name, obj, with_value=in_class or _is_type_alias(obj))
        case _:
            yield f"{name}: {obj.kind.value}"


def _exported(package: griffe.Module) -> Iterator[tuple[str, griffe.Object | griffe.Alias]]:
    """Yield each `__all__` name of a package with the member it binds."""
    for name in package.exports or []:
        if isinstance(name, str) and name in package.members:
            yield name, package.members[name]


def _name_first(line: str) -> tuple[str, str]:
    """Return a line's sort key: its dotted name, so a class comes before its members."""
    found = _NAME.match(line)
    return (found.group() if found else line, line)


def snapshot(module: griffe.Module) -> list[str]:
    """Return the public surface of a loaded `pyntpot` as sorted lines, one a signature."""
    lines: list[str] = []
    layer_names: dict[str, str] = {}
    for layer in LAYERS:
        package = module[layer.removeprefix(f"{ROOT}.")]
        for name, member in _exported(package):
            target = member.final_target if isinstance(member, griffe.Alias) else member
            layer_names.setdefault(target.path, f"{layer}.{name}")
            lines.extend(_object(f"{layer}.{name}", target))
    for name, member in _exported(module):
        target = member.final_target if isinstance(member, griffe.Alias) else member
        if target.path in layer_names:
            lines.append(f"{ROOT}.{name}: {layer_names[target.path]}")
        else:
            lines.extend(_object(f"{ROOT}.{name}", target))
    return sorted(lines, key=_name_first)


def snapshot_text() -> str:
    """Return the snapshot of the package in `src`, as the committed file holds it."""
    return "\n".join(snapshot(load(REPO_ROOT / "src", ROOT))) + "\n"


def main() -> None:
    """Rewrite the committed snapshot from `src`."""
    SNAPSHOT_FILE.write_text(snapshot_text(), encoding="utf-8")
    _log.info("wrote %s", SNAPSHOT_FILE.relative_to(REPO_ROOT))


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    main()
