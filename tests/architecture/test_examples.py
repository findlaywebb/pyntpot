"""The scripts in examples/ and examples/pictures/ import only public names.

Public means a name in the `__all__` of `pyntpot`, `pyntpot.ink`, `pyntpot.letters` or
`pyntpot.maps`, read by AST so no package is imported. Besides those, a script imports
only the standard library, numpy and Pillow, and never by relative import, `importlib` or
`__import__`. `EXAMPLES` pins the rung scripts, so the import check cannot pass on an
empty directory; any other script is checked without joining the pin. A picture's script may
also import what sits beside it, unless that is another picture.
"""

import ast
import sys
from pathlib import Path

import pytest

from support import REPO_ROOT
from support.examples import EXAMPLES_DIR
from support.pictures import PICTURES_DIR, families

#: The tutorial scripts' stems, one per rung.
EXAMPLES: tuple[str, ...] = (
    "brush_stroke",
    "composition",
    "lettering",
    "nib_line",
    "paper",
    "pigments",
    "route_map",
    "wash",
)

#: The sibling modules in examples/ that a script may import by name: the helpers, the
#: geometry `trees.py` paints, and the place card, which the social preview paints and crops.
_EXAMPLE_SIBLINGS = frozenset(
    {
        "labelled_grid",
        "line_effect_scenes",
        "place_card",
        "tree_limbs",
    }
)
#: The five grid scripts, whose label round trip lives only in `labelled_grid.py`.
_GRID_SCRIPTS = (
    "tutorial_grids",
    "nib_stages",
    "brush_sheet",
    "wash_stages",
    "how_to_route_ink",
)

_PUBLIC_MODULES = (
    "pyntpot",
    "pyntpot.ink",
    "pyntpot.letters",
    "pyntpot.charts",
    "pyntpot.atlas",
    "pyntpot.maps",
)
#: The packages an example may import whole, and name each thing by: a chart's script says a dozen of
#: its names, and so does a map's (ADRs 0117 and 0118).
_WHOLE_PACKAGES = frozenset({"atlas", "charts"})
_THIRD_PARTY = frozenset({"numpy", "PIL", "pyntpot"})


def _module_all(module: str) -> frozenset[str]:
    """Return the string constants of a public module's `__all__` assignment."""
    path = REPO_ROOT / "src" / Path(*module.split(".")) / "__init__.py"
    for node in ast.parse(path.read_text(), filename=str(path)).body:
        match node:
            case (
                ast.Assign(targets=[ast.Name(id="__all__")], value=ast.List(elts=elts))
                | ast.AnnAssign(target=ast.Name(id="__all__"), value=ast.List(elts=elts))
            ):
                return frozenset(
                    e.value
                    for e in elts
                    if isinstance(e, ast.Constant) and isinstance(e.value, str)
                )
            case _:
                continue
    raise AssertionError(f"{path.relative_to(REPO_ROOT)} has no `__all__` list")


def _allowed_top_level(module: str) -> bool:
    """Return whether a module's top-level package is the standard library, numpy, Pillow or pyntpot."""
    top = module.split(".", maxsplit=1)[0]
    return top != "importlib" and (top in sys.stdlib_module_names or top in _THIRD_PARTY)


def _picture_helpers() -> frozenset[str]:
    """Return the modules in examples/pictures/ that are not themselves a picture."""
    pictures = {picture.script for family in families() for picture in family.pictures}
    return frozenset(path.stem for path in PICTURES_DIR.glob("*.py")) - pictures


def _is_bad_from_import(
    node: ast.ImportFrom, public: dict[str, frozenset[str]], siblings: dict[str, Path]
) -> bool:
    """Return whether a `from ... import ...` is relative, private, or outside the allowed packages."""
    if node.level or node.module is None:
        return True
    if node.module in siblings:
        return not siblings[node.module].is_file()
    if node.module.split(".", maxsplit=1)[0] != "pyntpot":
        return not _allowed_top_level(node.module)
    if node.module == "pyntpot" and {alias.name for alias in node.names} <= _WHOLE_PACKAGES:
        return any(alias.asname for alias in node.names)
    names = public.get(node.module)
    return names is None or any(alias.name not in names for alias in node.names)


def _is_violation(
    node: ast.AST, public: dict[str, frozenset[str]], siblings: dict[str, Path]
) -> bool:
    """Return whether one AST node is an import an example may not make."""
    match node:
        case ast.Import(names=aliases):
            return any(
                a.name.split(".", maxsplit=1)[0] == "pyntpot" or not _allowed_top_level(a.name)
                for a in aliases
            )
        case ast.ImportFrom():
            return _is_bad_from_import(node, public, siblings)
        case ast.Attribute(value=ast.Name(id=package), attr=name) if package in _WHOLE_PACKAGES:
            return name not in public[f"pyntpot.{package}"]
        case ast.Call(func=ast.Name(id="__import__") | ast.Attribute(attr="__import__")):
            return True
        case _:
            return False


def test_every_pinned_example_exists() -> None:
    """Each pinned tutorial script is in examples/."""
    missing = [stem for stem in EXAMPLES if not (EXAMPLES_DIR / f"{stem}.py").is_file()]
    assert not missing, f"pinned tutorial scripts missing from examples/: {missing}"


def test_examples_import_only_public_names() -> None:
    """An example imports pyntpot names only from a public module's __all__, and otherwise only the standard library, numpy and Pillow."""
    public = {module: _module_all(module) for module in _PUBLIC_MODULES}
    found: list[str] = []
    for folder, names in ((EXAMPLES_DIR, _EXAMPLE_SIBLINGS), (PICTURES_DIR, _picture_helpers())):
        siblings = {name: folder / f"{name}.py" for name in names}
        for path in sorted(folder.glob("*.py")):
            tree = ast.parse(path.read_text(), filename=str(path))
            found.extend(
                f"{path.relative_to(REPO_ROOT)}:{getattr(node, 'lineno', '?')}"
                for node in ast.walk(tree)
                if _is_violation(node, public, siblings)
            )
    assert not found, f"examples import a private or disallowed name: {sorted(found)}"


@pytest.mark.parametrize(
    ("line", "bad"),
    [
        ("from pyntpot import charts", False),
        ("charts.Panel", False),
        ("charts.painting", True),
        ("from pyntpot import charts as c", True),
        ("from pyntpot import letters", True),
        ("from pyntpot.charts.painting import fitted", True),
        ("from pyntpot import atlas, charts", False),
        ("atlas.MapPanel", False),
        ("atlas.fitting", True),
    ],
    ids=[
        "whole",
        "public",
        "private-module",
        "renamed",
        "another-package",
        "private-name",
        "atlas",
        "atlas-public",
        "atlas-private",
    ],
)
def test_charts_and_atlas_may_be_imported_whole(line, bad) -> None:
    """A chart's script may say `charts.Panel`, and no name that is not public, under no other name for the package."""
    public = {module: _module_all(module) for module in _PUBLIC_MODULES}
    assert any(_is_violation(node, public, {}) for node in ast.walk(ast.parse(line))) == bad


def test_no_grid_script_runs_the_rgba_round_trip() -> None:
    """None of the five grid scripts calls `.convert("RGBa")`, so the label round trip lives only in labelled_grid.py."""
    found = [
        f"examples/{stem}.py:{node.lineno}"
        for stem in _GRID_SCRIPTS
        for node in ast.walk(ast.parse((EXAMPLES_DIR / f"{stem}.py").read_text()))
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and node.func.attr == "convert"
        and any(isinstance(a, ast.Constant) and a.value == "RGBa" for a in node.args)
    ]
    assert not found, f"a grid script converts to RGBa itself: {found}"
