"""The docs site's API reference shows every public name once, and its nav names real pages.

Read statically, so no build runs: each page under `docs/reference/` for a public module
(`pyntpot`, `pyntpot.ink`, `pyntpot.letters`, `pyntpot.maps`) holds one mkdocstrings directive
for the module itself, with `members: false` so it renders only the module's docstring, and one
directive per public name, always `::: pyntpot.<layer>.<name>`, never a deeper module path.
Every name in the five `__all__` lists must be the last part of exactly one such directive,
and a directive for any other name is a name that is not public. No package binds a name in its
`__init__.py` that is also one of its submodules, so each such path resolves to the name.
Each page groups its names under `## ` section headings, in the order the module's
docstring first names them in backticks, so a page reads in the docstring's task groups.
`mkdocs.yml`'s nav lists only pages that exist, and lists the five pages.
"""

import ast
import re
from collections import Counter
from pathlib import Path

import pytest

from support import REPO_ROOT

#: The public modules and the reference page that renders each.
PAGES: dict[str, str] = {
    "pyntpot": "pyntpot.md",
    "pyntpot.ink": "ink.md",
    "pyntpot.letters": "letters.md",
    "pyntpot.charts": "charts.md",
    "pyntpot.atlas": "atlas.md",
    "pyntpot.maps": "maps.md",
}
REFERENCE = REPO_ROOT / "docs" / "reference"
MKDOCS = REPO_ROOT / "mkdocs.yml"
_DIRECTIVE = re.compile(r"^::: ([\w.]+)\n((?:[ ]{4}.*\n?)*)", re.MULTILINE)
_MENTION = re.compile(r"`(\w+)`")
_NAV_PAGE = re.compile(r"^\s*(?:[^:#\n]+:\s*)?-?\s*([\w/.-]+\.md)\s*$", re.MULTILINE)


def _module_all(module: str) -> list[str]:
    """Return the string constants of a public module's `__all__` list, read by AST."""
    path = REPO_ROOT / "src" / Path(*module.split(".")) / "__init__.py"
    for node in ast.parse(path.read_text(), filename=str(path)).body:
        match node:
            case ast.AnnAssign(target=ast.Name(id="__all__"), value=ast.List(elts=elts)):
                return [str(e.value) for e in elts if isinstance(e, ast.Constant)]
            case _:
                continue
    raise AssertionError(f"{path.relative_to(REPO_ROOT)} has no `__all__` list")


def _module_docstring(module: str) -> str:
    """Return a public module's docstring, read by AST."""
    path = REPO_ROOT / "src" / Path(*module.split(".")) / "__init__.py"
    return ast.get_docstring(ast.parse(path.read_text(), filename=str(path))) or ""


def _sections(page: str) -> list[tuple[str, list[str]]]:
    """Return a page's `## ` sections after the module directive, each with the names its directives render."""
    text = (REFERENCE / page).read_text()
    opening = _DIRECTIVE.search(text)
    assert opening is not None, f"{page} has no directive"
    body = text[opening.end() :]
    sections: list[tuple[str, list[str]]] = [("", [])]
    for line in body.splitlines():
        if line.startswith("## "):
            sections.append((line[3:].strip(), []))
        elif line.startswith("::: "):
            sections[-1][1].append(line[4:].strip().rsplit(".", maxsplit=1)[1])
    return sections


def _directives(page: str) -> list[tuple[str, str]]:
    """Return one reference page's mkdocstrings directives as (dotted path, option text)."""
    return [(m[0], m[1]) for m in _DIRECTIVE.findall((REFERENCE / page).read_text())]


def _is_module_file(parts: list[str]) -> bool:
    """Return whether dotted parts name a module or package of `src/`."""
    base = REPO_ROOT / "src" / Path(*parts)
    return base.with_suffix(".py").is_file() or (base / "__init__.py").is_file()


SRC = REPO_ROOT / "src" / "pyntpot"
PACKAGES: list[Path] = sorted(SRC.rglob("__init__.py"))


def _bound_names(init: Path) -> set[str]:
    """Return the names an `__init__.py` binds at module level: imports, defs, classes, assignments."""
    names: set[str] = set()
    for node in ast.parse(init.read_text(), filename=str(init)).body:
        match node:
            case ast.Import(names=aliases) | ast.ImportFrom(names=aliases):
                names |= {(a.asname or a.name).split(".")[0] for a in aliases}
            case (
                ast.FunctionDef(name=name)
                | ast.AsyncFunctionDef(name=name)
                | ast.ClassDef(name=name)
            ):
                names.add(name)
            case ast.Assign(targets=targets):
                names |= {n.id for t in targets for n in ast.walk(t) if isinstance(n, ast.Name)}
            case ast.AnnAssign(target=ast.Name(id=name)):
                names.add(name)
            case _:
                continue
    return names


def _submodules(package: Path) -> set[str]:
    """Return a package's module stems and sub-package directory names."""
    stems = {p.stem for p in package.glob("*.py") if p.name != "__init__.py"}
    dirs = {p.name for p in package.iterdir() if (p / "__init__.py").is_file()}
    return stems | dirs


@pytest.mark.parametrize(
    "init", PACKAGES, ids=[str(p.parent.relative_to(SRC.parent)) for p in PACKAGES]
)
def test_no_package_binds_a_name_that_is_one_of_its_submodules(init: Path) -> None:
    """No name bound in a package's `__init__.py` equals one of that package's submodules."""
    shadowed = _bound_names(init) & _submodules(init.parent)
    assert not shadowed, f"{init.relative_to(REPO_ROOT)} shadows submodules: {sorted(shadowed)}"


def test_every_public_name_is_rendered_once() -> None:
    """Each name in the five `__all__` lists is the last part of exactly one name directive, and no other name is."""
    public = {name for module in PAGES for name in _module_all(module)}
    rendered: Counter[str] = Counter()
    for module, page in PAGES.items():
        for path, _options in _directives(page):
            if path != module:
                rendered[path.rsplit(".", maxsplit=1)[1]] += 1
    assert not public - set(rendered), (
        f"public names with no directive: {sorted(public - set(rendered))}"
    )
    assert not set(rendered) - public, (
        f"directives for names that are not public: {sorted(set(rendered) - public)}"
    )
    assert not {n for n, c in rendered.items() if c > 1}, (
        f"rendered twice: {sorted(n for n, c in rendered.items() if c > 1)}"
    )


@pytest.mark.parametrize(("module", "page"), PAGES.items(), ids=list(PAGES))
class TestPage:
    """One reference page: the module directive, then directives that point into the module."""

    def test_the_module_directive_renders_no_members(self, module: str, page: str) -> None:
        """The page opens with a directive for the module that sets `members: false`, so no name is rendered twice."""
        first_path, options = _directives(page)[0]
        assert first_path == module
        assert "members: false" in options

    def test_each_name_directive_points_into_the_module(self, module: str, page: str) -> None:
        """A name directive's path is under the module, and every part before the name is a module of `src/`."""
        listed = set(_module_all(module))
        for path, _options in _directives(page)[1:]:
            parts = path.split(".")
            assert parts[: len(module.split("."))] == module.split("."), (
                f"{path} is not under {module}"
            )
            assert _is_module_file(parts[:-1]), f"{path}: {'.'.join(parts[:-1])} is not a module"
            assert parts[-1] in listed, f"{path} is not in {module}'s `__all__`"

    def test_each_name_directive_is_the_public_path(self, module: str, page: str) -> None:
        """Every name directive is exactly the module path and the name, never a deeper module path."""
        deep = [p for p, _o in _directives(page)[1:] if p != f"{module}.{p.rsplit('.', 1)[1]}"]
        assert not deep, f"{page} has directives deeper than {module}: {deep}"

    def test_every_name_sits_under_a_section_heading(self, module: str, page: str) -> None:
        """No name directive comes before the page's first `## ` heading, and no heading repeats."""
        sections = _sections(page)
        assert sections[0] == ("", []), f"{page} renders {sections[0][1]} under no section"
        titles = [title for title, _names in sections[1:]]
        assert len(titles) == len(set(titles)), f"{page} repeats a section heading"
        assert any(names for _title, names in sections[1:]), f"{page} has no section of names"

    def test_names_come_in_the_order_the_module_docstring_names_them(
        self, module: str, page: str
    ) -> None:
        """The page's names, read down its sections, are in the order of their first backticked mention in the module docstring."""
        mentions = _MENTION.findall(_module_docstring(module))
        names = [name for _title, section in _sections(page) for name in section]
        unnamed = [name for name in names if name not in mentions]
        assert not unnamed, f"{module}'s docstring does not name {unnamed}"
        assert names == sorted(names, key=mentions.index)


class TestNav:
    """`mkdocs.yml` lists pages that exist, and the five API pages."""

    def test_every_nav_page_exists(self) -> None:
        """Each Markdown file the nav names is under `docs/`."""
        nav = MKDOCS.read_text().split("\nnav:\n", maxsplit=1)[1]
        pages = _NAV_PAGE.findall(nav)
        assert pages, "the nav names no page"
        missing = [p for p in pages if not (REPO_ROOT / "docs" / p).is_file()]
        assert not missing, f"nav pages that do not exist: {missing}"

    def test_the_api_pages_are_in_the_nav(self) -> None:
        """The five API reference pages are in the nav."""
        nav = MKDOCS.read_text().split("\nnav:\n", maxsplit=1)[1]
        for page in PAGES.values():
            assert f"reference/{page}" in nav
