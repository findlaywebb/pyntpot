"""The scripts in examples/pictures/ stay offline, paint the same picture every time, and own up to their data.

Read from each file's AST, helpers included, so it holds without painting: no module that reaches a
network, another process or the machine's own state; no clock; no generator without a seed, nor
numpy's global one; and the files a picture reads from `data/` in its entry.
`test_examples.py` holds the same scripts to public names. `data/make_data.py` is not a picture and
is not read here.
"""

import ast

import pytest

from support import REPO_ROOT
from support.pictures import PICTURES_DIR, families

#: The standard library's modules a picture has no use for: networks, processes, clocks and chance.
_BARRED = frozenset(
    {
        "asyncio",
        "ftplib",
        "http",
        "os",
        "random",
        "secrets",
        "socket",
        "ssl",
        "subprocess",
        "tempfile",
        "time",
        "urllib",
        "uuid",
        "xmlrpc",
    }
)
#: What a date is asked that depends on the day it is asked.
_CLOCKS = frozenset({"now", "today", "utcnow"})
#: numpy's generators, which are seeded by the machine when they are given nothing.
_GENERATORS = frozenset({"default_rng", "SeedSequence", "PCG64", "Generator"})


def _reaches_out(node: ast.AST) -> bool:
    """Return whether a node imports a barred module."""
    match node:
        case ast.Import(names=aliases):
            return any(alias.name.split(".", maxsplit=1)[0] in _BARRED for alias in aliases)
        case ast.ImportFrom(module=str(module)):
            return module.split(".", maxsplit=1)[0] in _BARRED
        case _:
            return False


def _is_left_to_chance(node: ast.AST) -> bool:
    """Return whether a node asks a clock, an unseeded generator, or numpy's global one."""
    match node:
        case ast.Call(func=ast.Attribute(attr=name) | ast.Name(id=name), args=[], keywords=[]) if (
            name in _GENERATORS
        ):
            return True
        case ast.Call(func=ast.Attribute(attr=name)) if name in _CLOCKS:
            return True
        case ast.Call(
            func=ast.Attribute(attr=name, value=ast.Attribute(attr="random", value=ast.Name()))
        ):
            return name not in _GENERATORS
        case _:
            return False


def _found(text: str) -> list[int]:
    """Return the lines of a script that break either rule."""
    return [
        getattr(node, "lineno", 0)
        for node in ast.walk(ast.parse(text))
        if _reaches_out(node) or _is_left_to_chance(node)
    ]


@pytest.mark.parametrize(
    "line",
    [
        "import urllib.request",
        "from http import client",
        "import random",
        "rng = np.random.default_rng()",
        "day = datetime.date.today()",
        "spots = np.random.rand(4)",
    ],
    ids=["a-network", "part-of-one", "chance", "no-seed", "the-day", "the-global-generator"],
)
def test_the_reader_finds_what_a_picture_may_not_do(line: str) -> None:
    """Each thing that would reach out, or change from one run to the next, is found."""
    assert _found(line) == [1]


def test_the_reader_passes_a_seeded_generator_and_a_date() -> None:
    """A generator with a seed, a draw from it and arithmetic on dates are all a picture's to use."""
    text = "rng = np.random.default_rng(3)\nrng.random(4)\nday = datetime.date(2027, 6, 21)\n"
    assert _found(text) == []


def test_every_picture_is_offline_and_the_same_each_time() -> None:
    """No script or helper in `examples/pictures/` reaches out, asks a clock or draws unseeded."""
    found = {
        path.relative_to(REPO_ROOT).as_posix(): lines
        for path in sorted(PICTURES_DIR.glob("*.py"))
        if (lines := _found(path.read_text(encoding="utf-8")))
    }
    assert not found, f"pictures that reach out or are left to chance: {found}"


def _reads_data(text: str) -> bool:
    """Return whether a script names the data directory."""
    return any(
        isinstance(node, ast.Constant)
        and isinstance(node.value, str)
        and (node.value == "data" or node.value.startswith("data/"))
        for node in ast.walk(ast.parse(text))
    )


def test_a_picture_of_data_says_whose_data_it_is() -> None:
    """A script that reads from `data/` has the files it reads in its entry, and so the line that says whose they are."""
    reading = [
        picture
        for family in families()
        for picture in family.pictures
        if _reads_data((PICTURES_DIR / f"{picture.script}.py").read_text(encoding="utf-8"))
    ]
    assert reading, "no picture reads data, so this checks nothing"
    assert not [picture.script for picture in reading if not picture.reads]
