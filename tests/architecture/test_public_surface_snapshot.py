"""The committed snapshot of the public surface is the one `src` generates.

`public_surface.txt` holds one line a public signature, so a changed parameter, default,
return type, field or base shows in review as a diff of that file, and a stale file fails
here with the command that rewrites it. The self-tests write a tiny `pyntpot` package to
`tmp_path` and pin the lines `snapshot` gives for it.
"""

from pathlib import Path

from ._public_surface import build
from .public_snapshot import REGENERATE, SNAPSHOT_FILE, snapshot, snapshot_text


def ink_lines(tmp_path: Path, core: str, exports: str, root: str = "") -> list[str]:
    """Build `pyntpot.ink.core` from `core`, export `exports` from `pyntpot.ink`, snapshot it."""
    names = exports.split()
    files = {
        "ink/__init__.py": f"from pyntpot.ink.core import {', '.join(names)}\n__all__ = {names!r}\n",
        "ink/core.py": core,
    }
    if root:
        files["__init__.py"] = root
    return snapshot(build(tmp_path, files))


def test_the_committed_snapshot_is_the_generated_one():
    """The committed file is what `src` generates today; a stale one names the command."""
    committed = SNAPSHOT_FILE.read_text(encoding="utf-8")
    assert committed == snapshot_text(), f"the public surface changed; regenerate: {REGENERATE}"


def test_a_function_line_carries_its_parameters_defaults_and_return(tmp_path):
    """A function is one line: each parameter's annotation and default, the markers, the return."""
    core = """\
        def f(a: int, /, b: str = "x", *rest: float, c: bool = False, **more: int) -> None: ...
        def g(a, *, b=1): ...
        """
    assert ink_lines(tmp_path, core, "f g") == [
        "pyntpot.ink.f(a: int, /, b: str = 'x', *rest: float, c: bool = False, **more: int) -> None",
        "pyntpot.ink.g(a, *, b = 1)",
    ]


def test_a_changed_default_changes_the_line(tmp_path):
    """Two functions that differ only in a default give different lines."""
    before = ink_lines(tmp_path / "before", "def f(a: float = 1.0) -> None: ...\n", "f")
    after = ink_lines(tmp_path / "after", "def f(a: float = 2.0) -> None: ...\n", "f")
    assert before == ["pyntpot.ink.f(a: float = 1.0) -> None"]
    assert after == ["pyntpot.ink.f(a: float = 2.0) -> None"]


def test_a_class_comes_before_its_members_with_bases_and_decorators(tmp_path):
    """A class line has its bases and decorators, and its fields and methods follow it."""
    core = """\
        from dataclasses import dataclass
        class Base: ...
        @dataclass(frozen=True, kw_only=True)
        class Thing(Base):
            size: int = 3
            name: str = "a"
            @property
            def area(self) -> int: ...
            @classmethod
            def blank(cls) -> "Thing": ...
        """
    assert ink_lines(tmp_path, core, "Thing") == [
        "pyntpot.ink.Thing: class(Base) @dataclass(frozen=True, kw_only=True)",
        "pyntpot.ink.Thing.__init__(self, *, size: int = 3, name: str = 'a') -> None",
        "pyntpot.ink.Thing.area: int @property",
        "pyntpot.ink.Thing.blank(cls) -> Thing @classmethod",
        "pyntpot.ink.Thing.name: str = 'a'",
        "pyntpot.ink.Thing.size: int = 3",
    ]


def test_private_members_and_construction_hooks_are_left_out(tmp_path):
    """A private member and `__post_init__` are not surface; another dunder method is."""
    core = """\
        class Thing:
            _hidden: int = 0
            def _helper(self) -> None: ...
            def __post_init__(self) -> None: ...
            def __len__(self) -> int: ...
        """
    assert ink_lines(tmp_path, core, "Thing") == [
        "pyntpot.ink.Thing: class()",
        "pyntpot.ink.Thing.__len__(self) -> int",
    ]


def test_a_member_inherited_from_a_private_base_is_listed_under_the_public_name(tmp_path):
    """A method a public class inherits from a private base is part of its surface."""
    core = """\
        class _Base:
            def reach(self, far: bool = True) -> int: ...
        class Thing(_Base): ...
        """
    assert ink_lines(tmp_path, core, "Thing") == [
        "pyntpot.ink.Thing: class(_Base)",
        "pyntpot.ink.Thing.reach(self, far: bool = True) -> int",
    ]


def test_a_type_alias_shows_its_value_and_a_constant_only_its_annotation(tmp_path):
    """An alias is its value; a constant's value is data, so only its annotation is surface."""
    core = """\
        from typing import TypeAlias
        Point = tuple[float, float]
        Pair: TypeAlias = "tuple[Point, Point]"
        LIMIT: int = 400
        TABLE = {"a": 1}
        """
    assert ink_lines(tmp_path, core, "Point Pair LIMIT TABLE") == [
        "pyntpot.ink.LIMIT: int",
        "pyntpot.ink.Pair: TypeAlias = 'tuple[Point, Point]'",
        "pyntpot.ink.Point = tuple[float, float]",
        "pyntpot.ink.TABLE",
    ]


def test_a_root_name_is_the_layer_name_it_binds(tmp_path):
    """A name the root package exports from a layer is one line naming the layer's export."""
    root = "from pyntpot.ink import f\n__all__ = ['f']\n"
    assert ink_lines(tmp_path, "def f() -> None: ...\n", "f", root) == [
        "pyntpot.f: pyntpot.ink.f",
        "pyntpot.ink.f() -> None",
    ]


def test_the_defining_module_is_not_part_of_a_line(tmp_path):
    """The same function defined in another private module gives the same line."""
    files = {
        "ink/__init__.py": "from pyntpot.ink._other import f\n__all__ = ['f']\n",
        "ink/_other.py": "def f(a: int) -> None: ...\n",
    }
    moved = snapshot(build(tmp_path / "moved", files))
    assert moved == ink_lines(tmp_path / "first", "def f(a: int) -> None: ...\n", "f")
    assert moved == ["pyntpot.ink.f(a: int) -> None"]
